"""PDF report via fpdf2 with HarfBuzz text shaping (required for correct Devanagari rendering)."""
from __future__ import annotations

import os

from fpdf import FPDF

from .i18n import HAZARD_LABEL, SOURCE_LABEL, TYPE_LABEL, URGENCY_LABEL

T = {
    "en": {"title": "RescueBridge AI incident report", "banner": "Life-threatening? Call 112 now.",
           "triage": "Triage", "type": "Type", "urgency": "Final urgency", "ai": "AI urgency", "conf": "Confidence",
           "loc": "Location", "claims": "What we know (and how we know it)", "verify": "Needs verification",
           "now": "Do now", "next": "Do next", "dont": "Do not", "script": "Say this to the 112 operator",
           "contacts": "Contacts (from the curated directory)", "unverified": "date not yet verified",
           "foot": "This report is AI-assisted and may be wrong. It is not a replacement for emergency services. Review before sharing.",
           "override": "Rules raised urgency from {a} to {b}.", "none": "Not provided"},
    "hi": {"title": "RescueBridge AI घटना रिपोर्ट", "banner": "जान का खतरा? अभी 112 पर कॉल करें।",
           "triage": "ट्रायेज", "type": "प्रकार", "urgency": "अंतिम गंभीरता", "ai": "AI की गंभीरता", "conf": "भरोसा",
           "loc": "स्थान", "claims": "हमें क्या पता है (और कैसे)", "verify": "पुष्टि ज़रूरी",
           "now": "अभी करें", "next": "इसके बाद करें", "dont": "न करें", "script": "112 ऑपरेटर को यह बोलें",
           "contacts": "संपर्क (चुनी हुई सूची से)", "unverified": "तारीख अभी सत्यापित नहीं",
           "foot": "यह रिपोर्ट AI की मदद से बनी है और गलत हो सकती है। यह आपातकालीन सेवाओं का विकल्प नहीं है। साझा करने से पहले जांच लें।",
           "override": "नियमों ने गंभीरता {a} से बढ़ाकर {b} की।", "none": "नहीं दिया गया"},
}


def build_pdf(result: dict, font_path: str) -> bytes:
    latin_path = os.path.join(os.path.dirname(font_path), "NotoSans-Regular.ttf")
    lang = result["lang"]
    t = T[lang]
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(15, 15, 15)
    family = "Helvetica"
    if os.path.exists(font_path):
        pdf.add_font("Noto", "", font_path)
        pdf.add_font("Noto", "B", font_path)  # single weight bundled; bold is emulated by size/colour
        family = "Noto"
        if os.path.exists(latin_path):
            pdf.add_font("NotoLatin", "", latin_path)
            pdf.set_fallback_fonts(["NotoLatin"])
        pdf.set_text_shaping(True)
    elif lang == "hi":
        raise FileNotFoundError("Devanagari font missing: see README")
    pdf.add_page()
    pdf.set_title(t["title"])

    def h(text: str) -> None:
        pdf.ln(2)
        pdf.set_font(family, "", 13)
        pdf.set_text_color(20, 40, 90)
        pdf.multi_cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)

    def p(text: str, size: int = 10.5) -> None:
        pdf.set_font(family, "", size)
        pdf.multi_cell(0, 5.5, text, new_x="LMARGIN", new_y="NEXT")

    def bullets(items: list[str]) -> None:
        for i in items:
            p("- " + i)

    pdf.set_font(family, "", 17)
    pdf.multi_cell(0, 9, t["title"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(176, 0, 32)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(family, "", 12)
    pdf.cell(0, 9, " " + t["banner"], fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    inc = result["incident"]
    h(t["triage"])
    p(f"{t['type']}: {TYPE_LABEL[inc['incident_type']][lang]}")
    p(f"{t['urgency']}: {URGENCY_LABEL[result['final_urgency']][lang]}   |   {t['ai']}: {URGENCY_LABEL[result['ai_urgency']][lang]}")
    if result["overridden"]:
        p(t["override"].format(a=URGENCY_LABEL[result["ai_urgency"]][lang], b=URGENCY_LABEL[result["final_urgency"]][lang]))
    p(f"{t['conf']}: {round(inc['confidence'] * 100)}%   |   {t['loc']}: {inc['location_text'] or t['none']}")
    if result["hazards"]:
        p(", ".join(HAZARD_LABEL[x][lang] for x in result["hazards"] if x in HAZARD_LABEL))

    h(t["claims"])
    bullets([f"[{SOURCE_LABEL[c['source']][lang]}] {c['text']}" for c in inc["claims"]] or [t["none"]])
    if result["needs_verification"]:
        h(t["verify"])
        bullets(result["needs_verification"])

    h(t["script"])
    p(" ".join(result["dispatcher_script"]), 11.5)
    h(t["now"])
    bullets(result["plan"]["do_now"])
    h(t["next"])
    bullets(result["plan"]["do_next"])
    h(t["dont"])
    bullets(result["plan"]["dont_do"])
    h(t["contacts"])
    for c in result["contacts"]:
        ver = c["last_verified"] or t["unverified"]
        p(f"{c['number']}  {c['name']}  ({ver})")

    pdf.ln(4)
    pdf.set_text_color(90, 90, 90)
    p(t["foot"], 9)
    return bytes(pdf.output())
