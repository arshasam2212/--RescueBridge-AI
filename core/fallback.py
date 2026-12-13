"""Offline extractor. Used when no API key is set or Gemini fails. Deliberately conservative."""
from __future__ import annotations

import re

from .i18n import HAZARD_LABEL
from .keywords import detect_hazards, detect_vulnerable, guess_type
from .models import Claim, IncidentExtraction

_LOC = re.compile(r"\b(?:in|at|near|from|outside|opposite)\s+((?:[A-Z][\w\-]+)(?:\s+[A-Z][\w\-]+){0,3})")
_PEOPLE = re.compile(
    r"(\d{1,4})\s*(?:\+\s*)?(?:people|persons|person|log|लोग|members|adults|kids|children|bachche|बच्चे|family members)",
    re.IGNORECASE,
)
_HINDI = re.compile(r"[\u0900-\u097F]")
_ROMAN_HI = re.compile(r"\b(hai|hain|nahi|mein|paani|pani|bhai|log|ghar|bachch\w*|madad)\b", re.IGNORECASE)


def detect_language(text: str) -> str:
    if _HINDI.search(text):
        return "hi"
    if len(_ROMAN_HI.findall(text)) >= 2:
        return "hinglish"
    return "en"


CLAIM = {"en": "Report text mentions: {x}", "hi": "रिपोर्ट में उल्लेख: {x}"}
OFFLINE = {"en": "Offline mode: no AI analysis was run, only keyword rules.",
           "hi": "ऑफ़लाइन मोड: AI विश्लेषण नहीं हुआ, सिर्फ कीवर्ड नियम चले।"}
MEDIA = {"en": "Attached image or voice note could not be analysed offline.",
         "hi": "संलग्न तस्वीर या वॉइस नोट का ऑफ़लाइन विश्लेषण नहीं हो सका।"}


def extract_offline(text: str, *, has_media: bool = False, lang: str = "en") -> IncidentExtraction:
    itype = guess_type(text)
    hazards = detect_hazards(text)
    vulnerable = detect_vulnerable(text)
    m = _LOC.search(text)
    p = _PEOPLE.search(text)
    signals = (itype != "unclear") + bool(hazards) + bool(m) + bool(p)
    confidence = 0.2 if itype == "unclear" and not hazards else min(0.75, 0.35 + 0.1 * signals)
    claims = [Claim(text=CLAIM[lang].format(x=HAZARD_LABEL[h][lang]), source="stated_by_user") for h in hazards]
    verify = [OFFLINE[lang]]
    if has_media:
        verify.append(MEDIA[lang])
        confidence = min(confidence, 0.5)
    return IncidentExtraction(
        incident_type=itype,
        summary=(text[:200] if text else "Media-only report"),
        location_text=m.group(1) if m else None,
        people_affected=int(p.group(1)) if p else None,
        vulnerable_groups=vulnerable,
        hazards=hazards,
        ai_urgency="low" if itype == "unclear" else "medium",
        confidence=confidence,
        claims=claims,
        needs_verification=verify,
        input_language=detect_language(text),
    )
