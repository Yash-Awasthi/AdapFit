"""Feature flags with an audit trail and a rule for removing them (plan m6.5).

A flag is a promise to delete code. The registry therefore stores the release a
flag was added in and derives the release it must be gone by, and `expired()`
fails CI once that release ships. Flags default to off so a half-built path
cannot be reached by forgetting to set an environment variable.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

MAX_RELEASES = 2


def _release_value(release: str) -> int:
    major, minor = (int(part) for part in release.split(".")[:2])
    return major * 1000 + minor


@dataclass
class Flag:
    name: str
    description: str
    owner: str
    added_release: str
    enabled: bool = False
    changes: list[dict] = field(default_factory=list)

    @property
    def due_release(self) -> str:
        major, minor = (int(part) for part in self.added_release.split(".")[:2])
        return f"{major}.{minor + MAX_RELEASES}"

    @property
    def due_release_value(self) -> int:
        return _release_value(self.due_release)


class FeatureFlags:
    def __init__(self) -> None:
        self._flags: dict[str, Flag] = {}

    def register(self, name: str, description: str, owner: str, added_release: str) -> Flag:
        if name in self._flags:
            raise ValueError(f"flag {name!r} is already registered")
        if not owner or not description:
            raise ValueError("a flag needs an owner and a description, or nobody removes it")
        flag = Flag(name=name, description=description, owner=owner, added_release=added_release)
        self._flags[name] = flag
        return flag

    def names(self) -> list[str]:
        return sorted(self._flags)

    def get(self, name: str) -> Flag:
        if name not in self._flags:
            raise KeyError(name)
        return self._flags[name]

    def is_enabled(self, name: str) -> bool:
        return self.get(name).enabled

    def set(self, name: str, enabled: bool, actor: str, reason: str = "") -> Flag:
        flag = self.get(name)
        if flag.enabled != enabled:
            flag.changes.append({"at": time.time(), "actor": actor, "enabled": enabled, "reason": reason})
            flag.enabled = enabled
        return flag

    def expired(self, current_release: str) -> list[str]:
        """Flags that must be deleted in or before this release."""
        current = _release_value(current_release)
        return [name for name in self.names() if self.get(name).due_release_value <= current]

    def audit(self) -> list[dict]:
        return [
            {"name": flag.name, "owner": flag.owner, **change}
            for flag in self._flags.values()
            for change in flag.changes
        ]


feature_flags = FeatureFlags()
