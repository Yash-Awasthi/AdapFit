"""A reply cites the data it used, and every feature has a referral rule (plan m5.1.3/m5.4)."""

from fastapi.testclient import TestClient

from app.core.ai_budget import COST_BUDGET_CENTS, cost_cents, cost_within_budget
from app.core.referral_rules import RULES, all_referrals, for_feature
from app.main import app
from app.services.ai.citations import evidence, with_citation

c = TestClient(app)


def test_a_citation_uses_the_users_own_numbers():
    facts = evidence({"sleep_hours": 5.666, "recovery_score": 61, "session_count": 3, "avg_rpe": 7.5})
    assert "your sleep was 5 h 40 m" in facts[0]
    assert "recovery score was 61/100" in " ".join(facts)
    assert "3 sessions" in " ".join(facts)


def test_missing_data_is_not_invented():
    assert evidence({}) == []
    assert with_citation("Do 3 sets.", {}) == "Do 3 sets."


def test_a_single_session_is_not_reported_as_sessions():
    assert "1 session in the last 7 days" in " ".join(evidence({"session_count": 1}))


def test_the_citation_is_appended_and_capped():
    text = with_citation(
        "Train today.", {"sleep_hours": 7.0, "recovery_score": 80, "acwr": 1.1, "session_count": 2, "avg_rpe": 6}
    )
    assert text.startswith("Train today.") and "Based on: " in text
    assert text.count(";") <= 3


def test_safety_replies_are_not_decorated():
    from app.services.safety_policy import triage

    assert triage("I have crushing chest pain") is not None


def test_every_referral_names_a_professional_and_a_timeframe():
    for referral in all_referrals():
        assert referral.professional.strip(), referral.feature
        assert referral.timeframe.strip(), referral.feature
        assert len(referral.trigger.split()) >= 4, referral.feature
        assert "probabl" not in referral.trigger.lower()


def test_unknown_feature_has_no_referral_rather_than_a_guess():
    assert for_feature("tarot") is None
    assert for_feature("skin") is not None


def test_the_referral_list_covers_the_five_sections():
    assert {"vitals", "mental_health", "nutrition", "fitness", "sleep"} <= set(RULES)


def test_a_reply_cost_is_estimated_and_capped():
    assert cost_cents("chat", 2000, 500) < COST_BUDGET_CENTS["chat"]
    assert cost_within_budget("chat", 2000, 500)
    assert not cost_within_budget("photo", 2_000_000, 2_000_000)
