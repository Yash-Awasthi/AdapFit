"""Every feature is free today, and the entitlement model says so (plan m4.x)."""

import pytest
from fastapi.testclient import TestClient

from app.core.entitlements import FREE, PLUS, entitlements
from app.main import app

c = TestClient(app)


def test_a_new_account_is_on_free_and_can_use_the_listed_features():
    described = entitlements.describe("ent-new")
    assert described["plan"] == "free"
    for feature in ("today_decision", "safety", "export", "erasure"):
        assert feature in described["features"]


def test_nothing_is_paid_yet():
    assert set() == PLUS
    assert c.get("/api/v1/billing/entitlements?user_id=ent-api").json()["data"]["paid_features_available"] == []


def test_granting_plus_cannot_invent_features():
    with pytest.raises(ValueError):
        entitlements.grant("ent-x", "enterprise", {"everything"}, "test")


def test_a_granted_plan_keeps_the_free_baseline():
    entitlements.grant("ent-plus", "plus", {"future_feature"}, "test")
    described = entitlements.describe("ent-plus")
    assert described["plan"] == "plus"
    assert set(FREE) <= set(described["features"]) and "future_feature" in described["features"]


def test_restore_is_honest_about_having_nothing_to_restore():
    body = c.post("/api/v1/billing/restore?user_id=ent-restore").json()["data"]
    assert body["restored"] is True and "verified server-side" in body["note"]
    assert body["plan"] == "free"
