"""RescueBridge AI: Flask application factory and routes."""
from __future__ import annotations

import logging

from flask import (Flask, abort, flash, make_response, redirect, render_template, request,
                   session, url_for)

from config import load_config
from core import storage
from core.forwarded import analyze_forwarded
from core.gemini import GeminiClient
from core.i18n import (BANNER, HAZARD_LABEL, RULES, SOURCE_LABEL, TYPE_LABEL, URGENCY_LABEL)
from core.pdf import build_pdf
from core.pipeline import analyze_incident
from core.security import (RateLimiter, ValidationError, clean_image, new_token, sniff_audio, tokens_match)

ERRORS = {
    "empty": "Please describe what is happening, or attach a photo or voice note.",
    "image_too_large": "That image is too large (limit 8 MB).",
    "image_type": "Only JPEG, PNG or WebP images are accepted.",
    "image_unreadable": "We could not read that image. Try another photo.",
    "empty_image": "The image file was empty.",
    "audio_too_large": "That voice note is too large (limit 5 MB).",
    "audio_type": "Voice notes must be WAV, MP3, OGG, FLAC, M4A or WebM.",
    "empty_audio": "The voice note was empty.",
    "forwarded_empty": "Paste the full forwarded message (at least a sentence).",
}

CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "frame-src https://www.openstreetmap.org; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; connect-src 'self'")


def create_app(overrides: dict | None = None) -> Flask:
    cfg = load_config(overrides)
    app = Flask(__name__)
    app.config.update(cfg)
    logging.basicConfig(level=logging.WARNING)
    storage.init_db(cfg["DATABASE_PATH"])
    limiter = RateLimiter(cfg["RATE_LIMIT_PER_MIN"])
    app.extensions["limiter"] = limiter
    gemini = GeminiClient(cfg["GEMINI_API_KEY"], cfg["GEMINI_MODEL"], cfg["GEMINI_TIMEOUT_S"])
    app.extensions["gemini"] = gemini

    # ---------- helpers ----------
    def client_id() -> str:
        if "cid" not in session:
            session["cid"] = new_token()
        return session["cid"]

    def csrf_token() -> str:
        if "csrf" not in session:
            session["csrf"] = new_token()
        return session["csrf"]

    app.jinja_env.globals.update(csrf_token=csrf_token, TYPE_LABEL=TYPE_LABEL, URGENCY_LABEL=URGENCY_LABEL,
                                 HAZARD_LABEL=HAZARD_LABEL, SOURCE_LABEL=SOURCE_LABEL, RULE_TEXT=RULES)

    @app.before_request
    def guard():
        if request.method == "POST":
            if not tokens_match(request.form.get("csrf_token"), session.get("csrf")):
                abort(400, "Session expired. Reload the page and try again.")
            if request.endpoint in {"analyze", "forwarded"} and not limiter.allow(request.remote_addr or "?"):
                abort(429)

    @app.after_request
    def headers(resp):
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Permissions-Policy"] = "geolocation=(self), microphone=(self), camera=()"
        resp.headers["Cache-Control"] = "no-store" if request.endpoint != "static" else "public, max-age=3600"
        return resp

    # ---------- pages ----------
    @app.get("/")
    def index():
        prefill = {}
        src = request.args.get("from")
        if src:
            old = storage.get_incident(cfg["DATABASE_PATH"], client_id(), src)
            if old:
                prefill = {"text": old["input_text"], "location": old["incident"]["location_text"] or "", "lang": old["lang"]}
        return render_template("index.html", prefill=prefill, gemini_on=gemini.enabled, banner=BANNER)

    @app.post("/analyze")
    def analyze():
        try:
            image = audio = audio_mime = None
            f = request.files.get("image")
            if f and f.filename:
                image = clean_image(f.read(cfg["MAX_IMAGE_BYTES"] + 1), cfg["MAX_IMAGE_BYTES"])
            a = request.files.get("audio")
            if a and a.filename:
                raw = a.read(cfg["MAX_AUDIO_BYTES"] + 1)
                audio_mime = sniff_audio(raw, cfg["MAX_AUDIO_BYTES"])
                audio = raw
            result = analyze_incident(
                text=request.form.get("text"), image=image, audio=audio, audio_mime=audio_mime,
                lat=request.form.get("lat"), lng=request.form.get("lng"),
                location_input=request.form.get("location"), out_lang=request.form.get("lang", "en"),
                gemini=gemini, config=cfg)
        except ValidationError as exc:
            flash(ERRORS.get(str(exc), "Something was wrong with the input."), "error")
            return redirect(url_for("index")), 303
        iid = storage.save_incident(cfg["DATABASE_PATH"], client_id(), result)
        return redirect(url_for("incident", iid=iid), code=303)

    @app.get("/incident/<iid>")
    def incident(iid: str):
        r = storage.get_incident(cfg["DATABASE_PATH"], client_id(), iid)
        if not r:
            abort(404)
        return render_template("incident.html", r=r, lang=r["lang"])

    @app.get("/incident/<iid>/report.pdf")
    def report(iid: str):
        r = storage.get_incident(cfg["DATABASE_PATH"], client_id(), iid)
        if not r:
            abort(404)
        try:
            data = build_pdf(r, cfg["FONT_PATH"])
        except FileNotFoundError:
            abort(500, "Hindi PDF needs the bundled font. See README.")
        resp = make_response(data)
        resp.headers["Content-Type"] = "application/pdf"
        resp.headers["Content-Disposition"] = f'attachment; filename="rescuebridge-{iid}.pdf"'
        return resp

    @app.get("/history")
    def history():
        return render_template("history.html", items=storage.list_incidents(cfg["DATABASE_PATH"], client_id()))

    @app.post("/history/clear")
    def history_clear():
        storage.delete_all(cfg["DATABASE_PATH"], client_id())
        flash("All saved reports on this device were deleted.", "ok")
        return redirect(url_for("history"), code=303)

    @app.route("/forwarded", methods=["GET", "POST"])
    def forwarded():
        result = None
        if request.method == "POST":
            try:
                result = analyze_forwarded(request.form.get("text", ""), request.form.get("lang", "en"), gemini, cfg["MAX_TEXT_CHARS"])
            except ValidationError as exc:
                flash(ERRORS.get(str(exc), "Invalid input."), "error")
        return render_template("forwarded.html", result=result)

    @app.get("/healthz")
    def healthz():
        return {"status": "ok", "gemini": gemini.enabled}

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(429)
    @app.errorhandler(500)
    def error(e):
        code = getattr(e, "code", 500)
        msg = {400: getattr(e, "description", "Bad request."), 404: "That page or report was not found.",
               413: "That upload is too large.", 429: "Too many requests. Wait a minute and try again.",
               500: getattr(e, "description", "Something went wrong on our side.")}.get(code, "Error")
        if code == 500 and not isinstance(getattr(e, "description", None), str):
            msg = "Something went wrong on our side."
        return render_template("error.html", code=code, message=msg), code

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
