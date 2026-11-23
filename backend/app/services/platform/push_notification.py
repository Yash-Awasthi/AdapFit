"""Firebase Cloud Messaging (HTTP v1) for the three server-side push events.

The credential is a service-account file named by `FIREBASE_SERVICE_ACCOUNT_JSON`;
the JSON itself is never in the repository. Each event has its own durable
preference, checked before the token exchange, so a disabled event costs no HTTP
call at all.
"""

from __future__ import annotations

import base64
import json
import os
import time
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from app.services.platform.notification_scheduler import get_or_create_preferences

TOKEN_URL = "https://oauth2.googleapis.com/token"
FCM_URL = "https://fcm.googleapis.com/v1/projects/{project}/messages:send"
SCOPE = "https://www.googleapis.com/auth/firebase.messaging"


class PushEvent(StrEnum):
    CHECKIN_REMINDER = "checkin_reminder"
    STREAK_AT_RISK = "streak_at_risk"
    PLAN_READY = "plan_ready"


# One durable preference per event. `plan_ready` was added with this mapping so a
# user can keep check-ins and mute plan announcements.
PREFERENCE_FOR: dict[PushEvent, str] = {
    PushEvent.CHECKIN_REMINDER: "recovery_checkins",
    PushEvent.STREAK_AT_RISK: "streak_alerts",
    PushEvent.PLAN_READY: "plan_ready",
}

_token_cache: dict[str, Any] = {"value": "", "expires_at": 0.0}


def service_account() -> dict[str, Any]:
    """Read the service-account JSON from the path in the environment."""
    path = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "")
    if not path:
        msg = "FIREBASE_SERVICE_ACCOUNT_JSON is not set"
        raise RuntimeError(msg)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def event_enabled(user_id: str, event: PushEvent) -> bool:
    prefs = get_or_create_preferences(user_id)
    return bool(getattr(prefs, PREFERENCE_FOR[event], False))


def _minutes(hhmm: str) -> int:
    hour, _, minute = hhmm.partition(":")
    return int(hour) * 60 + int(minute)


def in_quiet_hours(prefs: Any, clock: str) -> bool:
    """True when `clock` (HH:MM, the device's own wall clock) sits inside the window.

    The window may wrap midnight, and an empty window (start equal to end) means
    quiet hours are off rather than all day.
    """
    start = _minutes(prefs.quiet_hours_start)
    end = _minutes(prefs.quiet_hours_end)
    if start == end:
        return False
    now = _minutes(clock)
    if start < end:
        return start <= now < end
    return now >= start or now < end


def suppression(user_id: str, event: PushEvent, clock: str | None = None) -> str | None:
    """The reason not to send, or None. Checked before any HTTP, so it costs nothing."""
    prefs = get_or_create_preferences(user_id)
    if not getattr(prefs, PREFERENCE_FOR[event], False):
        return "opted_out"
    local = clock or datetime.now(UTC).strftime("%H:%M")
    if in_quiet_hours(prefs, local):
        return "quiet_hours"
    return None


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def assertion(account: dict[str, Any], now: float, lifetime: int = 3600) -> str:
    """Signed JWT for the OAuth2 token exchange (RS256, the only alg FCM accepts)."""
    header = _b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = _b64(
        json.dumps(
            {
                "iss": account["client_email"],
                "scope": SCOPE,
                "aud": TOKEN_URL,
                "iat": int(now),
                "exp": int(now) + lifetime,
            }
        ).encode()
    )
    signing_input = f"{header}.{claims}"
    key = serialization.load_pem_private_key(account["private_key"].encode(), password=None)
    signature = key.sign(signing_input.encode("ascii"), padding.PKCS1v15(), hashes.SHA256())
    return f"{signing_input}.{_b64(signature)}"


async def access_token(client: httpx.AsyncClient, account: dict[str, Any], now: float | None = None) -> str:
    """Exchange the signed assertion for a bearer token, cached until a minute before expiry."""
    now = time.time() if now is None else now
    cached = str(_token_cache["value"])
    if cached and float(_token_cache["expires_at"]) > now:
        return cached
    resp = await client.post(
        TOKEN_URL,
        data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion(account, now)},
    )
    resp.raise_for_status()
    body = resp.json()
    _token_cache["value"] = body["access_token"]
    _token_cache["expires_at"] = now + int(body.get("expires_in", 3600)) - 60
    return str(_token_cache["value"])


async def send_event(
    user_id: str,
    event: PushEvent,
    title: str,
    body: str,
    *,
    token: str | None = None,
    topic: str | None = None,
    client: httpx.AsyncClient | None = None,
    now: float | None = None,
    local_clock: str | None = None,
) -> dict[str, Any]:
    """Send one event to a device token or a topic; refuse when muted or inside quiet hours."""
    reason = suppression(user_id, event, local_clock)
    if reason is not None:
        return {"sent": False, "event": str(event), "reason": reason}
    if (token is None) == (topic is None):
        msg = "exactly one of token or topic is required"
        raise ValueError(msg)
    account = service_account()
    owns_client = client is None
    client = client or httpx.AsyncClient(timeout=10.0)
    try:
        bearer = await access_token(client, account, now)
        message: dict[str, Any] = {"notification": {"title": title, "body": body}}
        if token is not None:
            message["token"] = token
        else:
            message["topic"] = topic
        resp = await client.post(
            FCM_URL.format(project=account["project_id"]),
            json={"message": message},
            headers={"Authorization": f"Bearer {bearer}"},
        )
        return {"sent": resp.status_code == 200, "event": str(event), "status": resp.status_code}
    finally:
        if owns_client:
            await client.aclose()
