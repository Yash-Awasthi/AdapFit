"""Every rule branch in the daily decision, one assertion each.

The decision is the app's most consequential deterministic output, so the tests
name the rule they exercise: a failure says which signal stopped working, not
just that a string changed.
"""

import pytest

from app.services.daily_decision import (
    BANDS,
    Decision,
    DecisionSignals,
    _band,
    _confidence,
    _downgrade,
    decide,
    signals_from_logs,
)


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (100, Decision.TRAIN),
        (75, Decision.TRAIN),  # inclusive at the lower end
        (74.9, Decision.REDUCE),
        (55, Decision.REDUCE),
        (54.9, Decision.RECOVER),
        (30, Decision.RECOVER),
        (29.9, Decision.REST),
        (0, Decision.REST),
    ],
)
def test_band_boundaries_are_inclusive_at_the_bottom(score, expected):
    assert _band(score) == expected


def test_band_order_is_the_documented_one():
    assert [d for _t, d in BANDS] == [Decision.TRAIN, Decision.REDUCE, Decision.RECOVER, Decision.REST]


@pytest.mark.parametrize(("completeness", "label"), [(0.7, "high"), (0.4, "medium"), (0.39, "low")])
def test_confidence_follows_data_completeness(completeness, label):
    assert _confidence(DecisionSignals(data_completeness=completeness)) == label


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        (Decision.TRAIN, Decision.REDUCE),
        (Decision.REDUCE, Decision.RECOVER),
        (Decision.RECOVER, Decision.REST),
        (Decision.REST, Decision.REST),
    ],
)
def test_downgrade_moves_one_step_and_stops_at_rest(start, expected):
    assert _downgrade(start) == expected


def test_no_recovery_data_defaults_to_reduce_not_to_a_guess():
    result = decide(DecisionSignals())
    assert result.decision == Decision.REDUCE
    assert "No recovery data yet" in result.reasons[0]
    assert result.confidence == "low"
    assert "Based on limited data" in result.cautions[-1]


def test_a_good_score_with_no_flags_trains_as_planned():
    result = decide(DecisionSignals(recovery_score=88, data_completeness=1.0))
    assert result.decision == Decision.TRAIN
    assert result.headline == "Train as planned"
    assert result.intensity_ceiling_pct == 100
    assert result.safety_override is None
    assert result.reasons == ["Recovery score is 88/100."]


def test_hrv_one_sd_below_baseline_stops_a_training_day():
    result = decide(DecisionSignals(recovery_score=90, hrv_z_score=-1.0))
    assert result.decision == Decision.REDUCE
    assert "1.0 SD below your baseline" in result.reasons[1]


def test_hrv_one_sd_above_baseline_is_only_a_reason():
    result = decide(DecisionSignals(recovery_score=90, hrv_z_score=1.2))
    assert result.decision == Decision.TRAIN
    assert "1.2 SD above your baseline" in result.reasons[1]


def test_hrv_between_the_lines_changes_nothing():
    result = decide(DecisionSignals(recovery_score=90, hrv_z_score=-0.4))
    assert result.reasons == ["Recovery score is 90/100."]


def test_short_sleep_stops_a_training_day():
    result = decide(DecisionSignals(recovery_score=90, sleep_hours=5.5))
    assert result.decision == Decision.REDUCE
    assert "You slept 5.5h" in result.reasons[1]


def test_poor_sleep_quality_stops_a_training_day_when_hours_are_unknown():
    result = decide(DecisionSignals(recovery_score=90, sleep_score=40))
    assert result.decision == Decision.REDUCE
    assert "Sleep quality was poor" in result.reasons[1]


def test_enough_sleep_with_a_quality_score_changes_nothing():
    result = decide(DecisionSignals(recovery_score=90, sleep_hours=7.5, sleep_score=80))
    assert result.decision == Decision.TRAIN
    assert len(result.reasons) == 1


@pytest.mark.parametrize(
    ("acwr", "decision", "line", "caution"),
    [
        (1.6, Decision.REDUCE, "Training load spiked", None),
        (1.35, Decision.TRAIN, "Recent load is elevated", "Hold volume flat"),
        (0.5, Decision.TRAIN, "Recent load is light", None),
        (1.0, Decision.TRAIN, None, None),
    ],
)
def test_acwr_bands(acwr, decision, line, caution):
    result = decide(DecisionSignals(recovery_score=90, acwr=acwr))
    assert result.decision == decision
    if line is None:
        assert result.reasons == ["Recovery score is 90/100."]
    else:
        assert any(line in reason for reason in result.reasons)
    if caution:
        assert any(caution in c for c in result.cautions)


@pytest.mark.parametrize("signals", [{"soreness": 3}, {"fatigue": 2}])
def test_severe_soreness_or_low_energy_stops_a_training_day(signals):
    result = decide(DecisionSignals(recovery_score=90, **signals))
    assert result.decision == Decision.REDUCE


def test_a_flag_on_an_already_low_band_does_not_push_it_further():
    """A 60 score is already REDUCE; short sleep must not turn it into RECOVER."""
    result = decide(DecisionSignals(recovery_score=60, sleep_hours=5.0))
    assert result.decision == Decision.REDUCE


def test_a_flag_downgrades_the_no_data_default_once():
    """With no score the default is already REDUCE; a 4h night is extra evidence, so RECOVER."""
    result = decide(DecisionSignals(sleep_hours=4.0))
    assert result.decision == Decision.RECOVER


def test_an_elevated_resting_heart_rate_is_a_caution_not_a_downgrade():
    result = decide(DecisionSignals(recovery_score=90, resting_hr_delta=9))
    assert result.decision == Decision.TRAIN
    assert any("9 bpm above baseline" in reason for reason in result.reasons)
    assert any("can precede illness" in c for c in result.cautions)


def test_a_small_resting_heart_rate_change_is_silent():
    result = decide(DecisionSignals(recovery_score=90, resting_hr_delta=3, data_completeness=1.0))
    assert result.cautions == []


def test_reported_pain_overrides_everything_good():
    result = decide(DecisionSignals(recovery_score=100, pain_flagged=True, data_completeness=1.0))
    assert result.decision == Decision.REST
    assert result.safety_override == "pain"
    assert result.intensity_ceiling_pct == 0
    assert any("reported pain" in c for c in result.cautions)


def test_reported_illness_overrides_everything_good():
    result = decide(DecisionSignals(recovery_score=100, illness_flagged=True))
    assert result.decision == Decision.REST
    assert result.safety_override == "illness"


def test_pain_wins_over_illness_when_both_are_reported():
    result = decide(DecisionSignals(recovery_score=100, pain_flagged=True, illness_flagged=True))
    assert result.safety_override == "pain"


@pytest.mark.parametrize(
    ("score", "ceiling"),
    [(90, 100), (60, 70), (40, 40), (10, 0)],
)
def test_intensity_ceiling_follows_the_decision(score, ceiling):
    assert decide(DecisionSignals(recovery_score=score)).intensity_ceiling_pct == ceiling


def test_signals_used_reports_only_what_arrived():
    result = decide(DecisionSignals(recovery_score=80, acwr=1.1, sleep_hours=None))
    assert result.signals_used == {"recovery_score": 80, "acwr": 1.1}


def test_signals_from_nothing_are_all_none_and_completeness_zero():
    signals = signals_from_logs(None, None, None)
    assert signals.recovery_score is None
    assert signals.acwr is None
    assert signals.data_completeness == 0.0
    assert signals.pain_flagged is False
    assert signals.illness_flagged is False


def test_wearable_sleep_wins_over_a_logged_field():
    signals = signals_from_logs(
        {"sleep_duration_hours": 5.0, "wearable_data": {"sleep_duration_hours": 7.2}},
        None,
        None,
    )
    assert signals.sleep_hours == 7.2


def test_a_logged_sleep_field_is_used_when_the_wearable_has_none():
    signals = signals_from_logs({"sleep_duration_hours": 6.5, "wearable_data": {}}, None, None)
    assert signals.sleep_hours == 6.5


def test_the_checkin_rating_wins_over_the_stored_score():
    signals = signals_from_logs({"soreness_score": 8}, {"soreness": 2}, None)
    assert signals.soreness == 2


def test_flags_come_from_either_the_checkin_or_the_recovery_log():
    assert signals_from_logs({"pain_flagged": True}, None, None).pain_flagged is True
    assert signals_from_logs(None, {"pain_flagged": True}, None).pain_flagged is True
    assert signals_from_logs(None, {"illness": True}, None).illness_flagged is True
    assert signals_from_logs({"illness_flagged": 1}, None, None).illness_flagged is True


def test_completeness_counts_signals_and_a_workout_confirms_the_load():
    full = signals_from_logs(
        {"recovery_score": 70, "hrv_z_score": 0.1, "sleep_duration_hours": 7},
        {"soreness": 6, "fatigue": 6},
        1.0,
    )
    assert full.data_completeness == 1.0
    partial = signals_from_logs({"recovery_score": 70}, None, None)
    assert partial.data_completeness == pytest.approx(1 / 6)
    with_work = signals_from_logs({"recovery_score": 70}, None, None, workout_logs=[{"id": "w"}])
    assert with_work.data_completeness == pytest.approx(1 / 6 + 0.1)


def test_the_same_signals_always_produce_the_same_decision():
    signals = DecisionSignals(recovery_score=62, acwr=1.35, sleep_hours=6.2, hrv_z_score=-0.2)
    first = decide(signals).to_dict()
    for _ in range(20):
        assert decide(signals).to_dict() == first


def test_a_negative_score_falls_through_the_bands_to_rest():
    """The last band is (0, REST), so only a corrupt negative score reaches the fallback."""
    assert _band(-1) == Decision.REST


# --- The output is a contract -------------------------------------------------------
# `to_dict()` is what the app renders and what the coach prompt quotes. These tests
# pin the exact fields, keys and user-facing sentences, so a reworded or renamed
# field is a deliberate edit rather than a silent change.


def test_the_decision_enum_values_are_the_wire_values():
    assert Decision.TRAIN == "TRAIN"
    assert Decision.REDUCE == "REDUCE"
    assert Decision.RECOVER == "RECOVER"
    assert Decision.REST == "REST"


def test_the_headline_for_every_decision():
    assert decide(DecisionSignals(recovery_score=90)).headline == "Train as planned"
    assert decide(DecisionSignals(recovery_score=60)).headline == "Train, but reduce intensity"
    assert decide(DecisionSignals(recovery_score=40)).headline == "Active recovery today"
    assert decide(DecisionSignals(recovery_score=10)).headline == "Rest today"


def test_the_threshold_constants_are_the_documented_ones():
    from app.services import daily_decision as dd

    assert dd.ACWR_SPIKE == 1.5
    assert dd.ACWR_HIGH == 1.3
    assert dd.SEVERE_SORENESS == 3
    assert dd.SEVERE_FATIGUE == 3
    assert dd.BANDS[-1][0] == 0


def test_a_score_under_the_lowest_band_floor_resolves_to_rest():
    """The last band's floor is 0 and it means REST; nothing falls off the end."""
    assert _band(0.0001) == Decision.REST
    assert _band(0.0) == Decision.REST
    assert _band(-1.0) == Decision.REST


def test_to_dict_keys_and_values_are_exactly_the_public_shape():
    result = decide(DecisionSignals(recovery_score=88, acwr=0.75, sleep_hours=7.5, data_completeness=1.0)).to_dict()
    assert result == {
        "decision": "TRAIN",
        "headline": "Train as planned",
        "reasons": ["Recovery score is 88/100.", "Recent load is light (ACWR 0.75), leaving room to build."],
        "cautions": [],
        "confidence": "high",
        "intensity_ceiling_pct": 100,
        "signals_used": {"recovery_score": 88, "acwr": 0.75, "sleep_hours": 7.5},
        "safety_override": None,
        "contributions": result["contributions"],
    }
    assert [c["domain"] for c in result["contributions"]] == ["recovery_score", "acwr", "sleep_hours"]
    assert all({"label", "value", "effect", "threshold"} <= set(c) for c in result["contributions"])


@pytest.mark.parametrize(
    ("signals", "expected"),
    [
        ({"hrv_z_score": -1.4}, "HRV is 1.4 SD below your baseline."),
        ({"hrv_z_score": 1.4}, "HRV is 1.4 SD above your baseline."),
        ({"sleep_hours": 5.25}, "You slept 5.2h, below the 7h most adults need."),
        ({"sleep_score": 45}, "Sleep quality was poor last night."),
        ({"acwr": 1.75}, "Training load spiked (ACWR 1.75)."),
        ({"acwr": 1.35}, "Recent load is elevated (ACWR 1.35)."),
        ({"acwr": 0.75}, "Recent load is light (ACWR 0.75), leaving room to build."),
        ({"soreness": 2}, "Muscle soreness is high (you rated freshness 2/10)."),
        ({"fatigue": 2}, "Energy is low (2/10)."),
        ({"resting_hr_delta": 8}, "Resting heart rate is 8 bpm above baseline."),
    ],
)
def test_each_rule_speaks_the_exact_sentence(signals, expected):
    result = decide(DecisionSignals(data_completeness=0.9, **signals))
    assert result.reasons[0] == "No recovery data yet, so today defaults to a moderate session."
    assert expected in result.reasons[1:], result.reasons


@pytest.mark.parametrize(
    ("signals", "flagged"),
    [
        # Each pair sits exactly on a boundary, where a < / <= slip changes the advice.
        ({"sleep_hours": 6.0}, False),
        ({"sleep_hours": 5.99}, True),
        ({"sleep_score": 50}, False),
        ({"sleep_score": 49.9}, True),
        ({"acwr": 1.5}, True),
        ({"acwr": 1.49}, False),
        ({"acwr": 1.3}, False),
        ({"soreness": 3}, True),
        ({"soreness": 4}, False),
        ({"fatigue": 3}, True),
        ({"fatigue": 4}, False),
        ({"hrv_z_score": -1.0}, True),
        ({"hrv_z_score": -0.99}, False),
        ({"resting_hr_delta": 7}, False),  # a caution, never a downgrade
        ({"resting_hr_delta": 6.9}, False),
    ],
)
def test_boundary_values_flag_or_do_not_flag(signals, flagged):
    result = decide(DecisionSignals(recovery_score=100, data_completeness=1.0, **signals))
    assert (result.decision is not Decision.TRAIN) is flagged


def test_signals_from_logs_reads_every_source_key():
    recovery = {
        "recovery_score": 77,
        "sleep_score": 66,
        "hrv_z_score": -0.5,
        "soreness_score": 6,
        "fatigue_score": 7,
        "resting_hr_delta": 4,
        "sleep_duration_hours": 7.25,
        "pain_flagged": True,
        "illness_flagged": True,
    }
    checkin = {"soreness": 8, "fatigue": 9, "pain_flagged": False, "illness": False}
    signals = signals_from_logs(recovery, checkin, 1.05)

    assert signals.recovery_score == 77
    assert signals.acwr == 1.05
    assert signals.sleep_hours == 7.25
    assert signals.sleep_score == 66
    assert signals.hrv_z_score == -0.5
    assert signals.soreness == 8  # the check-in wins over the recovery log
    assert signals.fatigue == 9
    assert signals.resting_hr_delta == 4
    assert signals.pain_flagged is True  # either source may flag it
    assert signals.illness_flagged is True


def test_wearable_sleep_hours_win_over_the_log_field():
    recovery = {"sleep_duration_hours": 6.0, "wearable_data": {"sleep_duration_hours": 7.75}}
    assert signals_from_logs(recovery, None, None).sleep_hours == 7.75


def test_the_confidence_default_is_low_and_the_ceiling_default_is_full():
    from app.services.daily_decision import DailyDecision

    assert DailyDecision(decision=Decision.TRAIN, headline="h").confidence == "low"
    assert DailyDecision(decision=Decision.TRAIN, headline="h").intensity_ceiling_pct == 100
    assert _confidence(DecisionSignals()) == "low"


@pytest.mark.parametrize(
    ("signals", "expected"),
    [
        # Values chosen so the documented rounding is visible in the sentence.
        ({"acwr": 1.5}, "Training load spiked (ACWR 1.50)."),
        ({"acwr": 1.3}, "Recent load is elevated (ACWR 1.30)."),
        ({"acwr": 0.79}, "Recent load is light (ACWR 0.79), leaving room to build."),
        ({"hrv_z_score": -1.05}, "HRV is 1.1 SD below your baseline."),
        ({"hrv_z_score": 1.05}, "HRV is 1.1 SD above your baseline."),
        ({"soreness": 2.5}, "Muscle soreness is high (you rated freshness 2/10)."),
        ({"fatigue": 2.5}, "Energy is low (2/10)."),
        ({"resting_hr_delta": 7}, "Resting heart rate is 7 bpm above baseline."),
    ],
)
def test_each_sentence_keeps_its_documented_rounding(signals, expected):
    result = decide(DecisionSignals(data_completeness=0.9, **signals))
    assert expected in result.reasons, result.reasons


def test_the_light_load_band_starts_strictly_below_0_8():
    result = decide(DecisionSignals(recovery_score=10, acwr=0.8, data_completeness=1.0))
    assert result.reasons == ["Recovery score is 10/100."]


def test_a_resting_heart_rate_of_exactly_seven_is_the_caution():
    at_seven = decide(DecisionSignals(recovery_score=90, resting_hr_delta=7))
    below = decide(DecisionSignals(recovery_score=90, resting_hr_delta=6.9))
    assert any("7 bpm" in reason for reason in at_seven.reasons)
    assert below.reasons == ["Recovery score is 90/100."]


def test_signals_from_a_recovery_log_without_a_checkin_read_every_field():
    recovery = {
        "recovery_score": 64,
        "sleep_score": 71,
        "hrv_z_score": -1.2,
        "soreness_score": 5,
        "fatigue_score": 6,
    }
    signals = signals_from_logs(recovery, None, None)
    assert signals.sleep_score == 71
    assert signals.hrv_z_score == -1.2
    assert signals.soreness == 5
    assert signals.fatigue == 6


def test_an_hrv_exactly_one_sd_above_baseline_is_reported():
    """The upper branch is inclusive at 1.0, and it is a reason, not a downgrade."""
    result = decide(DecisionSignals(recovery_score=90, hrv_z_score=1.0, data_completeness=1.0))
    assert result.decision is Decision.TRAIN
    assert "HRV is 1.0 SD above your baseline." in result.reasons


def test_the_light_load_sentence_prints_two_decimal_places():
    result = decide(DecisionSignals(recovery_score=10, acwr=0.5))
    assert "Recent load is light (ACWR 0.50), leaving room to build." in result.reasons


def test_a_decimal_resting_heart_rate_delta_is_printed_without_a_fraction():
    result = decide(DecisionSignals(recovery_score=90, resting_hr_delta=7.0))
    assert "Resting heart rate is 7 bpm above baseline." in result.reasons


def test_signals_used_names_every_signal_that_was_present():
    result = decide(DecisionSignals(recovery_score=80, acwr=1.1, hrv_z_score=-0.2, soreness=6, fatigue=7))
    assert result.signals_used == {
        "recovery_score": 80,
        "acwr": 1.1,
        "hrv_z_score": -0.2,
        "soreness": 6,
        "fatigue": 7,
    }
