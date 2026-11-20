"""The coach's memory states its retention and can be erased (plan m5.4)."""

from fastapi.testclient import TestClient

from app.main import app
from app.services.ai.conversational_memory import conversational_memory as memory

c = TestClient(app)


def test_retention_is_stated_and_points_at_the_erasure_route():
    data = c.get("/api/v1/memory/retention").json()["data"]
    assert data["retention_days"] > 0
    assert data["clear_endpoint"].startswith("DELETE /api/v1/memory/")


def test_forget_removes_summaries_and_preferences():
    user = "mem-forget"
    session = memory.start_session(user)
    memory.add_turn(session, "user", "I want to bench 100 kg by June", intent="strength")
    memory.end_session(session, user)
    memory._update_preferences(user, {"units": "kg"})
    assert memory.get_conversation_count(user) >= 1

    out = c.delete(f"/api/v1/memory/{user}").json()["data"]
    assert out["cleared"] is True and out["items_removed"] >= 1
    assert memory.get_conversation_count(user) == 0
    assert memory.get_all_preferences(user) == {}


def test_forgetting_an_unknown_user_is_harmless():
    assert c.delete("/api/v1/memory/never-seen").json()["data"]["items_removed"] == 0
