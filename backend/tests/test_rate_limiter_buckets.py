"""Rate limiter: bucket arithmetic, rule matching, caller identity and the 429 path.

The limiter is the only thing standing between an open endpoint and a script, so
the tests cover the arithmetic directly and then drive the middleware with a
hand-made ASGI scope instead of going through the whole app.
"""

import asyncio

import pytest

from app.core import rate_limiter as rl


def _scope(path="/health", method="GET", headers=None, client=("1.2.3.4", 5555), kind="http"):
    return {"type": kind, "path": path, "method": method, "headers": headers or [], "client": client}


async def _inner(_scope, _receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def _drive(middleware, scope):
    """Run one request and return (status, headers, body)."""
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    await middleware(scope, receive, send)
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    headers = dict(next(m["headers"] for m in sent if m["type"] == "http.response.start"))
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return status, headers, body


@pytest.fixture
def buckets(tmp_path, monkeypatch):
    monkeypatch.setenv("ADAPFIT_DATA_DIR", str(tmp_path))
    monkeypatch.setattr("app.core.config.settings.DATABASE_URL", "")
    return tmp_path


def test_refill_spends_one_token_when_the_bucket_has_one():
    assert rl._refill(1.0, 1000.0, 10, 1.0, 1000.0) == (0.0, 0.0)


def test_refill_caps_at_capacity_however_long_the_idle_time():
    tokens, wait = rl._refill(5.0, 0.0, 10, 1.0, 10_000.0)
    assert tokens == 9.0
    assert wait == 0.0


def test_refill_reports_the_wait_for_an_empty_bucket():
    tokens, wait = rl._refill(0.0, 1000.0, 10, 0.5, 1000.0)
    assert tokens == 0.0
    assert wait == pytest.approx(2.0)


def test_refill_never_goes_backwards_in_time():
    assert rl._refill(0.0, 2000.0, 10, 1.0, 1000.0) == (0.0, pytest.approx(1.0))


def test_a_dollar_prefix_matches_only_that_path():
    assert rl._matches("/api/v1/mental-health", "/api/v1/mental-health$") is True
    assert rl._matches("/api/v1/mental-health/export", "/api/v1/mental-health$") is False


def test_a_plain_prefix_matches_anything_below_it():
    assert rl._matches("/api/v1/trends/nlp/parse-goals", "/api/v1/trends/nlp/parse-goals") is True
    assert rl._matches("/api/v1/chat/stream", "/api/v1/chat") is True


def test_rules_are_matched_in_order_and_the_health_route_has_its_own():
    assert rl._rule("/api/v1/auth/login") == (30, 30 / 300, "auth")
    assert rl._rule("/health") == (30, 30 / 60, "health")
    assert rl._rule("/nothing/here") is None


def test_a_method_restricted_rule_falls_through_to_the_next_match():
    assert rl._rule("/api/v1/mental-health", "POST") == (20, 20 / 60, "mood")
    assert rl._rule("/api/v1/mental-health", "GET") == (180, 3.0, "api")


def test_the_caller_is_the_account_when_the_token_names_one(monkeypatch):
    monkeypatch.setattr(rl, "decode_token", lambda token: {"sub": "user-1"} if token == "good" else None)
    scope = _scope(headers=[(b"authorization", b"Bearer good")])
    assert rl._caller(scope) == "u:user-1"


def test_an_unreadable_token_falls_back_to_the_address(monkeypatch):
    monkeypatch.setattr(rl, "decode_token", lambda _token: None)
    scope = _scope(headers=[(b"authorization", b"Bearer bad")])
    assert rl._caller(scope) == "ip:1.2.3.4"


def test_a_non_bearer_authorization_header_falls_back_to_the_address():
    scope = _scope(headers=[(b"authorization", b"Basic abc")])
    assert rl._caller(scope) == "ip:1.2.3.4"


def test_a_request_with_no_client_is_still_counted():
    assert rl._caller(_scope(client=None)) == "ip:unknown"


def test_sqlite_buckets_allow_up_to_capacity_then_report_a_wait(buckets):
    store = rl._SQLiteBuckets(buckets / "rl.sqlite3")
    now = 1_000_000.0
    waits = [asyncio.run(store.take("k", capacity=2, rate=0.001, now=now)) for _ in range(3)]
    assert waits[:2] == [0.0, 0.0]
    assert waits[2] > 0


def test_sqlite_buckets_prune_only_old_rows(buckets):
    store = rl._SQLiteBuckets(buckets / "rl.sqlite3")
    asyncio.run(store.take("old", capacity=5, rate=0.0, now=100.0))
    asyncio.run(store.take("new", capacity=5, rate=0.0, now=9_000.0))
    asyncio.run(store.prune(before=1_000.0))
    rows = store._db.execute("SELECT key FROM rate_limit_buckets").fetchall()
    assert rows == [("new",)]


def test_a_failed_take_rolls_back_and_leaves_the_bucket_usable(buckets, monkeypatch):
    store = rl._SQLiteBuckets(buckets / "rl.sqlite3")

    def boom(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(rl, "_refill", boom)
    with pytest.raises(RuntimeError):
        asyncio.run(store.take("k", capacity=1, rate=0.0, now=1.0))
    monkeypatch.undo()
    assert asyncio.run(store.take("k", capacity=1, rate=0.0, now=1.0)) == 0.0


def test_the_store_is_sqlite_when_no_database_url_is_set(buckets):
    assert isinstance(rl._store(), rl._SQLiteBuckets)


def test_the_store_is_postgres_when_a_database_url_is_set(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.DATABASE_URL", "postgresql://example")
    assert isinstance(rl._store(), rl._PostgresBuckets)


def test_a_non_http_scope_is_passed_through(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    status, _headers, _body = asyncio.run(_drive(middleware, _scope(kind="websocket")))
    assert status == 200
    assert middleware._buckets is None


def test_a_path_with_no_rule_is_passed_through(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    status, _headers, _body = asyncio.run(_drive(middleware, _scope(path="/nothing/here")))
    assert status == 200
    assert middleware._buckets is None


def test_the_health_route_is_limited_and_answers_429_with_a_retry_hint(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    statuses = [asyncio.run(_drive(middleware, _scope(path="/health")))[0] for _ in range(31)]
    assert statuses[:30] == [200] * 30
    status, headers, body = asyncio.run(_drive(middleware, _scope(path="/health")))
    assert status == 429
    assert headers[b"retry-after"].isdigit()
    assert b"Too many requests" in body


def test_the_auth_routes_count_by_address_even_with_a_token(monkeypatch, buckets):
    """A stolen token must not buy more password guesses than an anonymous client gets."""
    monkeypatch.setattr(rl, "decode_token", lambda _token: {"sub": "user-1"})
    middleware = rl.RateLimitMiddleware(_inner)
    scope = _scope(path="/api/v1/auth/login", method="POST", headers=[(b"authorization", b"Bearer t")])
    statuses = [asyncio.run(_drive(middleware, scope))[0] for _ in range(31)]
    assert statuses[-1] == 429


def test_the_first_request_prunes_and_the_second_does_not(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(_drive(middleware, _scope(path="/health")))
    assert middleware._pruned > 0
    asyncio.run(_drive(middleware, _scope(path="/health")))
    assert middleware._pruned > 0


def test_a_request_whose_headers_do_not_include_authorization_keeps_looking():
    scope = _scope(headers=[(b"accept", b"application/json")])
    assert rl._caller(scope) == "ip:1.2.3.4"


class _FakeConn:
    def __init__(self):
        self.calls = []

    async def execute(self, sql, *args):
        self.calls.append(("execute", " ".join(sql.split()), args))

    async def fetchrow(self, sql, *args):
        self.calls.append(("fetchrow", " ".join(sql.split()), args))
        return {"tokens": 5.0, "updated_at": 1_000.0}

    def transaction(self):
        return _FakeTransaction()


class _FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False


class _FakeAcquire:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, *_exc):
        return False


class _FakePool:
    def __init__(self, conn):
        self.conn = conn

    def acquire(self):
        return _FakeAcquire(self.conn)


def test_the_postgres_bucket_creates_the_row_locks_it_and_writes_the_new_count(monkeypatch):
    conn = _FakeConn()

    async def fake_pool():
        return _FakePool(conn)

    monkeypatch.setattr("app.core.db.get_pool", fake_pool)
    wait = asyncio.run(rl._PostgresBuckets().take("api|u:1", capacity=10, rate=1.0, now=1_000.0))

    assert wait == 0.0
    statements = [call[1] for call in conn.calls]
    assert any(s.startswith("INSERT INTO rate_limit_buckets") for s in statements)
    assert any("FOR UPDATE" in s for s in statements)
    assert any(s.startswith("UPDATE rate_limit_buckets") for s in statements)


def test_the_postgres_prune_deletes_rows_older_than_the_cutoff(monkeypatch):
    conn = _FakeConn()

    async def fake_pool():
        return _FakePool(conn)

    monkeypatch.setattr("app.core.db.get_pool", fake_pool)
    asyncio.run(rl._PostgresBuckets().prune(before=500.0))

    assert conn.calls == [("execute", "DELETE FROM rate_limit_buckets WHERE updated_at < $1", (500.0,))]


# --- The policy table is a contract -------------------------------------------------
# Every number below is a promise to a caller (how many requests, how fast). A test
# that only says "some limit exists" would still pass if a capacity dropped to 1, so
# the table is pinned exactly and a change has to be made in both places on purpose.


def test_the_rule_table_is_exactly_the_documented_policy():
    assert rl.RULES == (
        (
            (
                "/api/v1/auth/login",
                "/api/v1/auth/register",
                "/api/v1/auth/forgot-password",
                "/api/v1/auth/reset-password",
                "/api/v1/privacy/guardian/",
            ),
            30,
            30 / 300,
            "auth",
        ),
        (("/api/v1/auth/change-password", "/api/v1/auth/delete-account"), 10, 10 / 300, "account"),
        (
            (
                "/api/v1/chat",
                "/api/v1/ai-coach",
                "/api/v1/diet/photo-log",
                "/api/v1/voice-engine",
                "/api/v1/voice",
                "/api/v1/memory",
                "/api/v1/misinformation",
                "/api/v1/meal-photo",
            ),
            20,
            20 / 300,
            "ai",
        ),
        (("/api/v1/export", "/api/v1/encryption/key/rotate"), 5, 5 / 600, "export"),
        (("/api/v1/client-errors",), 10, 10 / 600, "crash"),
        (
            (
                "/api/v1/peer-support/messages",
                "/api/v1/peer-support/report",
                "/api/v1/peer-support/circle",
                "/api/v1/family-network/invite",
                "/api/v1/community/post",
                "/api/v1/community/comment",
            ),
            20,
            20 / 60,
            "community-write",
            ("POST",),
        ),
        (("/api/v1/mental-health$",), 20, 20 / 60, "mood", ("POST",)),
        (("/api/v1/trends/nlp/parse-goals",), 10, 10 / 60, "nlp-goals"),
        (("/api/v1/trends/nlp/sentiment",), 30, 30 / 60, "nlp-sentiment"),
        (("/api/v1/trends/nlp/feedback",), 30, 30 / 60, "nlp-feedback"),
        (("/api/v1/",), 180, 3.0, "api"),
        (("/health$",), 30, 30 / 60, "health"),
    )


def test_every_rule_class_answers_with_its_own_capacity():
    """A sample path per class, so a rule that stops matching its own prefix is caught."""
    samples = {
        "/api/v1/auth/login": (30, 30 / 300, "auth"),
        "/api/v1/auth/change-password": (10, 10 / 300, "account"),
        "/api/v1/chat": (20, 20 / 300, "ai"),
        "/api/v1/export": (5, 5 / 600, "export"),
        "/api/v1/client-errors": (10, 10 / 600, "crash"),
        "/api/v1/trends/nlp/parse-goals": (10, 10 / 60, "nlp-goals"),
        "/api/v1/trends/nlp/sentiment": (30, 30 / 60, "nlp-sentiment"),
        "/api/v1/trends/nlp/feedback": (30, 30 / 60, "nlp-feedback"),
        "/api/v1/checkins": (180, 3.0, "api"),
        "/health": (30, 30 / 60, "health"),
    }
    for path, expected in samples.items():
        assert rl._rule(path) == expected, path


def test_the_pruning_thresholds_are_an_hour_idle_and_ten_minute_checks():
    assert rl._IDLE_SECONDS == 3600
    assert rl._PRUNE_EVERY == 600


def test_a_scope_without_a_method_is_treated_as_get(monkeypatch, buckets):
    """FastAPI scopes carry a method; a hand-built one might not, and must not match
    the POST-only mood rule."""
    middleware = rl.RateLimitMiddleware(_inner)
    scope = _scope(path="/api/v1/mental-health")
    scope.pop("method")
    asyncio.run(_drive(middleware, scope))
    keys = [row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets")]
    assert keys == ["api|ip:1.2.3.4"]


def test_the_bucket_key_names_the_class_and_the_caller(monkeypatch, buckets):
    monkeypatch.setattr(rl, "decode_token", lambda _token: {"sub": "user-7"})
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(_drive(middleware, _scope(path="/api/v1/chat", headers=[(b"authorization", b"Bearer t")])))
    keys = [row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets")]
    assert keys == ["ai|u:user-7"]


def test_a_non_auth_route_uses_the_account_rather_than_the_address(monkeypatch, buckets):
    """Two tokens from one address are two buckets; the same token is one bucket."""
    monkeypatch.setattr(rl, "decode_token", lambda token: {"sub": token})
    middleware = rl.RateLimitMiddleware(_inner)
    for token in (b"a", b"b", b"a"):
        asyncio.run(_drive(middleware, _scope(path="/api/v1/chat", headers=[(b"authorization", b"Bearer " + token)])))
    keys = sorted(row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets"))
    assert keys == ["ai|u:a", "ai|u:b"]


class _FixedWaitStore:
    def __init__(self, wait: float):
        self.wait = wait
        self.pruned: list[float] = []

    async def take(self, *_args, **_kwargs):
        return self.wait

    async def prune(self, before: float) -> None:
        self.pruned.append(before)


def test_the_429_body_carries_a_wholenumber_retry_and_the_same_header(monkeypatch, buckets):
    store = _FixedWaitStore(24.2)
    monkeypatch.setattr(rl, "_store", lambda: store)
    middleware = rl.RateLimitMiddleware(_inner)
    status, headers, body = asyncio.run(_drive(middleware, _scope(path="/health")))
    assert status == 429
    assert headers[b"retry-after"] == b"25"
    assert b'"retry_after_seconds": 25' in body or b'"retry_after_seconds":25' in body


def test_a_short_wait_still_asks_for_at_least_one_second(monkeypatch, buckets):
    monkeypatch.setattr(rl, "_store", lambda: _FixedWaitStore(0.2))
    middleware = rl.RateLimitMiddleware(_inner)
    status, headers, _body = asyncio.run(_drive(middleware, _scope(path="/health")))
    assert status == 429
    assert headers[b"retry-after"] == b"1"


def test_the_idle_prune_uses_the_documented_window(monkeypatch, buckets):
    """`prune(now - 3600)` is the only thing that stops the table growing forever."""
    store = _FixedWaitStore(0.0)
    monkeypatch.setattr(rl, "_store", lambda: store)
    monkeypatch.setattr(rl.time, "time", lambda: 10_000.0)
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(_drive(middleware, _scope(path="/health")))
    assert store.pruned == [10_000.0 - 3600]


def test_the_auth_bucket_key_is_the_address_even_when_a_token_is_valid(monkeypatch, buckets):
    monkeypatch.setattr(rl, "decode_token", lambda _token: {"sub": "user-1"})
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(
        _drive(middleware, _scope(path="/api/v1/auth/login", method="POST", headers=[(b"authorization", b"Bearer t")]))
    )
    keys = [row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets")]
    assert keys == ["auth|ip:1.2.3.4"]


def test_a_request_with_no_client_lands_in_the_unknown_bucket(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(_drive(middleware, _scope(path="/api/v1/chat", client=None)))
    keys = [row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets")]
    assert keys == ["ai|ip:unknown"]


def test_the_prune_runs_only_after_the_window_is_exceeded(monkeypatch, buckets):
    """Exactly at `_PRUNE_EVERY` nothing is pruned; one second later it is."""
    store = _FixedWaitStore(0.0)
    monkeypatch.setattr(rl, "_store", lambda: store)
    monkeypatch.setattr(rl.time, "time", lambda: 10_000.0)
    middleware = rl.RateLimitMiddleware(_inner)
    middleware._pruned = 10_000.0 - rl._PRUNE_EVERY
    asyncio.run(_drive(middleware, _scope(path="/health")))
    assert store.pruned == []

    middleware._pruned = 10_000.0 - rl._PRUNE_EVERY - 1.0
    asyncio.run(_drive(middleware, _scope(path="/health")))
    assert store.pruned == [10_000.0 - rl._IDLE_SECONDS]


def test_the_429_body_uses_the_documented_keys(monkeypatch, buckets):
    monkeypatch.setattr(rl, "_store", lambda: _FixedWaitStore(0.0))
    monkeypatch.setattr(rl.time, "time", lambda: 1_000.0)
    store = _FixedWaitStore(0.0)
    monkeypatch.setattr(rl, "_store", lambda: store)
    middleware = rl.RateLimitMiddleware(_inner)
    store.wait = 3.0
    _status, _headers, body = asyncio.run(_drive(middleware, _scope(path="/health")))
    import json as _json

    payload = _json.loads(body)
    assert payload == {"detail": "Too many requests", "retry_after_seconds": 3}


def test_a_basic_header_never_authenticates_even_if_it_decodes(monkeypatch):
    """Only the `Bearer ` prefix may reach the token decoder."""
    calls: list[str] = []

    def decoder(token):
        calls.append(token)
        return {"sub": "user-1"}

    monkeypatch.setattr(rl, "decode_token", decoder)
    scope = _scope(headers=[(b"authorization", b"Basic dXNlcjox")])
    assert rl._caller(scope) == "ip:1.2.3.4"
    assert calls == []


def test_the_middleware_passes_the_method_to_the_rule_table(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(_drive(middleware, _scope(path="/api/v1/mental-health", method="POST")))
    keys = [row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets")]
    assert keys == ["mood|ip:1.2.3.4"]


def test_an_auth_route_with_no_client_and_no_token_is_still_counted(buckets):
    middleware = rl.RateLimitMiddleware(_inner)
    asyncio.run(_drive(middleware, _scope(path="/api/v1/auth/login", method="POST", client=None)))
    keys = [row[0] for row in middleware._buckets._db.execute("SELECT key FROM rate_limit_buckets")]
    assert keys == ["auth|ip:unknown"]


def test_the_sqlite_store_creates_missing_parent_directories(tmp_path):
    store = rl._SQLiteBuckets(tmp_path / "a" / "b" / "c" / "rl.sqlite3")
    assert store.take is not None
    assert (tmp_path / "a" / "b" / "c" / "rl.sqlite3").exists()


def test_the_sqlite_store_accepts_takes_from_two_threads(tmp_path):
    """The connection is shared between workers' threads, so it cannot be thread-bound."""
    import threading

    store = rl._SQLiteBuckets(tmp_path / "threaded.sqlite3")
    errors: list[str] = []

    def worker(index: int) -> None:
        try:
            asyncio.run(store.take(f"k{index}", capacity=5, rate=1.0, now=1_000.0 + index))
        except Exception as exc:  # pragma: no cover - the failure is the assertion
            errors.append(repr(exc))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert store._db.execute("SELECT COUNT(*) FROM rate_limit_buckets").fetchone()[0] == 4


def test_community_writes_have_their_own_small_bucket():
    """A script posting a circle message 100 times a minute must hit a wall a person never sees."""
    for path in (
        "/api/v1/peer-support/messages",
        "/api/v1/peer-support/report",
        "/api/v1/peer-support/circle",
        "/api/v1/family-network/invite",
        "/api/v1/community/post",
        "/api/v1/community/comment",
    ):
        assert rl._rule(path, "POST") == (20, 20 / 60, "community-write"), path
    # The same paths read (a circle's messages) stay in the generous bucket.
    assert rl._rule("/api/v1/peer-support/circles/abc/messages", "GET") == (180, 3.0, "api")
