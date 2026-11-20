"""The daily decision is computed once per check-in, not once per request.

Today, Train and the workout generator ask for the same decision in one screen
pass. Caching it is only safe because the key includes the check-in that produced
it: a new check-in is a new key, so no invalidation call can be forgotten
(plan m3.3.1).
"""

from __future__ import annotations

import asyncio

from app.api.v1.endpoints import decision as decision_endpoint
from app.core import decision_cache

LOG = {
    "id": "log-1",
    "log_date": "2026-11-24",
    "recovery_score": 72,
    "hrv_rmssd": 55.0,
    "resting_hr_delta": -2,
    "soreness_score": 3,
    "fatigue_score": 4,
    "stress_score": 3,
    "sore_muscle_groups": ["hamstrings"],
    "pain_flagged": False,
    "illness_flagged": False,
}


def setup_function() -> None:
    decision_cache.clear()


def test_a_new_check_in_is_a_new_key():
    decision_cache.put("u1", "2026-11-24", LOG, {"decision": "TRAIN"})
    assert decision_cache.get("u1", "2026-11-24", LOG) == {"decision": "TRAIN"}
    changed = {**LOG, "recovery_score": 41}
    assert decision_cache.get("u1", "2026-11-24", changed) is None


def test_the_endpoint_computes_once_for_the_same_check_in(monkeypatch):
    calls = {"n": 0}

    async def fake_decision_for(user_id, recovery_log):
        calls["n"] += 1
        return type("D", (), {"to_dict": lambda self: {"decision": "TRAIN", "confidence": 0.8}})()

    async def latest(getter, *args):
        return dict(LOG)

    monkeypatch.setattr(decision_endpoint, "decision_for", fake_decision_for)
    monkeypatch.setattr(decision_endpoint, "_latest", latest)

    first = asyncio.run(decision_endpoint.decision_today(user_id="u1", day="2026-11-24"))
    second = asyncio.run(decision_endpoint.decision_today(user_id="u1", day="2026-11-24"))

    assert calls["n"] == 1, "second request hit storage again"
    assert first == second
    assert first["user_id"] == "u1"


def test_a_new_check_in_recomputes(monkeypatch):
    calls = {"n": 0}
    state = {"log": dict(LOG)}

    async def fake_decision_for(user_id, recovery_log):
        calls["n"] += 1
        return type("D", (), {"to_dict": lambda self: {"decision": "TRAIN", "score": recovery_log["recovery_score"]}})()

    async def latest(getter, *args):
        return dict(state["log"])

    monkeypatch.setattr(decision_endpoint, "decision_for", fake_decision_for)
    monkeypatch.setattr(decision_endpoint, "_latest", latest)

    asyncio.run(decision_endpoint.decision_today(user_id="u1", day="2026-11-24"))
    state["log"] = {**LOG, "id": "log-2", "recovery_score": 30}
    result = asyncio.run(decision_endpoint.decision_today(user_id="u1", day="2026-11-24"))

    assert calls["n"] == 2
    assert result["score"] == 30


def test_the_cache_is_bounded():
    for i in range(decision_cache.MAX_ENTRIES + 10):
        decision_cache.put(f"u{i}", "2026-11-24", {**LOG, "id": f"log-{i}"}, {"decision": "REST"})
    assert decision_cache.size() <= decision_cache.MAX_ENTRIES
