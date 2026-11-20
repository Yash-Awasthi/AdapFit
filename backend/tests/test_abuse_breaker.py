"""Abuse tripping stops writes and leaves reads alone (plan m6.5)."""

from fastapi.testclient import TestClient

from app.core.abuse_breaker import ACCOUNT_COOLDOWN_SECONDS, ACCOUNT_LIMIT, GLOBAL_LIMIT, AbuseBreaker
from app.main import app

c = TestClient(app)


class FakeClock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_five_signals_pause_writes_for_the_cooldown():
    clock = FakeClock()
    breaker = AbuseBreaker(clock=clock)
    for _ in range(ACCOUNT_LIMIT - 1):
        assert breaker.record("abuser") is False
    assert breaker.record("abuser") is True
    assert breaker.blocks_writes("abuser")
    assert breaker.blocks_writes("someone-else") is False
    clock.advance(ACCOUNT_COOLDOWN_SECONDS + 1)
    assert breaker.blocks_writes("abuser") is False


def test_old_signals_age_out_of_the_window():
    clock = FakeClock()
    breaker = AbuseBreaker(clock=clock)
    for _ in range(ACCOUNT_LIMIT - 1):
        breaker.record("slow")
    clock.advance(3601)
    breaker.record("slow")
    assert breaker.blocks_writes("slow") is False


def test_a_flood_of_accounts_trips_the_global_breaker():
    clock = FakeClock()
    breaker = AbuseBreaker(clock=clock)
    for index in range(GLOBAL_LIMIT):
        breaker.record(f"acct-{index}")
    assert breaker.global_tripped() is True
    clock.advance(301)
    assert breaker.global_tripped() is False


def test_state_is_reportable_for_support():
    clock = FakeClock()
    breaker = AbuseBreaker(clock=clock)
    breaker.record("reporter")
    state = breaker.state("reporter")
    assert state["signals"] == 1 and state["blocked"] is False


def test_a_tripped_account_is_refused_at_the_api():
    from app.core.abuse_breaker import abuse_breaker

    sid = c.post("/api/v1/community/share?user_id=breaker-host", json={"title": "x", "is_public": True}).json()["id"]
    for _ in range(ACCOUNT_LIMIT):
        abuse_breaker.record("breaker-host")
    refused = c.post(f"/api/v1/community/{sid}/comments?user_id=breaker-host", json={"text": "hi"})
    assert refused.status_code == 429
    assert refused.headers["Retry-After"].isdigit()
    # Reading still works.
    assert c.get(f"/api/v1/community/{sid}/comments?user_id=breaker-host").status_code == 200
    abuse_breaker.reset("breaker-host")
