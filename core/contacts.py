"""Verified-contacts-only directory. The AI selects ids; numbers always come from data/contacts.json."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from urllib.parse import quote_plus

REQUIRED = {"id", "name", "number", "scope", "covers", "source_url", "last_verified"}
NUMBER_RE = re.compile(r"\d[\d\-\s]*\d|\d")


@lru_cache(maxsize=4)
def load_directory(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    ids = set()
    for c in data["contacts"]:
        missing = REQUIRED - c.keys()
        if missing:
            raise ValueError(f"contact {c.get('id')} missing {missing}")
        if not c["source_url"].startswith("https://"):
            raise ValueError(f"contact {c['id']} needs an https source_url")
        if c["id"] in ids:
            raise ValueError(f"duplicate contact id {c['id']}")
        ids.add(c["id"])
    return data


def allowed_ids(path: str) -> set[str]:
    return {c["id"] for c in load_directory(path)["contacts"]}


def allowed_numbers(path: str) -> set[str]:
    return {re.sub(r"\D", "", c["number"]) for c in load_directory(path)["contacts"]}


def match_baseline(path: str, incident_type: str, vulnerable: list[str]) -> list[str]:
    """Deterministic selection. 112 is always included and always first."""
    out = ["in-112"]
    for c in load_directory(path)["contacts"]:
        if c["id"] == "in-112":
            continue
        for tag in c["covers"]:
            kind, _, cond = tag.partition(":")
            if kind == incident_type and (not cond or cond in vulnerable):
                out.append(c["id"])
                break
    return out


def resolve(path: str, ids: list[str]) -> list[dict]:
    """Return directory entries for the ids. Unknown ids are silently dropped (never invented)."""
    by_id = {c["id"]: c for c in load_directory(path)["contacts"]}
    seen, out = set(), []
    for i in ids:
        if i in by_id and i not in seen:
            seen.add(i)
            c = dict(by_id[i])
            c["verified"] = bool(c["last_verified"])
            out.append(c)
    return out


def local_links(path: str, location_text: str | None, incident_type: str) -> list[dict]:
    """Search links only. We never claim a local shelter or NGO exists or is available."""
    place = (location_text or "").strip()
    links = []
    if place:
        for label, q in (("Relief shelters", "relief shelter"), ("Hospitals", "hospital"), ("Police stations", "police station")):
            links.append({"name": f"{label} near {place} (Google Maps search)",
                          "url": "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{q} near {place}")})
    portals = load_directory(path)["portals"]
    keep = {"portal-ndma"}
    if incident_type in ("flood", "earthquake"):
        keep.add("portal-imd")
    if incident_type == "food_shortage":
        keep.add("portal-nfsa")
    links += [{"name": p["name"], "url": p["url"]} for p in portals if p["id"] in keep]
    return links


def strip_unverified_numbers(lines: list[str], path: str) -> list[str]:
    """Drop any model-written line containing a 3+ digit number that is not in the directory."""
    ok = allowed_numbers(path)
    clean = []
    for line in lines:
        bad = False
        for m in NUMBER_RE.findall(line):
            digits = re.sub(r"\D", "", m)
            if len(digits) >= 3 and digits not in ok:
                bad = True
        if not bad:
            clean.append(line)
    return clean
