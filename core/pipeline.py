"""Orchestrates: sanitise -> extract -> rules -> contacts -> plan -> deterministic script."""
from __future__ import annotations

from urllib.parse import quote

from . import contacts as C
from .fallback import extract_offline
from .gemini import GeminiClient, GeminiUnavailable
from .i18n import (BANNER, DO_NEXT, FOLLOW_UPS, HAZARD_LABEL, PLAN, SCRIPT, SHARE, TYPE_LABEL,
                   UNCERTAIN, UNKNOWN_LOC, URGENCY_LABEL, VULN_LABEL)
from .models import IncidentExtraction
from .rules import RuleOutcome, apply_rules
from .security import ValidationError, detect_injection, parse_coords, sanitize_text


def build_dispatcher_script(inc: IncidentExtraction, outcome: RuleOutcome, lang: str) -> list[str]:
    """Three sentences to read aloud: where, what, who. Built from verified fields only (no AI)."""
    s = SCRIPT[lang]
    where = s["loc"].format(loc=inc.location_text) if inc.location_text else s["loc_unknown"]
    parts = []
    if inc.incident_type != "unclear":
        parts.append(TYPE_LABEL[inc.incident_type][lang].lower() if lang == "en" else TYPE_LABEL[inc.incident_type][lang])
    parts += [HAZARD_LABEL[h][lang] for h in outcome.hazards if h in HAZARD_LABEL]
    what = s["what"].format(what="; ".join(dict.fromkeys(parts)))
    items = ", ".join(VULN_LABEL[v][lang] for v in outcome.vulnerable if v in VULN_LABEL)
    extra = s["including"].format(items=items) if items else ""
    if inc.people_affected:
        n = s["n_people"].format(n=inc.people_affected)
        who = s["who"].format(n=n, extra=extra)
    else:
        who = s["who_unknown"].format(extra=extra)
    return [where, what, who]


def follow_up_questions(inc: IncidentExtraction, lang: str) -> list[str]:
    qs = []
    if not inc.location_text:
        qs.append(FOLLOW_UPS["location"][lang])
    if inc.people_affected is None and inc.incident_type not in ("unclear", "food_shortage"):
        qs.append(FOLLOW_UPS["people"][lang])
    return qs[:2]


def template_plan(incident_type: str, lang: str) -> dict:
    t = PLAN.get(incident_type, PLAN["other"])
    return {"do_now": list(t["do_now"][lang]), "do_next": list(DO_NEXT[lang]), "dont_do": list(t["dont_do"][lang]), "engine": "template"}


def analyze_incident(*, text: str | None, image: bytes | None, audio: bytes | None, audio_mime: str | None,
                     lat: str | None, lng: str | None, location_input: str | None, out_lang: str,
                     gemini: GeminiClient | None, config: dict) -> dict:
    lang = "hi" if out_lang == "hi" else "en"
    text = sanitize_text(text, config["MAX_TEXT_CHARS"])
    location_input = sanitize_text(location_input, 200)
    coords = parse_coords(lat, lng)
    if not (text or image or audio):
        raise ValidationError("empty")

    injection = detect_injection(text)
    notes: list[str] = []
    engine = "offline-fallback"
    incident: IncidentExtraction | None = None

    if gemini and gemini.enabled:
        try:
            incident = gemini.extract_incident(text, image, audio, audio_mime, bool(injection))
            engine = "gemini"
        except GeminiUnavailable:
            notes.append("ai_unavailable")
    if incident is None:
        incident = extract_offline(text, has_media=bool(image or audio), lang=lang)

    # user-supplied location always wins over AI guesses
    if location_input:
        incident.location_text = location_input
    elif coords and not incident.location_text:
        incident.location_text = f"GPS {coords[0]}, {coords[1]}"
    if location_input or coords:
        from .models import Claim
        incident.claims.append(Claim(text="Location was provided by the user" if lang == "en" else "स्थान उपयोगकर्ता ने दिया", source="stated_by_user"))

    outcome = apply_rules(incident, text, lang)
    path = config["CONTACTS_PATH"]
    ids = C.match_baseline(path, incident.incident_type, outcome.vulnerable)

    plan = template_plan(incident.incident_type, lang)
    if engine == "gemini":
        try:
            allowed = C.resolve(path, sorted(C.allowed_ids(path)))
            ai_plan = gemini.write_plan(incident.model_dump(), outcome.final_urgency, lang, allowed)
            do_now = C.strip_unverified_numbers(ai_plan.do_now, path)
            do_next = C.strip_unverified_numbers(ai_plan.do_next, path)
            dont = C.strip_unverified_numbers(ai_plan.dont_do, path)
            if do_now and dont:  # need both to trust the AI plan; otherwise keep the template
                plan = {"do_now": do_now, "do_next": do_next or plan["do_next"], "dont_do": dont, "engine": "gemini"}
            ids += [i for i in ai_plan.selected_contact_ids if i in C.allowed_ids(path)]
        except GeminiUnavailable:
            notes.append("plan_template")

    contacts = C.resolve(path, ids)
    loc_label = incident.location_text or UNKNOWN_LOC[lang]
    hazard_txt = ""
    if outcome.hazards:
        hazard_txt = "; ".join(HAZARD_LABEL[h][lang] for h in outcome.hazards if h in HAZARD_LABEL) + ". "
    share = SHARE[lang].format(type=TYPE_LABEL[incident.incident_type][lang], urgency=URGENCY_LABEL[outcome.final_urgency][lang],
                               loc=loc_label, hazards=hazard_txt)
    needs = list(incident.needs_verification)
    if not incident.location_text:
        needs.append("Location is unknown" if lang == "en" else "स्थान अज्ञात है")
    if image and engine != "gemini":
        needs.append("Image was not analysed" if lang == "en" else "तस्वीर का विश्लेषण नहीं हुआ")

    return {
        "engine": engine,
        "notes": notes,
        "lang": lang,
        "input_text": text,
        "injection_flagged": bool(injection),
        "incident": incident.model_dump(),
        "ai_urgency": outcome.ai_urgency,
        "final_urgency": outcome.final_urgency,
        "overridden": outcome.overridden,
        "uncertain": outcome.uncertain,
        "call_112_now": outcome.call_112_now,
        "rule_hits": [{"id": h.rule_id, "raises_to": h.raises_to} for h in outcome.hits],
        "hazards": outcome.hazards,
        "vulnerable": outcome.vulnerable,
        "needs_verification": needs,
        "follow_ups": follow_up_questions(incident, lang),
        "plan": plan,
        "contacts": contacts,
        "local_links": C.local_links(path, incident.location_text, incident.incident_type),
        "dispatcher_script": build_dispatcher_script(incident, outcome, lang),
        "share_message": share,
        "whatsapp_url": "https://wa.me/?text=" + quote(share),
        "coords": list(coords) if coords else None,
        "banner": UNCERTAIN[lang] if outcome.uncertain else BANNER[lang],
    }
