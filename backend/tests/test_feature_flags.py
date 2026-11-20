"""A flag needs an owner, an audit trail, and a release by which it is gone (plan m6.5)."""

import pytest

from app.core.feature_flags import MAX_RELEASES, FeatureFlags, feature_flags


def test_flags_default_to_off():
    flags = FeatureFlags()
    flags.register("new_meal_planner", "Meal planner v2", "nutrition", "2.3.0")
    assert flags.is_enabled("new_meal_planner") is False


def test_a_flag_without_an_owner_is_refused():
    flags = FeatureFlags()
    with pytest.raises(ValueError):
        flags.register("orphan", "nobody owns this", "", "2.3.0")
    with pytest.raises(ValueError):
        flags.register("mystery", "", "team", "2.3.0")


def test_two_flags_cannot_share_a_name():
    flags = FeatureFlags()
    flags.register("dup", "first", "team", "2.3.0")
    with pytest.raises(ValueError):
        flags.register("dup", "second", "team", "2.3.0")


def test_changes_are_recorded_and_idempotent():
    flags = FeatureFlags()
    flags.register("audit_me", "testing the trail", "platform", "2.3.0")
    flags.set("audit_me", True, actor="yash", reason="rollout")
    flags.set("audit_me", True, actor="yash", reason="repeat")
    trail = flags.audit()
    assert len(trail) == 1
    assert trail[0]["actor"] == "yash" and trail[0]["enabled"] is True


def test_a_flag_expires_two_releases_after_it_was_added():
    flags = FeatureFlags()
    flags.register("short_lived", "should be deleted", "fitness", "2.3.0")
    assert flags.expired("2.4.9") == []
    assert flags.expired("2.5.0") == ["short_lived"]
    assert MAX_RELEASES == 2


def test_the_shipped_registry_is_empty_or_honest():
    """No flag may be older than two releases; adding one here means scheduling its removal."""
    assert feature_flags.expired("2.2.0") == []
