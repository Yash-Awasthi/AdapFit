"""Two workers over one store: what A writes, B reads, in both directions.

Production runs `WEB_CONCURRENCY=2`, so "it works in one process" is not a
property of the product. This test starts a real second Python process that
serves the same HTTP routes, and each process reads a record the other wrote.
The store is whatever `ADAPFIT_DATA_DIR` points at (conftest gives each run its
own directory), so the two processes share persistence and nothing else.

Before m1.1.2 `APIRateLimiter` kept tiers and request logs in plain dicts, so
whichever worker answered answered "free" — this test fails on that code.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

c = TestClient(app)
BACKEND = Path(__file__).resolve().parents[1]

WORKER = """
import json, sys
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
calls = json.loads(sys.argv[1])
out = []
for method, path, body in calls:
    response = client.post(path, json=body) if method == "POST" else client.get(path)
    out.append([response.status_code, response.json()])
print(json.dumps(out))
"""


def _other_worker(calls: list[tuple[str, str, dict | None]]) -> list[list]:
    """Serve the calls from a second process sharing this run's data directory."""
    completed = subprocess.run(
        [sys.executable, "-c", WORKER, json.dumps(calls)],
        cwd=str(BACKEND),
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout.strip().splitlines()[-1])


@pytest.fixture(autouse=True)
def _auth(monkeypatch):
    monkeypatch.setattr(settings, "AUTH_DISABLED", True)


def test_each_worker_reads_what_the_other_wrote():
    # This process writes a tier for worker-local; the second process writes one
    # for worker-remote and reads back what this one wrote.
    assert c.post("/api/v1/rate-limit/tier", json={"user_id": "worker-local", "tier": "premium"}).status_code == 200

    remote = _other_worker(
        [
            ("POST", "/api/v1/rate-limit/tier", {"user_id": "worker-remote", "tier": "free"}),
            ("GET", "/api/v1/rate-limit/stats/worker-local", None),
        ]
    )
    assert remote[0][0] == 200
    assert remote[1][0] == 200
    assert remote[1][1]["tier"] == "premium", "the second worker did not see the first worker's write"

    stats = c.get("/api/v1/rate-limit/stats/worker-remote").json()
    assert stats["tier"] == "free"
    assert c.get("/api/v1/rate-limit/stats/worker-local").json()["tier"] == "premium"
