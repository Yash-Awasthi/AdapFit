"""Retention: every user-content table has an age, and the job deletes past it (plan m6.7.2).

A record with no usable timestamp is kept, on purpose: deleting what cannot be
dated is how a bug becomes data loss.
"""

from __future__ import annotations

import time

import pytest

from app.core.retention import POLICY, Retention, enforce, expired_ids

NOW = 1_800_000_000.0


def _row(record_id: str, age_days: float) -> dict:
    return {"id": record_id, "created_at": NOW - age_days * 86_400}


def test_every_policy_entry_has_a_positive_age():
    assert POLICY, "an empty policy would let every store grow forever"
    for table, spec in POLICY.items():
        assert isinstance(spec, Retention)
        assert spec.days > 0, table
        assert 30 <= spec.days <= 3650, f"{table} has an implausible retention age"


def test_records_past_the_age_are_selected_and_fresh_ones_are_not():
    table = "peer_support.messages"
    days = POLICY[table].days
    rows = [_row("old", days + 1), _row("new", days - 1)]
    assert expired_ids(rows, table, NOW) == ["old"]


def test_a_record_without_a_timestamp_is_kept():
    assert expired_ids([{"id": "x"}], "peer_support.messages", NOW) == []
    assert expired_ids([{"id": "x", "created_at": "not a date"}], "peer_support.messages", NOW) == []


def test_enforce_deletes_only_expired_rows():
    table = "peer_support.reports"
    days = POLICY[table].days
    store = {"a": _row("a", days + 10), "b": _row("b", 1)}
    assert enforce(store, table, NOW) == 1
    assert list(store) == ["b"]


def test_an_unknown_table_is_refused_rather_than_silently_ignored():
    with pytest.raises(KeyError):
        expired_ids([{"id": "x", "created_at": time.time()}], "not_a_table")


def test_iso_timestamps_are_understood():
    from datetime import UTC, datetime

    spec = Retention(days=30, clock="iso")
    old = datetime.fromtimestamp(NOW - 31 * 86_400, UTC).isoformat()
    fresh = datetime.fromtimestamp(NOW - 1 * 86_400, UTC).isoformat()
    POLICY["test.iso"] = spec
    try:
        assert expired_ids([{"id": "old", "created_at": old}, {"id": "new", "created_at": fresh}], "test.iso", NOW) == [
            "old"
        ]
    finally:
        del POLICY["test.iso"]
