"""What an account is entitled to, before anything is sold (plan m4.x).

Every feature is free today, per PRODUCT_SCOPE.md. The model exists now so that
gating decisions are made in one place when PRICING.md is signed off, and so a
future paywall cannot be added by scattering `if paid:` through endpoints.
Free features are listed explicitly: a feature that is missing from both sets is
a bug, not a quiet upsell.
"""

from __future__ import annotations

from dataclasses import dataclass, field

FREE = {
    "today_decision",
    "workouts",
    "checkin",
    "trends",
    "community",
    "peer_support",
    "safety",
    "export",
    "erasure",
}
PLUS = set()  # nothing is paid yet; PRICING.md must record the decision before this changes


@dataclass
class Entitlement:
    account_id: str
    plan: str = "free"
    features: set[str] = field(default_factory=lambda: set(FREE))
    source: str = "default"


class Entitlements:
    def __init__(self) -> None:
        self._accounts: dict[str, Entitlement] = {}

    def for_account(self, account_id: str) -> Entitlement:
        return self._accounts.get(account_id) or Entitlement(account_id=account_id)

    def has(self, account_id: str, feature: str) -> bool:
        entitlement = self.for_account(account_id)
        return feature in entitlement.features or feature in FREE

    def grant(self, account_id: str, plan: str, features: set[str], source: str) -> Entitlement:
        if plan not in {"free", "plus"}:
            raise ValueError(f"unknown plan {plan!r}")
        entitlement = Entitlement(account_id=account_id, plan=plan, features=set(features), source=source)
        self._accounts[account_id] = entitlement
        return entitlement

    def restore(self, account_id: str) -> Entitlement:
        """A receipt has to be verified server-side before this grants anything; the stub is honest about that."""
        return self.for_account(account_id)

    def describe(self, account_id: str) -> dict:
        entitlement = self.for_account(account_id)
        return {
            "plan": entitlement.plan,
            "features": sorted(entitlement.features | FREE),
            "paid_features_available": sorted(PLUS),
            "source": entitlement.source,
        }


entitlements = Entitlements()
