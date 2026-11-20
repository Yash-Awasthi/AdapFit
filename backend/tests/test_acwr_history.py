"""ACWR is silent until it has 28 days of logs, and the decision says so (plan m5.1.2)."""

from datetime import UTC, datetime, timedelta

from app.core.workout_metrics import acwr_ratio
from app.services.fitness.daily_decision import ACWR_MIN_DAYS, DecisionSignals, decide, signals_from_logs

TODAY = datetime(2026, 3, 1, tzinfo=UTC)


def _logs(days: int, load: float = 300.0) -> list[dict]:
    return [
        {"session_load": load, "recorded_at": (TODAY - timedelta(days=offset)).isoformat()} for offset in range(days)
    ]


def test_less_than_the_documented_history_yields_no_ratio():
    assert ACWR_MIN_DAYS == 28
    assert acwr_ratio(_logs(10), TODAY.date()) is None
    assert acwr_ratio(_logs(27), TODAY.date()) is None


def test_at_the_documented_history_the_ratio_appears():
    ratio = acwr_ratio(_logs(28), TODAY.date())
    assert ratio is not None and 0.5 <= ratio <= 1.5


def test_signals_mark_that_load_is_waiting_for_history():
    waiting = signals_from_logs(None, None, acwr_ratio(_logs(5), TODAY.date()), _logs(5))
    assert waiting.acwr is None and waiting.acwr_waiting_for_history is True

    ready = signals_from_logs(None, None, 1.1, _logs(30))
    assert ready.acwr == 1.1 and ready.acwr_waiting_for_history is False


def test_the_decision_says_why_load_was_ignored():
    result = decide(signals_from_logs(None, None, None, _logs(5)))
    assert any("28 days" in c for c in result.cautions)
    assert "acwr" not in result.signals_used


def test_no_caution_when_there_are_no_logs_at_all():
    result = decide(signals_from_logs(None, None, None, []))
    assert not any("28 days" in c for c in result.cautions)


def test_a_ready_decision_uses_load_and_does_not_apologise():
    result = decide(DecisionSignals(recovery_score=70, acwr=1.1))
    assert result.signals_used["acwr"] == 1.1
    assert not any("28 days" in c for c in result.cautions)
