"""Every decision is stored with the inputs that produced it (plan m5.1.2).

A decision the user saw last Tuesday must still be explainable in September, and
explaining it from today's data would be a fiction. This keeps the inputs beside
the output, capped so a long-lived account cannot grow without bound.
"""

from __future__ import annotations

import re
from datetime import date

_ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

MAX_DAYS_PER_USER = 400


class DecisionLog:
    def __init__(self) -> None:
        self._by_user: dict[str, dict[str, dict]] = {}

    def record(self, user_id: str, day: str, decision: dict, inputs: dict) -> dict:
        if not _ISO_DAY.match(str(day)):
            raise ValueError("day must be an ISO date")
        entry = {"day": day, "decision": decision, "inputs": inputs}
        days = self._by_user.setdefault(user_id, {})
        days[day] = entry
        if len(days) > MAX_DAYS_PER_USER:
            for old in sorted(days)[: len(days) - MAX_DAYS_PER_USER]:
                del days[old]
        return entry

    def get(self, user_id: str, day: str) -> dict | None:
        return (self._by_user.get(user_id) or {}).get(day)

    def recent(self, user_id: str, limit: int = 30) -> list[dict]:
        days = self._by_user.get(user_id) or {}
        return [days[key] for key in sorted(days)[-limit:]]

    def count(self, user_id: str) -> int:
        return len(self._by_user.get(user_id) or {})

    def clear(self, user_id: str) -> None:
        self._by_user.pop(user_id, None)


decision_log = DecisionLog()


def today() -> str:
    return date.today().isoformat()
