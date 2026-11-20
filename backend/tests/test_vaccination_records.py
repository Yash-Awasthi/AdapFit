"""Vaccination records: add, list, delete — deletion is per record and per owner (plan m4.1.2)."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from tests.conftest import register_user

client = TestClient(app)


@pytest.fixture(autouse=True)
def _auth_enforced(monkeypatch):
    monkeypatch.setattr(settings, "AUTH_DISABLED", False)


def _account() -> tuple[str, dict]:
    token = uuid.uuid4().hex[:10]
    result = register_user(f"vax-{token}@example.com", f"vax{token}")
    assert "error" not in result, result
    return result["user"]["id"], {"Authorization": f"Bearer {result['tokens']['access_token']}"}


def _add(user: str, headers: dict, vaccine_key: str = "covid19_pfizer", date: str = "2024-01-05") -> dict:
    response = client.post(
        "/api/v1/passport/vaccination/add",
        json={
            "user_id": user,
            "vaccine_key": vaccine_key,
            "dose_number": 1,
            "date_administered": date,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_records_are_listed_newest_first_with_ids():
    user, headers = _account()
    older = _add(user, headers, "covid19_pfizer", "2021-06-01")
    newer = _add(user, headers, "covid19_pfizer", "2024-01-05")
    rows = client.get(f"/api/v1/passport/vaccinations/{user}/records", headers=headers).json()
    assert [r["id"] for r in rows][:2] == [newer["id"], older["id"]]


def test_delete_removes_only_that_record():
    user, headers = _account()
    keep = _add(user, headers, "covid19_pfizer", "2021-06-01")
    drop = _add(user, headers, "hepatitis_b", "2023-02-02")

    response = client.delete(f"/api/v1/passport/vaccinations/{user}/{drop['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["deleted"] is True

    rows = client.get(f"/api/v1/passport/vaccinations/{user}/records", headers=headers).json()
    assert [r["id"] for r in rows] == [keep["id"]]


def test_another_users_record_cannot_be_deleted():
    owner, owner_headers = _account()
    stranger, stranger_headers = _account()
    record = _add(owner, owner_headers)
    response = client.delete(f"/api/v1/passport/vaccinations/{stranger}/{record['id']}", headers=stranger_headers)
    assert response.status_code == 404
    still_there = client.get(f"/api/v1/passport/vaccinations/{owner}/records", headers=owner_headers).json()
    assert [r["id"] for r in still_there] == [record["id"]]


def test_unknown_record_is_a_404_not_a_silent_success():
    user, headers = _account()
    _add(user, headers)
    response = client.delete(f"/api/v1/passport/vaccinations/{user}/not-a-real-id", headers=headers)
    assert response.status_code == 404


def test_records_appear_in_the_portability_export():
    user, headers = _account()
    _add(user, headers, "influenza", "2025-10-01")
    formats = client.get("/api/v1/export/formats", headers=headers).json()
    ids = [t["id"] for t in formats["data_types"]]
    assert "vaccinations" in ids
    body = client.get("/api/v1/export/vaccinations?format=json", headers=headers).json()
    assert any(row.get("vaccine_key") == "influenza" for row in body["data"]["vaccinations"])
