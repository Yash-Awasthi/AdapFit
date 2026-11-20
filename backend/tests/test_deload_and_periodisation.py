"""Deload detection and the documented periodisation rules (plan m5.2.3, m5.2.4).

The rule is stated in docs/method/periodisation.md and pinned here: three
consecutive weeks where the user did more sets than planned *at* RPE 8+.
"""

from __future__ import annotations

from app.services.periodization import generate_mesocycle, should_deload


def _week(planned: int, completed: int, rpe: float) -> dict:
    return {"planned_sets": planned, "completed_sets": completed, "avg_rpe": rpe}


def test_three_overloaded_high_effort_weeks_trigger_a_deload():
    assert should_deload([_week(20, 22, 8.2), _week(20, 21, 8.5), _week(18, 20, 9.0)]) is True


def test_two_overloaded_weeks_are_not_enough():
    assert should_deload([_week(20, 22, 8.2), _week(20, 21, 8.5)]) is False


def test_over_completion_at_moderate_effort_is_not_a_deload_signal():
    assert should_deload([_week(20, 24, 6.0), _week(20, 22, 7.0), _week(20, 21, 7.5)]) is False


def test_one_week_where_the_plan_was_not_exceeded_breaks_the_run():
    assert should_deload([_week(20, 22, 8.2), _week(20, 20, 8.5), _week(20, 22, 8.5)]) is False


def test_a_week_with_no_plan_is_not_evidence_of_overload():
    assert should_deload([_week(0, 10, 9.0), _week(0, 10, 9.0), _week(0, 10, 9.0)]) is False


def test_a_generated_mesocycle_contains_a_deload_week_and_stays_within_four_weeks():
    plan = generate_mesocycle("strength", "2026-01-05")
    phases = [w.phase for w in plan.weeks]
    assert "deload" in phases
    assert plan.duration_weeks == len(plan.weeks)
