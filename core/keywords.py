"""Multilingual (English / Hindi / Hinglish) keyword rules used by the rule layer and offline fallback."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

HAZARD_PHRASES: dict[str, list[str]] = {
    "rising_water": ["water is rising", "water level", "rising water", "water entering", "water coming in",
                     "flash flood", "paani badh", "pani badh", "पानी बढ़", "पानी भर", "जलस्तर", "पानी घुस"],
    "trapped": ["trapped", "stuck", "stranded", "cannot get out", "can't get out", "under debris",
                "under the rubble", "phase hue", "phase huye", "phas gaye", "phans", "फंस", "फँस", "मलबे में"],
    "fire": ["fire", "burning", "flames", "aag", "आग"],
    "bleeding": ["bleeding", "blood", "khoon", "खून", "रक्त"],
    "unconscious": ["unconscious", "not responding", "fainted", "behosh", "बेहोश"],
    "not_breathing": ["not breathing", "can't breathe", "cannot breathe", "saans nahi", "सांस नहीं", "सांस नही", "साँस नहीं"],
    "collapse": ["collapsed", "building fell", "debris", "rubble", "malba", "मलबा", "ढह"],
    "no_food_water": ["no food", "no clean water", "no water to drink", "hungry", "starving", "ration",
                      "khana nahi", "bhukhe", "भूखे", "खाना नहीं", "पीने का पानी नहीं"],
    "medical_emergency": ["chest pain", "heart attack", "seizure", "poison", "stroke", "सीने में दर्द",
                          "छाती में दर्द", "दिल का दौरा", "seene mein dard", "dil ka daura"],
}

VULNERABLE_PHRASES: dict[str, list[str]] = {
    "children": ["child", "children", "kids", "baby", "infant", "toddler", "bachch", "bacch", "बच्च", "शिशु"],
    "elderly": ["elderly", "old man", "old woman", "grandmother", "grandfather", "senior citizen",
                "bujurg", "बुज़ुर्ग", "बुजुर्ग", "बूढ़"],
    "pregnant": ["pregnant", "garbhwati", "गर्भवती"],
    "disabled": ["wheelchair", "disabled", "handicap", "दिव्यांग", "विकलांग"],
    "injured": ["injured", "hurt", "ghayal", "घायल"],
}

TYPE_PHRASES: dict[str, list[str]] = {
    "earthquake": ["earthquake", "tremor", "भूकंप", "bhukamp"],
    "fire": ["fire", "blaze", "aag", "आग"],
    "flood": ["flood", "water level", "water is rising", "rising water", "water entering", "water coming in", "waterlogging", "baadh", "बाढ़", "जलभराव", "paani badh", "पानी बढ़"],
    "accident": ["accident", "crash", "collision", "hit by", "takkar", "दुर्घटना", "एक्सीडेंट", "टक्कर"],
    "medical": ["chest pain", "heart attack", "seizure", "poison", "unconscious", "not breathing", "bleeding",
                "behosh", "बेहोश", "सीने में दर्द", "दिल का दौरा", "medical", "ambulance"],
    "missing_person": ["missing", "lost", "लापता", "गुम", "gum ho"],
    "food_shortage": ["no food", "food shortage", "hungry", "ration", "starving", "khana nahi", "भूखे", "खाना नहीं"],
}
TYPE_PRIORITY = ["earthquake", "fire", "flood", "accident", "medical", "missing_person", "food_shortage"]

_MISSING_CHILD = re.compile(
    r"(child|kid|baby|bachch\w*|bacch\w*|बच्च\w*).{0,40}(missing|lost|gum|लापता|गुम|खो गय)"
    r"|(missing|lost|gum|लापता|गुम).{0,25}(child|kid|baby|bachch\w*|बच्च\w*)",
    re.IGNORECASE | re.DOTALL,
)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text or "").lower()


@lru_cache(maxsize=512)
def _pattern(phrase: str) -> re.Pattern:
    esc = re.escape(phrase)
    if phrase.isascii():  # word-start boundary so "aag" does not match "gaagar"
        return re.compile(r"(?<![a-z0-9])" + esc)
    return re.compile(esc)


def contains(text: str, phrase: str) -> bool:
    return bool(_pattern(phrase).search(text))


def detect(text: str, table: dict[str, list[str]]) -> dict[str, int]:
    t = normalize(text)
    return {k: sum(1 for p in v if contains(t, p)) for k, v in table.items() if any(contains(t, p) for p in v)}


def detect_hazards(text: str) -> list[str]:
    found = list(detect(text, HAZARD_PHRASES))
    if _MISSING_CHILD.search(normalize(text)):
        found.append("missing_child")
    return found


def detect_vulnerable(text: str) -> list[str]:
    return list(detect(text, VULNERABLE_PHRASES))


def guess_type(text: str) -> str:
    scores = detect(text, TYPE_PHRASES)
    if _MISSING_CHILD.search(normalize(text)):
        scores["missing_person"] = scores.get("missing_person", 0) + 2
    if not scores:
        for hz, t in (("rising_water", "flood"), ("fire", "fire"), ("not_breathing", "medical"), ("unconscious", "medical"),
                      ("bleeding", "medical"), ("medical_emergency", "medical"), ("no_food_water", "food_shortage")):
            if hz in detect_hazards(text):
                return t
        return "unclear"
    best = max(scores.values())
    for t in TYPE_PRIORITY:
        if scores.get(t) == best:
            return t
    return "other"
