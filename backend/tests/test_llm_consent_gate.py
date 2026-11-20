"""With AI consent off, no call site reaches a model (plan m2.6.3).

The quota and the consent check are one function (`ai_call_allowed`). The risk is
a call site that forgets it, so this test patches the only two ways a model is
reached in this codebase — `httpx.AsyncClient.post` and the sync `httpx.post` — to
raise, then drives all seven sites listed in `docs/LLM_CALLS.md`. A site that
skips the gate fails loudly instead of quietly sending a user's health text to a
provider.
"""

import asyncio
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core import per_user, privacy
from app.core.config import settings
from app.main import app
from tests.conftest import register_user

c = TestClient(app)
PASSWORD = "Str0ngPassw0rd!"


@pytest.fixture()
def no_consent_user(monkeypatch):
    monkeypatch.setattr(settings, "AUTH_DISABLED", False)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key-not-real")

    tag = uuid.uuid4().hex[:8]
    reg = register_user(f"noai-{tag}@example.com", f"noaiuser{tag}")
    uid = reg["user"]["id"]
    privacy.update(uid, {"ai": False})
    assert not privacy.allowed("ai", uid)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("a model was called without AI consent")

    monkeypatch.setattr(httpx.AsyncClient, "post", forbidden)
    monkeypatch.setattr(httpx, "post", forbidden)
    return uid, {"Authorization": f"Bearer {reg['tokens']['access_token']}"}


def test_all_seven_call_sites_take_their_fallback_and_make_no_http_call(no_consent_user):
    uid, headers = no_consent_user

    # 1. POST /chat
    chat = c.post("/api/v1/chat", headers=headers, json={"user_id": uid, "message": "how should I train today?"})
    assert chat.status_code == 200 and chat.json()["reply"]

    # 2. websocket chat's model call, with this account in context (same guard)
    from app.api.v1.endpoints.ws_chat import _stream_gemini

    token = per_user.CURRENT_USER.set(uid)
    try:
        assert asyncio.run(_stream_gemini("how should I train today?", [])) == ""
    finally:
        per_user.CURRENT_USER.reset(token)

    # 3. misinformation check
    misinfo = c.post("/api/v1/misinformation/check", headers=headers, json={"text": "A claim to check"})
    assert misinfo.status_code == 200

    # 4. workout generation
    from app.models.schemas import ReadinessState
    from app.services.recommendation_engine import recommendation_engine

    token = per_user.CURRENT_USER.set(uid)
    try:
        plan = asyncio.run(
            recommendation_engine.generate_workout(
                user_id=uid,
                target_date="2026-01-15",
                readiness_state=ReadinessState.OPTIMAL,
                recovery_score=80,
                sore_muscles=[],
                equipment_access=["bodyweight"],
                target_duration=30,
            )
        )
        assert plan.exercises
    finally:
        per_user.CURRENT_USER.reset(token)

    # 5. goals parser
    from app.services.nlp_pipeline import nlp_pipeline

    token = per_user.CURRENT_USER.set(uid)
    try:
        parsed = asyncio.run(nlp_pipeline.parse_goals_from_text("I want to get stronger in 3 months"))
        assert parsed
        # 6. weekly summary
        summary = asyncio.run(nlp_pipeline.generate_weekly_summary({}, [], []))
        assert summary
    finally:
        per_user.CURRENT_USER.reset(token)

    # 7. photo log refuses before any vision call
    photo = c.post("/api/v1/diet/photo-log", headers=headers, json={"image_base64": "x", "meal_type": "lunch"})
    assert photo.status_code == 403


def test_an_exhausted_quota_falls_back_and_never_calls_a_model(monkeypatch, no_consent_user):
    uid, headers = no_consent_user
    privacy.update(uid, {"ai": True})
    assert privacy.allowed("ai", uid)

    from app.core import llm_quota

    monkeypatch.setattr(llm_quota, "DAILY_CALLS", 0)
    # The durable count says zero calls remain; the next attempt must not go out.
    assert llm_quota.ai_call_allowed(uid) is False

    chat = c.post("/api/v1/chat", headers=headers, json={"user_id": uid, "message": "hello"})
    assert chat.status_code == 200 and chat.json()["reply"]


def test_the_quota_is_printed_at_startup_so_60_vs_10_cannot_drift_silently():
    from app.main import _effective_llm_quota_line

    line = _effective_llm_quota_line()
    assert "LLM_DAILY_CALLS" in line
    assert str(settings.LLM_DAILY_CALLS) in line
