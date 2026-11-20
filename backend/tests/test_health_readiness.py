"""Liveness and readiness say two different things (plan m2.5.1).

`/health/live` answers for the process only. `/health/ready` answers for the
things a request needs: the database, migrations at head, and a loaded keyring.
A process that is alive but cannot write is not ready, and the load balancer must
stop sending it traffic — so the test forces each dependency to fail in turn.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _no_db(monkeypatch):
    import app.main as main_module

    async def unreachable() -> tuple[str, str]:
        return "error", "unknown"

    monkeypatch.setattr(main_module, "_database_check", unreachable)


def test_liveness_answers_even_when_every_dependency_is_down(monkeypatch):
    _no_db(monkeypatch)
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "live"}


def test_readiness_is_503_when_the_database_is_unreachable(monkeypatch):
    _no_db(monkeypatch)
    response = client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["db"] == "error"
    # Reachable again -> ready, with the same names in the body.
    import app.main as main_module

    async def reachable() -> tuple[str, str]:
        return "ok", "ok"

    monkeypatch.setattr(main_module, "_database_check", reachable)
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["checks"]["db"] == "ok"


def test_readiness_is_503_when_the_keyring_cannot_load(monkeypatch):
    from app.core import crypto

    def broken() -> str:
        raise RuntimeError("DATA_ENCRYPTION_KEYS is required in production")

    monkeypatch.setattr(crypto, "active_key_id", broken)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["key_ring"] == "error"


def test_readiness_reports_each_dependency_by_name(monkeypatch):
    _no_db(monkeypatch)
    checks = client.get("/health/ready").json()["checks"]
    assert set(checks) == {"db", "migration_head", "key_ring"}


def test_the_old_ready_alias_answers_the_same_verdict(monkeypatch):
    _no_db(monkeypatch)
    assert client.get("/ready").status_code == client.get("/health/ready").status_code == 503


def test_health_stays_the_public_status_only_endpoint():
    body = client.get("/health").json()
    # A public probe must not leak record counts or user data.
    assert set(body) <= {"status", "version", "services"}
    assert body["status"] == "healthy"
