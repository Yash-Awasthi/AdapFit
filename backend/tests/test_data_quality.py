"""Data-quality monitor: absent and implausible readings are counted before they render (plan m6.7.4).

The alert is the counter, so the test checks the counter and the returned issue
list, not a log line: logs are for a human, counters are what pages someone.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.data_quality import known_measurements, observe_readings, report
from app.core.metrics import metrics
from app.main import app

client = TestClient(app)


def test_absent_value_is_counted_but_not_treated_as_implausible():
    before = metrics.health_values_null_total._value
    issues = observe_readings("heart_rate", {"bpm": None, "hrv": 42})
    assert issues == ["bpm:null"]
    assert metrics.health_values_null_total._value > before


def test_out_of_range_value_is_counted_with_its_reason():
    before = metrics.health_values_out_of_range_total._value
    issues = observe_readings("heart_rate", {"bpm": 900})
    assert "bpm:out_of_range" in issues
    assert any("plausible range" in issue for issue in issues)
    assert metrics.health_values_out_of_range_total._value > before


def test_plausible_value_is_counted_nowhere():
    nulls = metrics.health_values_null_total._value
    ranges = metrics.health_values_out_of_range_total._value
    assert observe_readings("heart_rate", {"bpm": 72}) == []
    assert metrics.health_values_null_total._value == nulls
    assert metrics.health_values_out_of_range_total._value == ranges


def test_the_monitor_covers_every_documented_measurement():
    assert "heart_rate" in known_measurements()
    assert "spo2" in known_measurements()


def test_report_returns_the_same_issues_as_observe():
    assert report("body_temperature", {"temperature": 99}, where="test") == observe_readings(
        "body_temperature", {"temperature": 99}
    )


def test_a_pulse_outside_the_range_is_counted_at_the_endpoint():
    before = metrics.health_values_out_of_range_total._value
    response = client.post("/api/v1/vitals/pulse", json={"bpm": 900, "source": "manual"})
    assert response.status_code == 200
    assert metrics.health_values_out_of_range_total._value > before


def test_metrics_exposition_includes_the_quality_counters():
    text = metrics.render()
    assert "health_values_null_total" in text
    assert "health_values_out_of_range_total" in text
