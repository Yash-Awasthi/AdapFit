"""A reply may cite only what the user actually recorded (plan m5.4).

"The app says my sleep was bad" is a claim; "your sleep was 5 h 40 m on 2 of the
last 3 nights" is checkable. This builds the second kind from the context the
chat handler already assembled, and says nothing when a field is absent rather
than inventing a plausible number.
"""

from __future__ import annotations

from typing import Any


def _hours(value: Any) -> str | None:
    try:
        total = float(value)
    except TypeError, ValueError:
        return None
    hours, minutes = divmod(round(total * 60), 60)
    return f"{int(hours)} h {int(minutes):02d} m"


def evidence(context: dict[str, Any], when: str = "your latest check-in") -> list[str]:
    """Facts the reply is allowed to lean on, in the user's own units."""
    facts: list[str] = []
    sleep = _hours(context.get("sleep_hours"))
    if sleep:
        facts.append(f"your sleep was {sleep} ({when})")
    if context.get("hrv_rmssd") is not None:
        facts.append(f"your HRV was {context['hrv_rmssd']} ms ({when})")
    if context.get("recovery_score") is not None:
        facts.append(f"your recovery score was {context['recovery_score']}/100 ({when})")
    if context.get("acwr") is not None:
        facts.append(f"your training-load ratio was {context['acwr']} (7-day against 28-day load)")
    sessions = context.get("session_count")
    if sessions:
        facts.append(f"you logged {sessions} session{'s' if sessions != 1 else ''} in the last 7 days")
    rpe = context.get("avg_rpe")
    if rpe is not None:
        facts.append(f"your average session RPE was {rpe}/10 over those sessions")
    return facts


def with_citation(reply: str, context: dict[str, Any], when: str = "your latest check-in") -> str:
    """Append the facts a reply used. No facts, no line: silence beats a guess."""
    facts = evidence(context, when)
    if not facts:
        return reply
    return f"{reply}\n\nBased on: " + "; ".join(facts[:4]) + "."
