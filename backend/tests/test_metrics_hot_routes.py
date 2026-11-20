"""The four SLO routes have their own histograms with usable buckets (m2.5.2)."""

from app.core.metrics import MetricsMiddleware, metrics


def test_each_slo_route_maps_to_a_named_histogram():
    expected = {
        ("POST", "/api/v1/recovery"): "checkin",
        ("GET", "/api/v1/decision/today"): "decision",
        ("POST", "/api/v1/workouts"): "generate",
        ("PATCH", "/api/v1/workouts/{id}"): "complete",
    }
    assert expected == MetricsMiddleware.HOT_ROUTES
    for name in expected.values():
        assert name in metrics.route_latencies


def test_a_workout_id_does_not_create_a_new_series():
    normalized = MetricsMiddleware._normalize_path("/api/v1/workouts/3f2b4c5d-6e7f-4a1b-8c9d-0e1f2a3b4c5d")
    assert normalized == "/api/v1/workouts/{id}"
    assert MetricsMiddleware._hot_route("PATCH", normalized) == "complete"


def test_every_route_histogram_is_rendered_under_its_own_name():
    text = metrics.render()
    for name, histogram in metrics.route_latencies.items():
        assert f"# HELP {histogram.name}" in text, name
        assert f'{histogram.name}_bucket{{le="+Inf"}}' in text


def test_the_decision_buckets_can_measure_the_600ms_budget():
    # A budget is only measurable when a bucket boundary sits at or below it.
    decision = metrics.route_latencies["decision"]
    assert any(bound <= 0.6 for bound in decision.buckets)
