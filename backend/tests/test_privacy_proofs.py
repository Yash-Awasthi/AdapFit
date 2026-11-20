"""The consent gates and the sharing gate, proved on real routes (plan m2.6.2).

The three refusal reasons exist in `privacy.blocked()`, but a reason only matters
if the middleware actually stops a request with it. Each one is driven here
through a different endpoint, so a gate that stops working fails a test rather
than returning data.
"""

import time
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core import privacy
from app.core.config import settings
from app.main import app
from tests.conftest import register_user

c = TestClient(app)
PASSWORD = "Str0ngPassw0rd!"


@pytest.fixture(autouse=True)
def _auth(monkeypatch):
    monkeypatch.setattr(settings, "AUTH_DISABLED", False)


def _new_user(prefix: str = "proof"):
    tag = uuid.uuid4().hex[:8]
    reg = register_user(f"{prefix}-{tag}@example.com", f"{prefix}{tag}")
    return reg["user"]["id"], {"Authorization": f"Bearer {reg['tokens']['access_token']}"}


def _assert_refused(response, reason: str):
    assert response.status_code == 403, response.text
    assert response.json()["detail"] == reason


def test_consent_required_stops_a_read():
    uid, headers = _new_user("consent")
    dict.pop(privacy._records, uid)  # an account from before consent existed
    _assert_refused(c.get("/api/v1/goals", headers=headers), "consent_required")


def test_guardian_pending_stops_a_workout_write(monkeypatch):
    async def fake_send(_to, _subject, _body):
        return True

    monkeypatch.setattr("app.core.mailer.send_mail", fake_send)
    tag = uuid.uuid4().hex[:8]
    child_dob = f"{time.gmtime().tm_year - 14}-01-01"
    signup = c.post(
        "/api/v1/auth/register",
        json={
            "email": f"child-{tag}@example.com",
            "username": f"child{tag}",
            "password": PASSWORD,
            "birth_date": child_dob,
            "guardian_email": f"parent-{tag}@example.com",
            "consent": {"health_data": True},
        },
    )
    assert signup.status_code == 200, signup.text
    headers = {"Authorization": f"Bearer {signup.json()['tokens']['access_token']}"}
    _assert_refused(c.post("/api/v1/workouts", headers=headers, json={"target_date": "2026-01-15"}), "guardian_pending")


def test_deletion_pending_stops_a_checkin():
    _uid, headers = _new_user("deleting")
    assert c.post("/api/v1/auth/delete-account", headers=headers, json={"password": PASSWORD}).status_code == 200
    _assert_refused(c.post("/api/v1/recovery", headers=headers, json={"user_id": "ignored"}), "deletion_pending")


def test_sharing_is_required_for_writes_and_not_for_reads():
    _uid, headers = _new_user("sharing")
    assert c.put("/api/v1/privacy/consent", headers=headers, json={"choices": {"sharing": False}}).status_code == 200

    # Reads keep working: withdrawing sharing must not hide the user's own feed.
    for path in ("/api/v1/community/feed", "/api/v1/challenges", "/api/v1/peer-support/messages/me"):
        response = c.get(path, headers=headers)
        assert response.status_code != 403, f"GET {path} was refused: {response.text}"

    writes = [
        ("/api/v1/community/share", {"title": "Hello"}),
        ("/api/v1/challenges", {"title": "A challenge", "challenge_type": "steps", "target": 10}),
        ("/api/v1/peer-support/check-in", {"mood": 3}),
        ("/api/v1/family-network/invite", {"email": "someone@example.com"}),
    ]
    for path, body in writes:
        _assert_refused(c.post(path, headers=headers, json=body), "sharing_consent_required")


def test_a_policy_version_bump_invalidates_every_grant(monkeypatch):
    uid, headers = _new_user("policy")
    assert privacy.allowed("ai", uid) and privacy.allowed("sharing", uid)

    monkeypatch.setattr(privacy, "POLICY_VERSION", "2099-01-01")
    state = privacy.state(uid)
    assert state["needs_consent"]
    assert state["policy_version"] == "2099-01-01"
    for purpose, record in state["purposes"].items():
        assert record["granted"] is False, f"{purpose} kept its grant across a policy bump"
    assert privacy.blocked(uid) == "consent_required"
    _assert_refused(c.get("/api/v1/goals", headers=headers), "consent_required")

    # Accepting the new version restores access.
    monkeypatch.undo()
    assert (
        c.put(
            "/api/v1/privacy/consent",
            headers=headers,
            json={"choices": {"health_data": True, "ai": True, "sharing": True}},
        ).status_code
        == 200
    )
    assert c.get("/api/v1/goals", headers=headers).status_code == 200
