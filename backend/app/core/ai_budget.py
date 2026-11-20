"""Per-call-site latency budgets for model calls (plan m3.3.3).

A model call that never returns is worse than one that returns nothing: the user
waits, the request holds a worker, and the deterministic answer that already
exists never gets a turn. Each site has a budget and a fallback, and the outcome
is counted so the fallback rate is visible (`adapfit_ai_fallback_total`).

The numbers are the plan's: chat is interactive and gets 2 s; a workout has 4 s
because it is generated away from the screen; a photo analysis gets 8 s.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.core.metrics import metrics

BUDGETS: dict[str, float] = {
    "chat": 2.0,
    "workout": 4.0,
    "photo": 8.0,
}

# What one call at each site may cost, in US cents, at the documented token
# sizes. A reply that exceeds it is not shown: the deterministic answer is.
COST_BUDGET_CENTS: dict[str, float] = {
    "chat": 1.5,
    "workout": 3.0,
    "photo": 6.0,
}

# Input and output prices per 1M tokens (USD) used to estimate a call; the
# provider bill is the truth, this only stops an unbounded prompt shipping.
PRICE_PER_MTOK: dict[str, dict[str, float]] = {
    "chat": {"in": 0.10, "out": 0.40},
    "workout": {"in": 0.10, "out": 0.40},
    "photo": {"in": 0.10, "out": 0.40},
}


def budget(site: str) -> float:
    """Seconds for one call at this site. An unknown site is a bug, not a default."""
    try:
        return BUDGETS[site]
    except KeyError as exc:
        raise KeyError(f"no latency budget for AI call site {site!r}; add one to ai_budget.BUDGETS") from exc


def record(site: str, started: float, outcome: str) -> float:
    """Count the call and its outcome; returns the elapsed seconds."""
    elapsed = max(0.0, time.perf_counter() - started)
    metrics.ai_llm_calls_total.inc(label=site)
    metrics.ai_llm_call_duration.observe(elapsed)
    if outcome != "ok":
        metrics.ai_llm_fallbacks_total.inc(label=f"{site}:{outcome}")
    return elapsed


async def run(site: str, call: Callable[[], Awaitable[Any]]) -> Any | None:
    """Run one model call inside its budget.

    Returns the value, or None after recording why it fell back ("timeout",
    "error" or "empty"). A caller must have a deterministic answer ready; this
    function never raises for a slow or failing provider.
    """
    started = time.perf_counter()
    try:
        async with asyncio.timeout(budget(site)):
            value = await call()
    except TimeoutError:
        record(site, started, "timeout")
        return None
    except Exception:
        record(site, started, "error")
        return None
    record(site, started, "ok" if value else "empty")
    return value


def cost_cents(site: str, input_tokens: int, output_tokens: int) -> float:
    """Estimated cost of one call, in cents, from the documented prices."""
    price = PRICE_PER_MTOK[site]
    dollars = (input_tokens / 1_000_000) * price["in"] + (output_tokens / 1_000_000) * price["out"]
    return round(dollars * 100, 3)


def cost_within_budget(site: str, input_tokens: int, output_tokens: int) -> bool:
    """False when the reply is too expensive to show; the caller falls back."""
    return cost_cents(site, input_tokens, output_tokens) <= COST_BUDGET_CENTS[site]


def fallback_rate(site: str) -> float:
    """Fallback share for a site, 0..1, for the alert rule and the tests."""
    total = metrics.ai_llm_calls_total._labels.get(site, 0.0)
    if total <= 0:
        return 0.0
    fell_back = sum(
        value for label, value in metrics.ai_llm_fallbacks_total._labels.items() if label.startswith(f"{site}:")
    )
    return fell_back / total
