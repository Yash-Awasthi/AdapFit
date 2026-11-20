"""Ninety seeded days through the decision rules (plan m5.1.2).

The point is not the exact percentages: it is that a rule change which makes the
coach tell everybody to rest is visible before it ships. The seed is fixed, so a
number that moves is a rule that moved.
"""

from __future__ import annotations

import random
from collections import Counter

from app.services.daily_decision import DecisionSignals, decide

DAYS = 90
SEED = 7

# Roughly what a moderately consistent user looks like: mostly decent sleep and
# freshness, a spike week, and an occasional rough day.
PROFILES = (
    ("steady", 0.62, dict(recovery=(70, 95), sleep=(7.0, 9.0), soreness=(7, 9), fatigue=(7, 9), acwr=(0.8, 1.2))),
    ("tired", 0.24, dict(recovery=(45, 66), sleep=(5.5, 7.0), soreness=(4, 7), fatigue=(4, 7), acwr=(1.1, 1.45))),
    ("rough", 0.10, dict(recovery=(22, 40), sleep=(3.5, 5.5), soreness=(1, 4), fatigue=(1, 4), acwr=(1.4, 1.7))),
    ("spike", 0.04, dict(recovery=(55, 75), sleep=(6.0, 8.0), soreness=(5, 8), fatigue=(5, 8), acwr=(1.6, 2.1))),
)


def _sample(rng: random.Random, ranges: dict[str, tuple[float, float]]) -> DecisionSignals:
    return DecisionSignals(
        recovery_score=round(rng.uniform(*ranges["recovery"]), 1),
        sleep_hours=round(rng.uniform(*ranges["sleep"]), 1),
        soreness=round(rng.uniform(*ranges["soreness"]), 1),
        fatigue=round(rng.uniform(*ranges["fatigue"]), 1),
        acwr=round(rng.uniform(*ranges["acwr"]), 2),
        data_completeness=0.8,
    )


def simulate(days: int = DAYS, seed: int = SEED) -> dict[str, int]:
    rng = random.Random(seed)
    counts: Counter[str] = Counter()
    names = [name for name, _, _ in PROFILES]
    weights = [weight for _, weight, _ in PROFILES]
    for _ in range(days):
        name = rng.choices(names, weights=weights, k=1)[0]
        ranges = next(r for n, _, r in PROFILES if n == name)
        counts[decide(_sample(rng, ranges)).decision.value] += 1
    return dict(counts)
