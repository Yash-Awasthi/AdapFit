"""Per-table retention, enforced by one job (plan m6.7.2).

Every record type gets an explicit age. The policy is a table, not a comment: a
new durable store is added here with a decision, and `expired_ids` refuses a
table it does not know, so "we will decide later" cannot ship silently.

The audit trail keeps its own (longer) window in `app.core.audit`; this module
covers the service stores that hold user content.
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Retention:
    days: int
    timestamp: str = "created_at"
    clock: str = "unix"  # "unix" or "iso"

    def cutoff(self, now: float) -> float:
        return now - self.days * 86_400


POLICY: dict[str, Retention] = {
    # A support circle's posts are the most personal thing in the app; a year of
    # history is not needed to keep the feature useful.
    "peer_support.messages": Retention(days=180),
    # Reports are moderation evidence, so they outlive the posts they are about.
    "peer_support.reports": Retention(days=365),
}


def _created_at(record: dict, spec: Retention) -> float | None:
    raw = record.get(spec.timestamp)
    if raw is None:
        return None
    if spec.clock == "iso":
        from datetime import datetime

        try:
            return datetime.fromisoformat(str(raw)).timestamp()
        except ValueError:
            return None
    try:
        return float(raw)
    except TypeError, ValueError:
        return None


def expired_ids(records: Iterable[dict], table: str, now: float | None = None) -> list[str]:
    """Ids of records past the table's age. A record with no usable timestamp is kept."""
    if table not in POLICY:
        raise KeyError(f"no retention policy for {table!r}; add one before storing this table")
    spec = POLICY[table]
    cutoff = spec.cutoff(now or time.time())
    expired = []
    for record in records:
        created = _created_at(record, spec)
        if created is not None and created < cutoff:
            record_id = record.get("id")
            if record_id is not None:
                expired.append(str(record_id))
    return expired


def enforce(store: dict, table: str, now: float | None = None) -> int:
    """Delete expired rows from a store keyed by record id. Returns how many went."""
    doomed = expired_ids(list(store.values()), table, now)
    for record_id in doomed:
        store.pop(record_id, None)
    return len(doomed)


def enforce_all(now: float | None = None) -> dict[str, int]:
    """Run every policy entry. A store that is not loaded yet is skipped, not created."""
    from app.services.peer_support import peer_support_service

    counts = {
        "peer_support.messages": sum(
            enforce(messages, "peer_support.messages", now) for messages in peer_support_service.messages.values()
        ),
        "peer_support.reports": enforce(peer_support_service.reports, "peer_support.reports", now),
    }
    return counts
