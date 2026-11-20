"""Data-quality counters for values a user is about to see (plan m6.7.4).

A wrong number is worse than a missing one: a heart rate of 900 bpm rendered on a
trend line is a bug a user cannot tell from a real reading. Every reading that
reaches a screen passes through `observe_readings`, which counts the two cases
that make a number untrustworthy — absent and outside the plausible range — per
field, so an alert can fire before the screen does.
"""

from __future__ import annotations

import logging
from typing import Any

from app.core.health_validation import PHYSIOLOGICAL_RANGES, validate
from app.core.metrics import metrics

logger = logging.getLogger("adapfit.data_quality")


def observe_readings(measurement_type: str, values: dict[str, Any]) -> list[str]:
    """Count null and implausible readings; return one issue string per bad field.

    `values` maps a field name to its value. A field is checked against
    `measurement_type`'s range; pass the reading's own type when the payload
    carries fields of different kinds (the caller then calls this once per type).
    """
    issues: list[str] = []
    for field, value in values.items():
        if value is None:
            metrics.health_values_null_total.inc(label=field)
            issues.append(f"{field}:null")
            continue
        ok, _normalized, reason = validate(measurement_type, value)
        if not ok:
            metrics.health_values_out_of_range_total.inc(label=field)
            issues.append(f"{field}:out_of_range")
            issues.append(reason)
    return issues


def report(measurement_type: str, values: dict[str, Any], where: str = "") -> list[str]:
    """`observe_readings` plus a log line, for the request path.

    Logs the field names and the reason, never the value: a health number must not
    end up in a log aggregator just because it looked implausible.
    """
    issues = observe_readings(measurement_type, values)
    if issues:
        logger.warning("data quality issues%s: %s", f" in {where}" if where else "", "; ".join(issues))
    return issues


def known_measurements() -> list[str]:
    """The types the monitor can judge; anything else is a reporting bug."""
    return sorted(PHYSIOLOGICAL_RANGES)
