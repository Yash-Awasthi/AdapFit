"""Every response carries one request id, and it is the id in the log line (m2.5.3)."""

import logging

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@app.get("/__test/boom", include_in_schema=False)
async def _boom():
    raise RuntimeError("forced failure for the request-id test")


def test_a_generated_id_is_returned_and_echoed():
    response = client.get("/health/live")
    assert response.status_code == 200
    request_id = response.headers.get("X-Request-ID")
    assert request_id and len(request_id) >= 8


def test_an_acceptable_client_id_is_honoured():
    supplied = "abc12345-test-run"
    response = client.get("/health/live", headers={"X-Request-ID": supplied})
    assert response.headers["X-Request-ID"] == supplied


def test_an_unsafe_client_id_is_replaced():
    response = client.get("/health/live", headers={"X-Request-ID": "not a valid id \n<img>"})
    assert response.headers["X-Request-ID"] != "not a valid id \n<img>"


def test_a_forced_500_carries_the_same_id_in_the_header_body_and_log(caplog):
    supplied = "boom-request-0001"
    with caplog.at_level(logging.ERROR, logger="adapfit.errors"):
        response = client.get("/__test/boom", headers={"X-Request-ID": supplied})

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == supplied
    assert response.json()["error"]["request_id"] == supplied
    assert supplied in caplog.text
