"""A mute hides a person without blocking them, and it holds everywhere they appear (plan m2/5)."""

from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


def _post(author: str) -> str:
    r = c.post(
        f"/api/v1/community/share?user_id={author}", json={"title": "Pull day", "caption": "hi", "is_public": True}
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _feed(viewer: str) -> set[str]:
    return {s["id"] for s in c.get(f"/api/v1/community/feed?user_id={viewer}&limit=100").json()}


def test_muting_hides_their_posts_only_for_the_muter():
    sid = _post("mute-author")
    assert c.post("/api/v1/community/mute/mute-author?user_id=m1").status_code == 200
    assert sid not in _feed("m1")
    assert sid in _feed("m2")
    assert c.delete("/api/v1/community/mute/mute-author?user_id=m1").json()["muted"] == []
    assert sid in _feed("m1")


def test_mute_hides_comments_too():
    sid = _post("mute-host")
    c.post(f"/api/v1/community/{sid}/comments?user_id=mute-talker", json={"text": "hello"})
    c.post("/api/v1/community/mute/mute-talker?user_id=m3")
    seen = c.get(f"/api/v1/community/{sid}/comments?user_id=m3").json()
    assert all(x["user_id"] != "mute-talker" for x in seen)
    still = c.get(f"/api/v1/community/{sid}/comments?user_id=m4").json()
    assert any(x["user_id"] == "mute-talker" for x in still)


def test_mute_cannot_target_yourself():
    assert c.post("/api/v1/community/mute/m5?user_id=m5").status_code == 400


def test_mute_holds_in_peer_support_messages():
    from app.services.social.peer_support import peer_support_service as peer_support

    created = c.post(
        "/api/v1/peer-support/circle",
        json={"user_id": "mute-poster", "data": {"name": "Mute test circle", "goal": "support"}},
    )
    assert created.status_code in (200, 201), created.text
    circle_id = created.json()["data"]["circle_id"]
    c.post(f"/api/v1/peer-support/circles/{circle_id}/join?user_id=mute-poster")
    c.post(f"/api/v1/peer-support/circles/{circle_id}/join?user_id=mute-reader")
    c.post(
        "/api/v1/peer-support/messages", json={"circle_id": circle_id, "text": "checking in", "user_id": "mute-poster"}
    )
    c.post("/api/v1/community/mute/mute-poster?user_id=mute-reader")

    hidden = peer_support.get_messages(circle_id, viewer_id="mute-reader")
    shown = peer_support.get_messages(circle_id, viewer_id="someone-else")
    assert all(m["text"] != "checking in" for m in hidden)
    assert any(m["text"] == "checking in" for m in shown)
