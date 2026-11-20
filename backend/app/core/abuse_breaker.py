"""A circuit breaker for abuse, separate from the route-class buckets (plan m6.5).

Rate limiters cap how often one route is called. This caps how much bad behaviour
one account can produce: repeated content removals, confirmed reports and blocks
accumulate, and past the threshold the account loses write access for a while
without its ordinary reads being affected. A global breaker protects the service
when many accounts misbehave at once.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

ACCOUNT_LIMIT = 5  # signals within the window before writes stop
ACCOUNT_WINDOW_SECONDS = 3600
ACCOUNT_COOLDOWN_SECONDS = 900
GLOBAL_LIMIT = 200
GLOBAL_WINDOW_SECONDS = 300


@dataclass
class _Account:
    signals: list[float] = field(default_factory=list)
    tripped_until: float = 0.0


class AbuseBreaker:
    def __init__(self, clock=time.time) -> None:
        self._clock = clock
        self._accounts: dict[str, _Account] = {}
        self._global: list[float] = []

    def record(self, user_id: str, kind: str = "report") -> bool:
        """Record one abuse signal. True when this record trips the account."""
        now = self._clock()
        account = self._accounts.setdefault(user_id, _Account())
        account.signals = [t for t in account.signals if now - t < ACCOUNT_WINDOW_SECONDS] + [now]
        self._global = [t for t in self._global if now - t < GLOBAL_WINDOW_SECONDS] + [now]
        if len(account.signals) >= ACCOUNT_LIMIT:
            account.tripped_until = now + ACCOUNT_COOLDOWN_SECONDS
            return True
        return False

    def blocks_writes(self, user_id: str) -> bool:
        account = self._accounts.get(user_id)
        return bool(account and account.tripped_until > self._clock())

    def global_tripped(self) -> bool:
        now = self._clock()
        return len([t for t in self._global if now - t < GLOBAL_WINDOW_SECONDS]) >= GLOBAL_LIMIT

    def reset(self, user_id: str) -> None:
        self._accounts.pop(user_id, None)

    def state(self, user_id: str) -> dict:
        account = self._accounts.get(user_id)
        now = self._clock()
        return {
            "signals": len([t for t in (account.signals if account else []) if now - t < ACCOUNT_WINDOW_SECONDS]),
            "blocked": self.blocks_writes(user_id),
            "retry_after_seconds": max(0, int((account.tripped_until if account else 0) - now)),
            "global_tripped": self.global_tripped(),
        }


abuse_breaker = AbuseBreaker()
