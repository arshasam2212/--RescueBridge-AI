"""Static accessibility checks on rendered HTML (structure, labels, language, landmarks)."""
import re
from html.parser import HTMLParser

import pytest


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.labels_for, self.fields, self.h1, self.imgs_no_alt, self.iframes_no_title = set(), [], 0, 0, 0
        self.lang = None
        self.landmarks = set()
        self.has_skip = False
        self.live = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "label" and a.get("for"):
            self.labels_for.add(a["for"])
        if tag in ("input", "textarea", "select") and a.get("type") not in ("hidden", "submit"):
            self.fields.append(a)
        if tag == "h1":
            self.h1 += 1
        if tag == "img" and "alt" not in a:
            self.imgs_no_alt += 1
        if tag == "iframe" and not a.get("title"):
            self.iframes_no_title += 1
        if tag in ("main", "header", "footer", "nav"):
            self.landmarks.add(tag)
        if tag == "a" and a.get("href") == "#main":
            self.has_skip = True
        if a.get("role") in ("status", "alert") or a.get("aria-live"):
            self.live += 1


def audit(html: str) -> Audit:
    p = Audit()
    p.feed(html)
    return p


def check(p: Audit):
    assert p.lang in ("en", "hi")
    assert {"main", "header", "footer", "nav"} <= p.landmarks
    assert p.has_skip
    assert p.imgs_no_alt == 0 and p.iframes_no_title == 0
    for f in p.fields:
        wrapped_ok = f.get("id") in p.labels_for or f.get("aria-label") or f.get("type") == "radio"
        assert wrapped_ok, f"unlabelled field: {f}"


@pytest.mark.parametrize("path", ["/", "/forwarded", "/history"])
def test_static_pages_accessible(client, path):
    p = audit(client.get(path).get_data(as_text=True))
    check(p)
    assert p.h1 == 1


def test_result_page_accessible(client, token):
    r = client.post("/analyze", data={"csrf_token": token, "text": "flood in Patna, children trapped", "lang": "hi",
                                      "lat": "25.6", "lng": "85.1"})
    html = client.get(r.headers["Location"]).get_data(as_text=True)
    p = audit(html)
    check(p)
    assert p.lang == "hi"
    assert 'lang="hi"' in html
    assert p.live >= 1
    assert "<caption" in html and 'scope="col"' in html
    assert "tel:112" in html  # one-tap call


def test_urgency_not_conveyed_by_colour_alone(client, token):
    r = client.post("/analyze", data={"csrf_token": token, "text": "fire, people trapped"})
    html = client.get(r.headers["Location"]).get_data(as_text=True)
    assert re.search(r"Urgency:\s*<strong>(Critical|High)</strong>", html)


def test_css_respects_user_preferences():
    css = open("static/style.css", encoding="utf-8").read()
    assert "prefers-reduced-motion" in css and ":focus-visible" in css and "prefers-color-scheme" in css
