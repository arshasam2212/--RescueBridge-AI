"""Deterministic rule layer. Rules may only RAISE urgency, never lower it."""
from __future__ import annotations

from dataclasses import dataclass, field

from .i18n import HAZARD_LABEL
from .keywords import detect_hazards, detect_vulnerable
from .models import URGENCY_ORDER, Claim, IncidentExtraction

IMMEDIATE_HAZARDS = {"rising_water", "fire", "trapped", "collapse"}
CONFIDENCE_FLOOR = 0.4


@dataclass
class RuleHit:
    rule_id: str
    raises_to: str


@dataclass
class RuleOutcome:
    ai_urgency: str
    final_urgency: str
    hits: list[RuleHit] = field(default_factory=list)
    uncertain: bool = False
    hazards: list[str] = field(default_factory=list)
    vulnerable: list[str] = field(default_factory=list)

    @property
    def overridden(self) -> bool:
        return URGENCY_ORDER.index(self.final_urgency) > URGENCY_ORDER.index(self.ai_urgency)

    @property
    def call_112_now(self) -> bool:
        return self.uncertain or self.final_urgency in ("high", "critical")


def _max(a: str, b: str) -> str:
    return a if URGENCY_ORDER.index(a) >= URGENCY_ORDER.index(b) else b


def apply_rules(incident: IncidentExtraction, text: str, lang: str = "en") -> RuleOutcome:
    """Merge AI-extracted facts with keyword facts from the raw text, then apply rules.

    Keyword facts are added to the claim list as 'stated_by_user' so the UI shows where they came from.
    """
    hazards = set(incident.hazards) | set(detect_hazards(text))
    vulnerable = set(incident.vulnerable_groups) | set(detect_vulnerable(text))
    people = incident.people_affected or 0

    hits: list[RuleHit] = []

    def hit(rule_id: str, level: str) -> None:
        hits.append(RuleHit(rule_id, level))

    if vulnerable & {"children", "elderly", "pregnant", "disabled"} and hazards & IMMEDIATE_HAZARDS:
        hit("R1", "critical")
    if hazards & {"not_breathing", "unconscious"}:
        hit("R2", "critical")
    if "trapped" in hazards:
        hit("R3", "high")
    if "rising_water" in hazards:
        hit("R4", "high")
    if "fire" in hazards:
        hit("R5", "high")
    if hazards & {"bleeding", "medical_emergency"}:
        hit("R6", "high")
    if "collapse" in hazards:
        hit("R7", "high")
    if people >= 10:
        hit("R8", "high")
    if "missing_child" in hazards:
        hit("R9", "high")
    if "no_food_water" in hazards and vulnerable & {"children", "elderly", "pregnant", "disabled"}:
        hit("R10", "high")
    if "trapped" in hazards and ("fire" in hazards or "collapse" in hazards):
        hit("R11", "critical")
    if "injured" in vulnerable:
        hit("R12", "high")

    final = incident.ai_urgency
    for h in hits:
        final = _max(final, h.raises_to)

    uncertain = incident.confidence < CONFIDENCE_FLOOR or (
        incident.incident_type == "unclear" and not hazards
    )
    if uncertain:
        hits.append(RuleHit("U1", final))

    # record keyword-derived facts transparently
    known = {c.text.lower() for c in incident.claims}
    for h in sorted(hazards - set(incident.hazards)):
        prefix = "Keyword check found" if lang == "en" else "कीवर्ड जांच में मिला"
        label = f"{prefix}: {HAZARD_LABEL[h][lang]}"
        if label.lower() not in known:
            incident.claims.append(Claim(text=label, source="stated_by_user"))
    return RuleOutcome(
        ai_urgency=incident.ai_urgency,
        final_urgency=final,
        hits=hits,
        uncertain=uncertain,
        hazards=sorted(hazards),
        vulnerable=sorted(vulnerable),
    )
