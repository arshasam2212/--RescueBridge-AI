import io
import re

from tests.conftest import make_png


def post(client, token, **data):
    return client.post("/analyze", data={"csrf_token": token, **data})


def test_home_ok_and_security_headers(client):
    r = client.get("/")
    assert r.status_code == 200
    h = r.headers
    assert "default-src 'self'" in h["Content-Security-Policy"]
    assert h["X-Content-Type-Options"] == "nosniff" and h["X-Frame-Options"] == "DENY"
    assert "no-referrer" == h["Referrer-Policy"]
    assert b"Call 112" in r.data


def test_post_without_csrf_rejected(client):
    assert client.post("/analyze", data={"text": "fire"}).status_code == 400


def test_full_flow_text_to_report_and_pdf(client, token):
    r = post(client, token, text="Fire in apartment near Andheri West, 5 people trapped", lang="en")
    assert r.status_code == 303
    page = client.get(r.headers["Location"])
    assert page.status_code == 200 and b"Say this to the 112 operator" in page.data
    pdf = client.get(r.headers["Location"] + "/report.pdf")
    assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF")


def test_hindi_pdf_generates(client, token):
    r = post(client, token, text="आग लगी है, लोग फंसे हैं", lang="hi")
    assert client.get(r.headers["Location"] + "/report.pdf").data.startswith(b"%PDF")


def test_empty_submission_shows_error(client, token):
    r = post(client, token, text="")
    assert r.status_code == 303
    assert b"Please describe" in client.get("/").data


def test_image_upload_accepted_and_bad_file_rejected(client, token):
    ok = post(client, token, text="flood", image=(io.BytesIO(make_png()), "a.png"))
    assert ok.status_code == 303 and "/incident/" in ok.headers["Location"]
    bad = post(client, token, text="flood", image=(io.BytesIO(b"not an image"), "a.png"))
    assert "/incident/" not in bad.headers["Location"]


def test_incident_is_private_to_the_session(app, client, token):
    r = post(client, token, text="fire in my building")
    path = r.headers["Location"]
    other = app.test_client()
    assert other.get(path).status_code == 404
    assert client.get(path).status_code == 200


def test_history_lists_and_clears(client, token):
    post(client, token, text="fire in my building")
    assert b"View report" in client.get("/history").data
    tok = re.search(r'name="csrf_token" value="([^"]+)"', client.get("/history").get_data(as_text=True)).group(1)
    client.post("/history/clear", data={"csrf_token": tok})
    assert b"No saved reports" in client.get("/history").data


def test_rate_limit(tmp_path):
    from app import create_app
    app = create_app({"DATABASE_PATH": str(tmp_path / "r.db"), "TESTING": True, "SECRET_KEY": "k", "RATE_LIMIT_PER_MIN": 2})
    c = app.test_client()
    tok = re.search(r'name="csrf_token" value="([^"]+)"', c.get("/").get_data(as_text=True)).group(1)
    codes = [c.post("/analyze", data={"csrf_token": tok, "text": "fire"}).status_code for _ in range(4)]
    assert codes[:2] == [303, 303] and codes[-1] == 429


def test_html_is_escaped(client, token):
    r = post(client, token, text="<script>alert(1)</script> fire", location="<img src=x onerror=alert(1)>")
    page = client.get(r.headers["Location"]).get_data(as_text=True)
    assert "<script>alert(1)" not in page and "<img src=x" not in page


def test_forwarded_page(client):
    html = client.get("/forwarded").get_data(as_text=True)
    tok = re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)
    r = client.post("/forwarded", data={"csrf_token": tok, "text": "URGENT!!! Forward to everyone!!! tsunami tonight at 9pm", "lang": "en"})
    assert r.status_code == 200 and b"warning signs" in r.data


def test_404_page_keeps_emergency_banner(client):
    r = client.get("/incident/does-not-exist")
    assert r.status_code == 404 and b"Call 112" in r.data


def test_healthz(client):
    assert client.get("/healthz").json["status"] == "ok"
