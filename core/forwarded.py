"""Forwarded-message mode: misinformation red flags. Never declares a message true or false."""
from __future__ import annotations

import re

from .gemini import GeminiClient, GeminiUnavailable
from .models import ForwardedAnalysis
from .security import ValidationError, detect_injection, sanitize_text

FLAGS = {
    "en": {
        "urgency": "Pressure to forward it quickly or to everyone",
        "caps": "Heavy use of capital letters or exclamation marks",
        "authority": "Claims an official source (WHO, government, NASA, police) without a link",
        "shortlink": "Contains a shortened link that hides where it leads",
        "money": "Asks for money, OTP, bank or personal details",
        "fear": "Predicts a disaster with an exact time or alarming claim and no official source",
        "nosource": "No named source, date or place that you can check",
    },
    "hi": {
        "urgency": "जल्दी या सभी को फॉरवर्ड करने का दबाव",
        "caps": "बहुत ज़्यादा बड़े अक्षर या विस्मयादिबोधक चिह्न",
        "authority": "बिना लिंक के किसी आधिकारिक स्रोत (WHO, सरकार, NASA, पुलिस) का दावा",
        "shortlink": "छोटा लिंक जो छिपाता है कि वह कहां ले जाएगा",
        "money": "पैसे, OTP, बैंक या निजी जानकारी मांगी गई है",
        "fear": "सटीक समय के साथ आपदा की भविष्यवाणी या डरावना दावा, बिना आधिकारिक स्रोत के",
        "nosource": "कोई नामित स्रोत, तारीख या जगह नहीं जिसे जांचा जा सके",
    },
}
STEPS = {
    "en": ["Check the National Disaster Management Authority (ndma.gov.in) and your State Disaster Management Authority.",
           "For weather warnings, check the India Meteorological Department (mausam.imd.gov.in).",
           "Search the claim on PIB Fact Check (pib.gov.in) and on trusted news sites.",
           "Ask the sender where it came from. Do not forward until you can confirm it.",
           "If it is a real emergency, call 112 instead of forwarding."],
    "hi": ["राष्ट्रीय आपदा प्रबंधन प्राधिकरण (ndma.gov.in) और अपने राज्य के आपदा प्रबंधन प्राधिकरण की जांच करें।",
           "मौसम चेतावनी के लिए भारतीय मौसम विज्ञान विभाग (mausam.imd.gov.in) देखें।",
           "दावे को PIB फैक्ट चेक (pib.gov.in) और भरोसेमंद समाचार साइटों पर खोजें।",
           "भेजने वाले से पूछें कि यह कहां से आया। पुष्टि होने तक फॉरवर्ड न करें।",
           "असली आपातकाल हो तो फॉरवर्ड करने के बजाय 112 पर कॉल करें।"],
}
SUMMARY = {
    "en": {"likely_misleading": "Several warning signs. Treat as unverified and do not forward.",
           "unverified": "Some warning signs. This tool cannot confirm it. Check official sources first.",
           "low_concern": "No obvious warning signs found, but that does not make it true. Check official sources if it affects a decision."},
    "hi": {"likely_misleading": "कई चेतावनी संकेत हैं। इसे अपुष्ट मानें और फॉरवर्ड न करें।",
           "unverified": "कुछ चेतावनी संकेत हैं। यह टूल पुष्टि नहीं कर सकता। पहले आधिकारिक स्रोत जांचें।",
           "low_concern": "कोई स्पष्ट चेतावनी संकेत नहीं मिला, पर इसका मतलब यह सही है ऐसा नहीं। फैसले से पहले आधिकारिक स्रोत जांचें।"},
}

_URGENT = re.compile(r"forward (this )?(to|it)|share (this )?(with )?(everyone|all|maximum)|send to all|urgent|"
                     r"जल्दी शेयर|सबको (भेजें|फॉरवर्ड)|सभी को (भेजें|फॉरवर्ड)|ज्यादा से ज्यादा शेयर|jyada se jyada share", re.I)
_AUTH = re.compile(r"\b(who|nasa|isro|unicef|government|police|ndma|imd|ministry)\b|सरकार ने|पुलिस ने|मंत्रालय", re.I)
_LINK = re.compile(r"https?://|www\.", re.I)
_SHORT = re.compile(r"\b(bit\.ly|tinyurl\.com|t\.co|goo\.gl|cutt\.ly|rb\.gy|is\.gd)/", re.I)
_MONEY = re.compile(r"\b(otp|upi|bank account|account number|donate|send money|aadhaar|pan card)\b|ओटीपी|खाता संख्या|दान करें", re.I)
_FEAR = re.compile(r"(will (hit|strike|burst|collapse|explode)|tsunami|dam (burst|will)|कल (रात|सुबह|शाम)|tonight at|tomorrow at|"
                   r"at \d{1,2}(:\d{2})? ?(am|pm)|मौत|death toll)", re.I)
_DATE = re.compile(r"\b\d{1,2}[/-]\d{1,2}([/-]\d{2,4})?\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\d{1,2} (जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर)", re.I)


def heuristic_flags(text: str) -> list[str]:
    keys: list[str] = []
    letters = [c for c in text if c.isalpha() and c.isascii()]
    caps_ratio = sum(c.isupper() for c in letters) / len(letters) if len(letters) > 20 else 0
    if _URGENT.search(text):
        keys.append("urgency")
    if caps_ratio > 0.4 or text.count("!") >= 3:
        keys.append("caps")
    if _AUTH.search(text) and not _LINK.search(text):
        keys.append("authority")
    if _SHORT.search(text):
        keys.append("shortlink")
    if _MONEY.search(text):
        keys.append("money")
    if _FEAR.search(text) and not _AUTH.search(text):
        keys.append("fear")
    if not _LINK.search(text) and not _DATE.search(text):
        keys.append("nosource")
    return keys


def _verdict(n_flags: int, strong: bool) -> str:
    if n_flags >= 3 or (strong and n_flags >= 2):
        return "likely_misleading"
    return "unverified" if n_flags >= 1 else "low_concern"


def analyze_forwarded(text: str, lang: str, gemini: GeminiClient | None, max_len: int = 2000) -> dict:
    text = sanitize_text(text, max_len)
    if len(text) < 10:
        raise ValidationError("forwarded_empty")
    lang = "hi" if lang == "hi" else "en"
    injection = bool(detect_injection(text))
    keys = heuristic_flags(text)
    flags = [FLAGS[lang][k] for k in keys]
    steps = list(STEPS[lang])
    verdict = _verdict(len(keys), strong=("money" in keys or "shortlink" in keys))
    summary = SUMMARY[lang][verdict]
    engine = "rules"
    if injection:
        flags.append("Contains instruction-like text aimed at AI tools; it was treated as data only."
                     if lang == "en" else "इसमें AI टूल्स को निर्देश देने जैसा टेक्स्ट है; इसे सिर्फ डेटा माना गया।")
    if gemini and gemini.enabled:
        try:
            ai: ForwardedAnalysis = gemini.analyze_forwarded(text, lang)
            for f in ai.red_flags:
                if f not in flags:
                    flags.append(f)
            steps = steps[:2] + [s for s in ai.verification_steps if s not in steps][:2] + steps[2:]
            order = ["low_concern", "unverified", "likely_misleading"]
            verdict = max(verdict, ai.verdict, key=order.index)
            summary = ai.summary or SUMMARY[lang][verdict]
            engine = "gemini+rules"
        except GeminiUnavailable:
            pass
    return {"verdict": verdict, "summary": summary, "red_flags": flags[:10],
            "verification_steps": steps[:8], "engine": engine, "injection_flagged": injection, "lang": lang}
