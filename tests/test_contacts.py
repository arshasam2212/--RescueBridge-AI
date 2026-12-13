import json
import re

import pytest

from core import contacts as C


@pytest.fixture
def path(cfg):
    return cfg["CONTACTS_PATH"]


def test_every_contact_has_https_source(path):
    for c in C.load_directory(path)["contacts"]:
        assert c["source_url"].startswith("https://")


def test_112_always_first(path):
    for t in ("flood", "fire", "medical", "unclear", "other"):
        assert C.match_baseline(path, t, [])[0] == "in-112"


def test_conditional_childline(path):
    assert "in-1098" in C.match_baseline(path, "missing_person", ["children"])
    assert "in-1098" not in C.match_baseline(path, "missing_person", [])


def test_resolve_drops_unknown_ids(path):
    out = C.resolve(path, ["in-112", "evil-999", "in-112"])
    assert [c["id"] for c in out] == ["in-112"]


def test_unverified_numbers_are_stripped(path):
    lines = ["Call 112 now.", "Call 9876543210 for help.", "Ring +91 98765 43210", "Stay on the roof."]
    assert C.strip_unverified_numbers(lines, path) == ["Call 112 now.", "Stay on the roof."]


def test_local_links_are_search_links_only(path):
    links = C.local_links(path, "Patna", "flood")
    assert all(x["url"].startswith("https://") for x in links)
    assert not any(re.search(r"\d{5,}", x["name"]) for x in links)


def test_bad_directory_rejected(tmp_path):
    bad = tmp_path / "c.json"
    bad.write_text(json.dumps({"contacts": [{"id": "x", "name": "n", "number": "1", "scope": "s", "covers": [],
                                              "source_url": "http://insecure", "last_verified": None}], "portals": []}))
    with pytest.raises(ValueError):
        C.load_directory(str(bad))
