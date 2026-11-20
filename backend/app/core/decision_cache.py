"""Per-day cache for the training decision (plan m3.3.1).

The decision costs three storage reads (workload history, workout logs, the latest
check-in) and is asked for by Today, Train and the workout generator on the same
screen pass. The inputs only change when a new check-in lands, so the cached value
is keyed by the check-in's fingerprint: a new log produces a different key and the
next request recomputes. No timer, no explicit invalidation call to forget.

Bounded: at most one entry per (user, day), and finished days are dropped when the
map grows past `MAX_ENTRIES`.
"""

from __future__ import annotations

from typing import Any

MAX_ENTRIES = 512

_CACHE: dict[tuple[str, str], tuple[tuple[Any, ...], dict[str, Any]]] = {}


def fingerprint(recovery_log: dict[str, Any]) -> tuple[Any, ...]:
    """Everything in the check-in that can change the decision."""
    return (
        recovery_log.get("id"),
        str(recovery_log.get("log_date", ""))[:10],
        recovery_log.get("recovery_score"),
        recovery_log.get("hrv_rmssd"),
        recovery_log.get("resting_hr_delta"),
        recovery_log.get("soreness_score"),
        recovery_log.get("fatigue_score"),
        recovery_log.get("stress_score"),
        tuple(sorted(recovery_log.get("sore_muscle_groups") or [])),
        bool(recovery_log.get("pain_flagged")),
        bool(recovery_log.get("illness_flagged")),
    )


def get(user_id: str, day: str, recovery_log: dict[str, Any]) -> dict[str, Any] | None:
    entry = _CACHE.get((user_id, day))
    if entry is None:
        return None
    cached_fingerprint, payload = entry
    return payload if cached_fingerprint == fingerprint(recovery_log) else None


def put(user_id: str, day: str, recovery_log: dict[str, Any], payload: dict[str, Any]) -> None:
    if len(_CACHE) >= MAX_ENTRIES:
        _CACHE.clear()
    _CACHE[(user_id, day)] = (fingerprint(recovery_log), payload)


def clear() -> None:
    """Tests and the /seed-demo path, which rewrites history in one burst."""
    _CACHE.clear()


def size() -> int:
    return len(_CACHE)
