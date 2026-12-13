from core.keywords import detect_hazards, guess_type
from core.models import IncidentExtraction
from core.rules import apply_rules


def inc(**kw):
    base = dict(incident_type="flood", summary="s", location_text="X", people_affected=None, vulnerable_groups=[],
                hazards=[], ai_urgency="medium", confidence=0.8, claims=[], needs_verification=[], input_language="en")
    base.update(kw)
    return IncidentExtraction(**base)


def test_children_plus_rising_water_is_critical():
    out = apply_rules(inc(vulnerable_groups=["children"], hazards=["rising_water"], ai_urgency="high"), "")
    assert out.final_urgency == "critical" and out.overridden


def test_rules_never_lower_urgency():
    out = apply_rules(inc(ai_urgency="critical"), "all calm here")
    assert out.final_urgency == "critical"


def test_keywords_feed_rules_even_if_ai_missed_them():
    out = apply_rules(inc(ai_urgency="low"), "He is not breathing")
    assert out.final_urgency == "critical"


def test_hindi_and_hinglish_keywords():
    assert "rising_water" in detect_hazards("पानी बढ़ रहा है")
    assert "rising_water" in detect_hazards("bhai paani badh raha hai")
    assert "trapped" in detect_hazards("4 log phase hue hain")
    assert "missing_child" in detect_hazards("मेरा बच्चा बाज़ार में गुम हो गया")


def test_word_boundary_avoids_false_hits():
    assert "fire" not in detect_hazards("the bonfire festival")  # mid-word match is rejected
    assert guess_type("hello there") == "unclear"


def test_large_group_raises_to_high():
    assert apply_rules(inc(people_affected=12), "").final_urgency == "high"


def test_low_confidence_sets_uncertain_and_call_112():
    out = apply_rules(inc(incident_type="unclear", confidence=0.1, ai_urgency="low"), "help")
    assert out.uncertain and out.call_112_now


def test_keyword_claims_are_tagged_as_stated():
    i = inc(ai_urgency="low")
    apply_rules(i, "there is fire")
    assert any(c.source == "stated_by_user" for c in i.claims)
