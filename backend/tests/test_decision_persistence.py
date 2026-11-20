"""A decision is stored with its inputs, and ninety seeded days stay plausible (plan m5.1.2)."""

from fastapi.testclient import TestClient

from app.core.decision_log import DecisionLog
from app.main import app
from app.services.fitness.decision_replay import DAYS, simulate

c = TestClient(app)


def test_the_replay_is_deterministic():
    assert simulate() == simulate()


def test_ninety_days_are_not_all_rest():
    counts = simulate()
    total = sum(counts.values())
    assert total == DAYS
    assert counts.get("TRAIN", 0) / total >= 0.40
    assert counts.get("REST", 0) / total <= 0.10
    assert set(counts) <= {"TRAIN", "REDUCE", "RECOVER", "REST"}


def test_a_different_seed_moves_the_numbers():
    assert simulate(seed=7) != simulate(seed=8)


def test_the_log_keeps_the_inputs_beside_the_answer():
    log = DecisionLog()
    log.record("u1", "2026-03-01", {"decision": "TRAIN"}, {"signals": {"acwr": 1.1}})
    entry = log.get("u1", "2026-03-01")
    assert entry["decision"]["decision"] == "TRAIN"
    assert entry["inputs"]["signals"]["acwr"] == 1.1
    assert log.get("u1", "2026-03-02") is None


def test_the_log_refuses_a_non_iso_day_and_caps_history():
    log = DecisionLog()
    try:
        log.record("u2", "1 March", {}, {})
    except ValueError:
        pass
    else:
        raise AssertionError("a non-ISO day must be refused")
    for day in range(1, 32):
        log.record("u2", f"2027-01-{day:02d}", {"decision": "TRAIN"}, {})
    assert log.count("u2") == 31
    assert len(log.recent("u2", limit=5)) == 5


def test_today_is_recorded_and_can_be_re_explained():
    from datetime import date
    from uuid import uuid4

    user = f"dec-{uuid4().hex[:8]}"
    stamp = date.today().isoformat()
    check_in = {
        "user_id": user,
        "log_date": stamp,
        "wearable_data": {"hrv_rmssd": 52, "sleep_duration_hours": 7.5, "sleep_efficiency_pct": 88},
        "subjective_checkin": {"soreness": 8, "fatigue": 8, "stress": 3},
    }
    logged = c.post("/api/v1/recovery-logs", json=check_in)
    assert logged.status_code in (200, 201), logged.text

    today = c.get(f"/api/v1/decision/today?user_id={user}").json()
    assert today["decision"] is not None

    replay = c.get(f"/api/v1/decision/{stamp}?user_id={user}").json()
    assert replay["stored"] is True
    assert replay["decision"]["decision"] == today["decision"]
    assert replay["inputs"]["signals"] == today["signals_used"]

    missing = c.get(f"/api/v1/decision/1999-01-01?user_id={user}").json()
    assert missing["stored"] is False and missing["decision"] is None


def test_a_decision_explains_every_input_with_its_threshold():
    body = c.get("/api/v1/decision/today?user_id=no-checkin").json()
    assert body["decision"] is None
    from app.services.fitness.daily_decision import DecisionSignals, decide

    result = decide(DecisionSignals(recovery_score=80, sleep_hours=7.4, soreness=8, acwr=1.1)).to_dict()
    domains = {row["domain"]: row for row in result["contributions"]}
    assert domains["acwr"]["effect"] == "neutral"
    assert "1.5" in domains["acwr"]["threshold"]
    assert domains["recovery_score"]["effect"] == "raise"
    assert "probability" not in str(result).lower() and "% chance" not in str(result).lower()
