"""The three push events honour their own server-side preference before any HTTP."""

import asyncio
import json

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.services.platform import push_notification as push
from app.services.platform.notification_scheduler import update_preferences

PROJECT = "adapfit-push"


class FakeResponse:
    def __init__(self, status_code: int, body: dict):
        self.status_code = status_code
        self._body = body
        self.text = json.dumps(body)

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            msg = f"HTTP {self.status_code}"
            raise RuntimeError(msg)


class FakeClient:
    """Records every call: the token exchange and the FCM send both land here."""

    def __init__(self):
        self.calls = []

    async def post(self, url, **kwargs):
        self.calls.append({"url": url, **kwargs})
        if url == push.TOKEN_URL:
            return FakeResponse(200, {"access_token": "ya29.test", "expires_in": 3600})
        return FakeResponse(200, {"name": f"projects/{PROJECT}/messages/1"})

    async def aclose(self):
        pass


@pytest.fixture(scope="session")
def private_key_pem() -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


@pytest.fixture(autouse=True)
def _account(tmp_path, monkeypatch, private_key_pem):
    account = tmp_path / "account.json"
    account.write_text(
        json.dumps(
            {
                "type": "service_account",
                "project_id": PROJECT,
                "client_email": "push@adapfit-push.iam.gserviceaccount.com",
                "private_key": private_key_pem,
            }
        )
    )
    monkeypatch.setenv("FIREBASE_SERVICE_ACCOUNT_JSON", str(account))
    push._token_cache.update({"value": "", "expires_at": 0.0})
    return account


def test_each_event_has_a_distinct_preference():
    assert set(push.PREFERENCE_FOR) == {
        push.PushEvent.CHECKIN_REMINDER,
        push.PushEvent.STREAK_AT_RISK,
        push.PushEvent.PLAN_READY,
    }
    assert len(set(push.PREFERENCE_FOR.values())) == 3


@pytest.mark.parametrize("event", list(push.PushEvent))
def test_an_enabled_event_sends_exactly_one_message(event):
    client = FakeClient()
    result = asyncio.run(
        push.send_event(
            f"push-on-{event}", event, "Title", "Body", topic="user-abc", local_clock="12:00", client=client
        )
    )

    assert result["sent"] is True
    fcm_calls = [c for c in client.calls if c["url"] != push.TOKEN_URL]
    token_calls = [c for c in client.calls if c["url"] == push.TOKEN_URL]
    assert len(token_calls) == 1
    assert len(fcm_calls) == 1
    assert fcm_calls[0]["url"] == f"https://fcm.googleapis.com/v1/projects/{PROJECT}/messages:send"
    assert fcm_calls[0]["json"] == {
        "message": {"notification": {"title": "Title", "body": "Body"}, "topic": "user-abc"}
    }
    assert fcm_calls[0]["headers"]["Authorization"] == "Bearer ya29.test"


def test_a_device_token_is_sent_as_a_token_not_a_topic():
    client = FakeClient()
    asyncio.run(
        push.send_event(
            "push-token-user",
            push.PushEvent.PLAN_READY,
            "Plan",
            "Ready",
            token="device-1",
            local_clock="12:00",
            client=client,
        )
    )
    fcm = [c for c in client.calls if c["url"] != push.TOKEN_URL][0]
    assert fcm["json"]["message"] == {
        "notification": {"title": "Plan", "body": "Ready"},
        "token": "device-1",
    }


def test_an_opted_out_event_makes_no_http_call_at_all():
    user = "push-off-checkin"
    update_preferences(user, recovery_checkins=False)
    client = FakeClient()

    result = asyncio.run(
        push.send_event(
            user,
            push.PushEvent.CHECKIN_REMINDER,
            "Title",
            "Body",
            topic="user-abc",
            local_clock="12:00",
            client=client,
        )
    )

    assert result == {"sent": False, "event": "checkin_reminder", "reason": "opted_out"}
    assert client.calls == []


def test_exactly_one_destination_is_required():
    with pytest.raises(ValueError, match="exactly one of token or topic"):
        asyncio.run(
            push.send_event(
                "push-both", push.PushEvent.STREAK_AT_RISK, "T", "B", topic="a", token="b", local_clock="12:00"
            )
        )
    with pytest.raises(ValueError, match="exactly one of token or topic"):
        asyncio.run(push.send_event("push-none", push.PushEvent.STREAK_AT_RISK, "T", "B", local_clock="12:00"))


def test_the_endpoint_sends_one_message_then_suppresses_after_opt_out(monkeypatch):
    import uuid

    from fastapi.testclient import TestClient

    from app.main import app
    from tests.conftest import register_user

    calls = []

    async def fake_post(_self, url, **kwargs):
        calls.append({"url": url, **kwargs})
        if url == push.TOKEN_URL:
            return FakeResponse(200, {"access_token": "ya29.test", "expires_in": 3600})
        return FakeResponse(200, {"name": f"projects/{PROJECT}/messages/1"})

    monkeypatch.setattr("httpx.AsyncClient.post", fake_post)

    tag = uuid.uuid4().hex[:8]
    reg = register_user(f"push-{tag}@example.com", f"pushuser{tag}")
    uid = reg["user"]["id"]
    headers = {"Authorization": f"Bearer {reg['tokens']['access_token']}"}
    body = {"event": "plan_ready", "title": "Plan", "body": "Ready", "topic": f"user-{uid}", "local_time": "12:00"}

    api = TestClient(app)
    first = api.post(f"/api/v1/notifications/push?user_id={uid}", json=body, headers=headers)
    assert first.status_code == 200, first.text
    assert first.json()["sent"] is True
    assert len([c for c in calls if c["url"] != push.TOKEN_URL]) == 1

    update_preferences(uid, plan_ready=False)
    calls.clear()
    push._token_cache.update({"value": "", "expires_at": 0.0})
    second = api.post(f"/api/v1/notifications/push?user_id={uid}", json=body, headers=headers)
    assert second.status_code == 200, second.text
    assert second.json() == {"sent": False, "event": "plan_ready", "reason": "opted_out"}
    assert calls == []


def test_quiet_hours_suppress_with_no_http_call():
    user = "push-quiet-user"
    client = FakeClient()

    result = asyncio.run(
        push.send_event(
            user, push.PushEvent.STREAK_AT_RISK, "Streak", "At risk", topic="user-q", local_clock="23:30", client=client
        )
    )

    assert result == {"sent": False, "event": "streak_at_risk", "reason": "quiet_hours"}
    assert client.calls == []


@pytest.mark.parametrize(
    ("clock", "sent"),
    [("21:59", True), ("22:00", False), ("06:59", False), ("07:00", True)],
)
def test_the_default_window_wraps_midnight(clock, sent):
    client = FakeClient()
    result = asyncio.run(
        push.send_event(
            f"push-edge-{clock}",
            push.PushEvent.PLAN_READY,
            "Plan",
            "Ready",
            topic="user-e",
            local_clock=clock,
            client=client,
        )
    )
    assert result["sent"] is sent
    assert len([c for c in client.calls if c["url"] != push.TOKEN_URL]) == (1 if sent else 0)


def test_an_empty_window_turns_quiet_hours_off():
    user = "push-empty-window"
    update_preferences(user, quiet_hours_start="00:00", quiet_hours_end="00:00")
    client = FakeClient()

    result = asyncio.run(
        push.send_event(
            user, push.PushEvent.PLAN_READY, "Plan", "Ready", topic="user-w", local_clock="03:00", client=client
        )
    )

    assert result["sent"] is True


def test_the_endpoint_honours_the_local_time_it_is_given(monkeypatch):
    import uuid

    from fastapi.testclient import TestClient

    from app.main import app
    from tests.conftest import register_user

    calls = []

    async def fake_post(_self, url, **kwargs):
        calls.append({"url": url, **kwargs})
        if url == push.TOKEN_URL:
            return FakeResponse(200, {"access_token": "ya29.test", "expires_in": 3600})
        return FakeResponse(200, {"name": f"projects/{PROJECT}/messages/1"})

    monkeypatch.setattr("httpx.AsyncClient.post", fake_post)

    tag = uuid.uuid4().hex[:8]
    reg = register_user(f"pushqu-{tag}@example.com", f"pushqu{tag}")
    uid = reg["user"]["id"]
    headers = {"Authorization": f"Bearer {reg['tokens']['access_token']}"}
    body = {
        "event": "checkin_reminder",
        "title": "Check in",
        "body": "Morning",
        "topic": f"user-{uid}",
        "local_time": "23:15",
    }

    api = TestClient(app)
    resp = api.post(f"/api/v1/notifications/push?user_id={uid}", json=body, headers=headers)

    assert resp.status_code == 200, resp.text
    assert resp.json() == {"sent": False, "event": "checkin_reminder", "reason": "quiet_hours"}
    assert calls == []
