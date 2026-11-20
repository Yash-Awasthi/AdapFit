"""An SOS alert belongs to the user, not to the worker that created it.

`WEB_CONCURRENCY=2` means an activate and its confirm can land on different
processes. Each alert must also be closable: an abandoned alert may never answer
"SOS already active" to a user who needs help now, and every transition must
leave one audit entry.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.core import audit
from app.core.config import settings
from app.main import app
from tests.conftest import register_user

c = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_sos_state():
    """Each test starts with no live alert, contact or history, for every user this process holds."""
    from app.services.emergency_sos import emergency_sos_service

    for instance in list(emergency_sos_service._instances.values()):
        instance._active_alerts.clear()
        instance._alert_history.clear()
        instance._contacts.clear()
        instance._medical_info.clear()
    yield


def _activate(client: TestClient, headers: dict | None = None) -> dict:
    body = client.post(
        "/api/v1/emergency/activate", json={"latitude": 12.97, "longitude": 77.59}, headers=headers
    ).json()
    assert body.get("activated") is True, body
    return body


def _contact(client: TestClient, headers: dict | None = None) -> None:
    response = client.post(
        "/api/v1/emergency/contact",
        json={"name": "Asha", "phone": "+919876543210", "relationship": "sister", "is_primary": True},
        headers=headers,
    )
    assert response.status_code in (200, 201), response.text


def _audit_events(user_id: str) -> list[str]:
    import asyncio

    return [entry["event"] for entry in asyncio.run(audit.entries(user_id, limit=50))]


def test_an_alert_activated_in_one_worker_is_confirmed_in_another(other_worker):
    # Worker A registers the contact and activates; this process confirms it.
    results = other_worker(
        [
            (
                "POST",
                "/api/v1/emergency/contact",
                {"name": "Asha", "phone": "+919876543210", "relationship": "sister", "is_primary": True},
            ),
            ("POST", "/api/v1/emergency/activate", {"latitude": 12.97, "longitude": 77.59}),
        ]
    )
    assert results[0][0] in (200, 201)
    assert results[1][1].get("activated") is True, results[1][1]
    alert_id = results[1][1]["alert_id"]

    confirmed = c.post(f"/api/v1/emergency/confirm/{alert_id}").json()
    assert confirmed.get("confirmed") is True, confirmed
    assert "sos_confirmed" in _audit_events(settings.DEV_USER_ID)

    # One row for this user in the durable store: the alert lives once, not per worker.
    from app.core import durable

    namespace = "emergency_sos.emergency_sos_service"
    rows = durable._store().fetch_namespace_sync(namespace)
    holders = [
        key
        for key, payload, _seq in rows
        if alert_id in json.dumps(durable._decode(durable._open(namespace, key, payload)), default=str)
    ]
    assert len(holders) == 1, f"the alert lives in {len(holders)} rows: {holders}"


def test_a_second_activation_is_refused_with_the_live_alert_id():
    first = _activate(c)
    again = c.post("/api/v1/emergency/activate", json={}).json()
    assert again.get("error") == "SOS already active"
    assert again["alert_id"] == first["alert_id"]
    assert c.post(f"/api/v1/emergency/cancel/{first['alert_id']}").json().get("cancelled") is True


def test_a_stale_alert_is_expired_instead_of_blocking_a_new_one(monkeypatch):
    from app.services.emergency_sos import EmergencySOSService

    first = _activate(c)

    # As if nobody had confirmed or cancelled it for longer than the window.
    monkeypatch.setattr(EmergencySOSService, "STALE_UNCONFIRMED_SECONDS", 0)
    again = _activate(c)

    assert again["alert_id"] != first["alert_id"]
    assert again["expired_previous_alert"]["alert_id"] == first["alert_id"]
    history = c.get("/api/v1/emergency/history").json()["history"]
    assert any(row["id"] == first["alert_id"] and row["status"] == "expired" for row in history)


def test_each_contacts_notification_outcome_is_recorded():
    _contact(c)
    activated = _activate(c)
    assert activated["contact_outcomes"] == [
        {"name": "Asha", "phone": "+919876543210", "status": "no_channel", "detail": "no SMS provider configured"}
    ]


def test_two_users_alerting_at_once_keep_their_own_alerts():
    first = register_user("sos-a@example.com", "sos-user-a")
    second = register_user("sos-b@example.com", "sos-user-b")
    ha = {"Authorization": f"Bearer {first['tokens']['access_token']}"}
    hb = {"Authorization": f"Bearer {second['tokens']['access_token']}"}

    alert_a = _activate(c, ha)
    alert_b = _activate(c, hb)
    assert alert_a["alert_id"] != alert_b["alert_id"]

    # B confirms only its own alert; A's stays open and A can still confirm it.
    assert c.post(f"/api/v1/emergency/confirm/{alert_a['alert_id']}", headers=hb).json().get("error")
    assert c.post(f"/api/v1/emergency/confirm/{alert_b['alert_id']}", headers=hb).json().get("confirmed") is True
    assert c.post(f"/api/v1/emergency/confirm/{alert_a['alert_id']}", headers=ha).json().get("confirmed") is True
