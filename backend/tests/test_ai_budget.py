"""AI call-site budgets: a slow provider becomes a fallback, not a hung request (plan m3.3.3)."""

from __future__ import annotations

import asyncio

import pytest

from app.core import ai_budget
from app.core.metrics import metrics


def _labels(counter) -> dict[str, float]:
    return dict(counter._labels)


def test_each_site_has_the_budget_the_plan_promises():
    assert ai_budget.budget("chat") == 2.0
    assert ai_budget.budget("workout") == 4.0
    assert ai_budget.budget("photo") == 8.0


def test_an_unknown_site_is_refused_rather_than_given_a_default():
    with pytest.raises(KeyError):
        ai_budget.budget("teleport")


def test_a_slow_call_times_out_and_is_counted_as_a_fallback():
    before = _labels(metrics.ai_llm_fallbacks_total)

    async def slow():
        await asyncio.sleep(5)
        return "too late"

    async def go():
        return await ai_budget.run("chat", slow)

    # The real budget is 2 s; a test that actually waits that long is a bad test,
    # so the budget for this site is lowered for the duration.
    ai_budget.BUDGETS["chat"] = 0.05
    try:
        assert asyncio.run(go()) is None
    finally:
        ai_budget.BUDGETS["chat"] = 2.0

    after = _labels(metrics.ai_llm_fallbacks_total)
    assert after.get("chat:timeout", 0) > before.get("chat:timeout", 0)


def test_an_empty_answer_counts_as_a_fallback_and_a_real_one_does_not():
    async def empty():
        return None

    async def good():
        return "Here is your answer"

    assert asyncio.run(ai_budget.run("workout", empty)) is None
    assert asyncio.run(ai_budget.run("workout", good)) == "Here is your answer"
    assert _labels(metrics.ai_llm_fallbacks_total).get("workout:empty", 0) >= 1


def test_a_raising_provider_is_counted_and_swallowed():
    async def boom():
        raise RuntimeError("provider exploded")

    assert asyncio.run(ai_budget.run("photo", boom)) is None
    assert _labels(metrics.ai_llm_fallbacks_total).get("photo:error", 0) >= 1


def test_fallback_rate_is_the_share_of_calls_that_fell_back():
    metrics.ai_llm_calls_total.inc(label="test-site")
    metrics.ai_llm_calls_total.inc(label="test-site")
    metrics.ai_llm_fallbacks_total.inc(label="test-site:timeout")
    assert ai_budget.fallback_rate("test-site") == 0.5
    assert ai_budget.fallback_rate("never-called") == 0.0
