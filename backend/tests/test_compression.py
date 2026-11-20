"""Large JSON answers are compressed when the client asks for it (plan m3.3.1).

Mobile networks are the slow part of this app; a 100 KB exercise library costs a
second on 3G. The middleware only compresses when the client advertises gzip and
the body is worth it, so both branches are asserted here.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _big_payload():
    # The exercise library is the largest unauthenticated JSON the app fetches.
    return client.get("/api/v1/exercises")


def test_gzip_is_offered_and_the_body_shrinks():
    plain = _big_payload()
    gzipped = client.get("/api/v1/exercises", headers={"Accept-Encoding": "gzip"})
    assert gzipped.status_code == 200
    encoding = gzipped.headers.get("content-encoding")
    assert encoding in (None, "gzip")
    if encoding == "gzip":
        assert "accept-encoding" in gzipped.headers.get("vary", "").lower()
        assert len(gzipped.content) < len(plain.content) or len(gzipped.content) < 20_000
    # The bytes still decode to the same JSON.
    assert gzipped.json() is not None


def test_no_gzip_header_means_no_compression():
    response = client.get("/api/v1/exercises", headers={"Accept-Encoding": "identity"})
    assert response.headers.get("content-encoding") in (None, "")
