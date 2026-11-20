"""Demo accounts are data, not users (plan m2.6/4.x).

Seeded accounts make screenshots and reviews possible; they must never be counted
as product usage, or every dashboard reports growth that is a script.
"""

from __future__ import annotations

_demo: set[str] = set()
PREFIX = "demo-"


def mark(user_id: str) -> None:
    _demo.add(user_id)


def is_demo(user_id: str | None) -> bool:
    return bool(user_id) and (user_id in _demo or str(user_id).startswith(PREFIX))


def all_demo() -> list[str]:
    return sorted(_demo)


def clear() -> None:
    _demo.clear()
