"""Pydantic schemas. Gemini-facing models have NO default values (schema-friendly)."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, field_validator

IncidentType = Literal[
    "flood", "fire", "accident", "medical", "missing_person",
    "food_shortage", "earthquake", "other", "unclear",
]
Urgency = Literal["low", "medium", "high", "critical"]
ClaimSource = Literal["observed_in_image", "stated_by_user", "ai_inference"]
InputLang = Literal["en", "hi", "hinglish"]
Vulnerable = Literal["children", "elderly", "pregnant", "disabled", "injured"]
Hazard = Literal[
    "rising_water", "trapped", "fire", "bleeding", "unconscious", "not_breathing",
    "collapse", "no_food_water", "missing_child", "medical_emergency",
]

URGENCY_ORDER: list[str] = ["low", "medium", "high", "critical"]


def _clip(value: str, n: int) -> str:
    return (value or "").strip()[:n]


class Claim(BaseModel):
    text: str
    source: ClaimSource

    @field_validator("text", mode="before")
    @classmethod
    def _t(cls, v):
        return _clip(str(v), 300)


class IncidentExtraction(BaseModel):
    incident_type: IncidentType
    summary: str
    location_text: Optional[str]
    people_affected: Optional[int]
    vulnerable_groups: List[Vulnerable]
    hazards: List[Hazard]
    ai_urgency: Urgency
    confidence: float
    claims: List[Claim]
    needs_verification: List[str]
    input_language: InputLang

    @field_validator("confidence", mode="before")
    @classmethod
    def _conf(cls, v):
        try:
            return max(0.0, min(1.0, float(v)))
        except (TypeError, ValueError):
            return 0.0

    @field_validator("summary", mode="before")
    @classmethod
    def _sum(cls, v):
        return _clip(str(v), 400)

    @field_validator("location_text", mode="before")
    @classmethod
    def _loc(cls, v):
        return _clip(v, 200) or None if v else None

    @field_validator("people_affected", mode="before")
    @classmethod
    def _people(cls, v):
        if v is None:
            return None
        try:
            n = int(v)
        except (TypeError, ValueError):
            return None
        return n if 0 < n < 100000 else None

    @field_validator("needs_verification", mode="before")
    @classmethod
    def _nv(cls, v):
        return [_clip(str(x), 200) for x in (v or [])][:8]

    @field_validator("claims", mode="before")
    @classmethod
    def _claims(cls, v):
        return list(v or [])[:12]


class ActionPlan(BaseModel):
    do_now: List[str]
    do_next: List[str]
    dont_do: List[str]
    selected_contact_ids: List[str]

    @field_validator("do_now", "do_next", "dont_do", mode="before")
    @classmethod
    def _lines(cls, v):
        return [_clip(str(x), 240) for x in (v or [])][:6]


class ForwardedAnalysis(BaseModel):
    verdict: Literal["likely_misleading", "unverified", "low_concern"]
    summary: str
    red_flags: List[str]
    verification_steps: List[str]

    @field_validator("red_flags", "verification_steps", mode="before")
    @classmethod
    def _lines(cls, v):
        return [_clip(str(x), 240) for x in (v or [])][:8]
