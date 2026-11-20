"""Property tests for the scoring pipeline (plan m2.2.4).

Example-based tests say "this input produces this output". These say what must be
true of *every* input, which is the part a rule change tends to break quietly:

* a recovery score is always a whole number inside the scale the UI promises;
* more sleep never lowers the score;
* a missing domain is handled by the documented weights instead of a NaN;
* the same inputs always produce the same decision.

Hypothesis shrinks a failure to the smallest input that shows it, so a failure
message names the signal that stopped working rather than a 40-line payload.
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from app.models.schemas import SubjectiveCheckin, UserBaseline, WearableBiometrics
from app.services.daily_decision import Decision, DecisionSignals, decide
from app.services.recovery_engine import RecoveryEngine

# Values inside the physiological ranges the request models accept. Outside them
# pydantic rejects the payload before the engine runs, so they are not inputs the
# engine can ever see.
_SLEEP = st.floats(min_value=0.0, max_value=16.0, allow_nan=False, allow_infinity=False)
_EFFICIENCY = st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)
_HRV = st.floats(min_value=5.0, max_value=200.0, allow_nan=False, allow_infinity=False)
_RATING = st.integers(min_value=1, max_value=10)
_LOAD = st.floats(min_value=0.0, max_value=5000.0, allow_nan=False, allow_infinity=False)
_MAYBE = st.one_of(st.none(), st.just(0.0))


def _checkin(soreness: int, fatigue: int, stress: int) -> SubjectiveCheckin:
    return SubjectiveCheckin(soreness=soreness, fatigue=fatigue, stress=stress, sore_muscle_groups=[])


@settings(max_examples=150, deadline=None)
@given(
    sleep=_SLEEP,
    efficiency=st.one_of(st.none(), _EFFICIENCY),
    hrv=st.one_of(st.none(), _HRV),
    soreness=_RATING,
    fatigue=_RATING,
    stress=_RATING,
    acute=st.one_of(st.none(), _LOAD),
    chronic=st.one_of(st.none(), _LOAD),
)
def test_a_recovery_score_is_always_a_whole_number_on_the_published_scale(
    sleep, efficiency, hrv, soreness, fatigue, stress, acute, chronic
):
    result = RecoveryEngine.compute_daily_recovery(
        WearableBiometrics(sleep_duration_hours=sleep, sleep_efficiency_pct=efficiency, hrv_rmssd=hrv),
        _checkin(soreness, fatigue, stress),
        UserBaseline(user_id="u", sleep_target_hours=8.0),
        acute_load=acute,
        chronic_load=chronic,
    )
    assert isinstance(result.recovery_score, int)
    assert 0 <= result.recovery_score <= 100
    assert result.recovery_score == result.recovery_score  # never NaN


@settings(max_examples=200, deadline=None)
@given(low=_SLEEP, high=_SLEEP, efficiency=_EFFICIENCY, soreness=_RATING, fatigue=_RATING, stress=_RATING)
def test_more_sleep_never_lowers_the_recovery_score(low, high, efficiency, soreness, fatigue, stress):
    """Monotone in sleep duration: the short night is never the better night."""
    low, high = min(low, high), max(low, high)

    def score(hours: float) -> int:
        return RecoveryEngine.compute_daily_recovery(
            WearableBiometrics(sleep_duration_hours=hours, sleep_efficiency_pct=efficiency, hrv_rmssd=None),
            _checkin(soreness, fatigue, stress),
            UserBaseline(user_id="u", sleep_target_hours=8.0),
        ).recovery_score

    assert score(low) <= score(high)


@settings(max_examples=100, deadline=None)
@given(soreness=_RATING, fatigue=_RATING, stress=_RATING)
def test_missing_domains_fall_back_to_the_documented_weights(soreness, fatigue, stress):
    """No wearable at all ⇒ 55% sleep + 45% subjective, both at their neutral default.

    The engine substitutes 70 for an absent sleep signal, so the composite must be
    0.55*70 + 0.45*subjective with no ACWR term — this is the weight rule the plan
    asks to keep honest when a domain is absent.
    """
    checkin = _checkin(soreness, fatigue, stress)
    subjective = RecoveryEngine.calculate_subjective_score(checkin)
    result = RecoveryEngine.compute_daily_recovery(None, checkin, UserBaseline(user_id="u"))
    expected = int(round(0.55 * 70.0 + 0.45 * subjective))
    assert result.recovery_score == expected
    assert result.metrics_breakdown.hrv_z_score is None
    assert result.metrics_breakdown.sleep_score == 70.0


@settings(max_examples=60, deadline=None)
@given(
    score=st.one_of(st.none(), st.floats(min_value=0.0, max_value=100.0, allow_nan=False)),
    sleep=st.one_of(st.none(), _SLEEP),
    acwr=st.one_of(st.none(), st.floats(min_value=0.0, max_value=3.0, allow_nan=False)),
    soreness=st.one_of(st.none(), st.floats(min_value=1.0, max_value=10.0, allow_nan=False)),
    fatigue=st.one_of(st.none(), st.floats(min_value=1.0, max_value=10.0, allow_nan=False)),
    pain=st.booleans(),
    illness=st.booleans(),
    completeness=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
)
def test_the_same_signals_always_produce_the_same_decision(
    score, sleep, acwr, soreness, fatigue, pain, illness, completeness
):
    signals = DecisionSignals(
        recovery_score=score,
        sleep_hours=sleep,
        acwr=acwr,
        soreness=soreness,
        fatigue=fatigue,
        pain_flagged=pain,
        illness_flagged=illness,
        data_completeness=completeness,
    )
    first, second = decide(signals), decide(signals)
    assert first.to_dict() == second.to_dict()
    assert first.decision == second.decision


@settings(max_examples=100, deadline=None)
@given(
    pain=st.booleans(),
    illness=st.booleans(),
    score=st.one_of(st.none(), st.floats(min_value=0.0, max_value=100.0, allow_nan=False)),
)
def test_a_safety_flag_never_makes_the_day_harder(pain, illness, score):
    """The override rule: pain or illness can only move the decision towards rest."""
    order = [Decision.TRAIN, Decision.REDUCE, Decision.RECOVER, Decision.REST]

    plain = decide(DecisionSignals(recovery_score=score))
    flagged = decide(DecisionSignals(recovery_score=score, pain_flagged=pain, illness_flagged=illness))

    assert order.index(flagged.decision) >= order.index(plain.decision)
    if pain or illness:
        assert flagged.decision is Decision.REST
        assert flagged.safety_override in {"pain", "illness"}
        assert flagged.intensity_ceiling_pct == 0
