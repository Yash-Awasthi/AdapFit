"""Peer support: list, post, report — and the boundaries around each (plan m4.1.1).

The screen the plan asks for is only honest if the API refuses the four things a
user could do by accident: read member ids, post without joining, report
themselves, and report the same person twice into two moderation rows.
"""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _user() -> str:
    return f"peer-{uuid.uuid4()}"


def _create_circle(user: str) -> str:
    client.post("/api/v1/peer-support/profile", json={"user_id": user, "data": {"goals": ["fitness"]}})
    response = client.post(
        "/api/v1/peer-support/circle",
        json={"user_id": user, "data": {"name": "Morning crew", "topic": "fitness"}},
    )
    assert response.status_code == 200
    return response.json()["data"]["circle_id"]


def test_a_circle_is_listed_without_member_ids():
    owner = _user()
    circle_id = _create_circle(owner)
    listing = client.get("/api/v1/peer-support/circles").json()
    assert listing["success"] is True
    circle = next(c for c in listing["data"] if c["circle_id"] == circle_id)
    assert circle["members"] == 1
    assert "members" in circle and isinstance(circle["members"], int)
    assert "member_ids" not in circle
    assert owner not in str(circle)


def test_posting_requires_membership_then_shows_an_anonymous_message():
    owner = _user()
    circle_id = _create_circle(owner)
    stranger = _user()

    refused = client.post(
        "/api/v1/peer-support/messages",
        json={"user_id": stranger, "circle_id": circle_id, "text": "hello"},
    ).json()
    assert refused["success"] is False
    assert "Join" in refused["error"]

    client.post(f"/api/v1/peer-support/circle/{circle_id}/join?user_id={stranger}")
    sent = client.post(
        "/api/v1/peer-support/messages",
        json={"user_id": stranger, "circle_id": circle_id, "text": "  first week done  ", "anonymous": True},
    ).json()
    assert sent["success"] is True
    assert sent["data"]["text"] == "first week done"
    assert sent["data"]["from"] == "anonymous"
    assert stranger not in str(sent["data"])

    messages = client.get(f"/api/v1/peer-support/circles/{circle_id}/messages").json()["data"]
    assert messages[-1]["text"] == "first week done"


def test_empty_and_overlong_messages_are_refused_not_truncated():
    owner = _user()
    circle_id = _create_circle(owner)
    for text in ("   ", "x" * 1001):
        body = client.post(
            "/api/v1/peer-support/messages",
            json={"user_id": owner, "circle_id": circle_id, "text": text},
        ).json()
        assert body["success"] is False
    assert client.get(f"/api/v1/peer-support/circles/{circle_id}/messages").json()["data"] == []


def test_reports_are_recorded_once_and_require_a_reason():
    reporter, reported = _user(), _user()
    circle_id = _create_circle(reporter)

    self_report = client.post(
        "/api/v1/peer-support/report",
        json={"reporter_id": reporter, "reported_id": reporter, "reason": "test"},
    ).json()
    assert self_report["success"] is False

    no_reason = client.post(
        "/api/v1/peer-support/report",
        json={"reporter_id": reporter, "reported_id": reported, "reason": "  ", "circle_id": circle_id},
    ).json()
    assert no_reason["success"] is False

    first = client.post(
        "/api/v1/peer-support/report",
        json={"reporter_id": reporter, "reported_id": reported, "reason": "harassment", "circle_id": circle_id},
    ).json()
    second = client.post(
        "/api/v1/peer-support/report",
        json={"reporter_id": reporter, "reported_id": reported, "reason": "harassment", "circle_id": circle_id},
    ).json()
    assert first["success"] and first["data"]["duplicate"] is False
    assert second["data"]["duplicate"] is True
    assert first["data"]["report_id"] == second["data"]["report_id"]


def test_a_community_block_also_hides_circle_posts():
    """One block list: blocking someone in Community must stop their circle posts too."""
    owner, author, third = _user(), _user(), _user()
    circle_id = _create_circle(owner)
    for person in (author, third):
        client.post(f"/api/v1/peer-support/circle/{circle_id}/join?user_id={person}")
    client.post(
        "/api/v1/peer-support/messages",
        json={"user_id": author, "circle_id": circle_id, "text": "from the blocked author"},
    )

    client.post("/api/v1/community/block/" + author + "?user_id=" + third)
    seen_by_third = client.get(f"/api/v1/peer-support/circles/{circle_id}/messages?viewer_id={third}").json()["data"]
    seen_by_owner = client.get(f"/api/v1/peer-support/circles/{circle_id}/messages?viewer_id={owner}").json()["data"]
    assert seen_by_third == []
    assert [m["text"] for m in seen_by_owner] == ["from the blocked author"]
    assert "author_id" not in seen_by_owner[0]
