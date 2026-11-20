"""A confidence in the response is one the model reported, or null.

`food_vision` used to answer `confidence: 0.85` for every item of every photo:
a made-up number, forbidden by `docs/PRODUCT_SCOPE.md` rule 3 ("measured or
missing"). These tests pin the two halves of the fix — nothing invented, and a
real per-item confidence passed through unchanged.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services import food_vision

c = TestClient(app)


class _FakeResponse:
    def __init__(self, items: list[dict]):
        self.status_code = 200
        self._items = items

    def json(self):
        text = json.dumps(self._items)
        return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def _model_says(items: list[dict], monkeypatch):
    def fake_post(*_args, **_kwargs):
        return _FakeResponse(items)

    monkeypatch.setattr("httpx.post", fake_post, raising=True)


def test_a_reported_confidence_is_returned_unchanged(monkeypatch):
    _model_says(
        [
            {
                "name": "Poha",
                "portion_grams": 150,
                "calories": 250,
                "protein_g": 5,
                "carbs_g": 45,
                "fat_g": 6,
                "fiber_g": 3,
                "confidence": 0.42,
            },
            {
                "name": "Chai",
                "portion_grams": 200,
                "calories": 90,
                "protein_g": 3,
                "carbs_g": 12,
                "fat_g": 3,
                "fiber_g": 0,
            },  # the model reported none
        ],
        monkeypatch,
    )

    analysis = food_vision.analyze_food_from_gemini_vision("ZmFrZQ==", api_key="test-key")

    assert analysis.source == "model_estimate"
    assert analysis.foods[0].confidence == 0.42
    assert analysis.foods[1].confidence is None, "a missing confidence must not become a default"
    # 0.42 is the only measured value, so the meal confidence is it, not an average with a default.
    assert analysis.confidence == 0.42


def test_a_confidence_that_is_not_a_probability_is_dropped(monkeypatch):
    _model_says(
        [{"name": "Dal", "portion_grams": 200, "calories": 180, "confidence": 85}],
        monkeypatch,
    )

    analysis = food_vision.analyze_food_from_gemini_vision("ZmFrZQ==", api_key="test-key")

    assert analysis.foods[0].confidence is None
    assert analysis.confidence is None


def test_no_key_means_no_confidence_rather_than_zero():
    analysis = food_vision.analyze_food_from_gemini_vision("ZmFrZQ==", api_key="")

    assert analysis.foods == []
    assert analysis.confidence is None
    assert analysis.source == "none"


def test_the_database_lookup_reports_its_source_and_no_confidence():
    analysis = food_vision.analyze_food_from_description("grilled chicken breast with rice")

    assert analysis.source == "database"
    assert analysis.confidence is None
    assert all(item.confidence is None for item in analysis.foods)


def test_the_photo_endpoint_returns_the_source_alongside_the_confidence(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    analysis = food_vision._compute_totals(
        [
            food_vision.FoodItem(
                name="Poha",
                portion_grams=150,
                calories=250,
                protein_g=5,
                carbs_g=45,
                fat_g=6,
                fiber_g=3,
                confidence=0.42,
            )
        ],
        source="model_estimate",
    )
    monkeypatch.setattr("app.api.v1.endpoints.diet_logging.analyze_food_from_gemini_vision", lambda *a, **k: analysis)

    response = c.post("/api/v1/diet/photo-log", json={"image_base64": "ZmFrZQ==", "meal_type": "lunch"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["confidence"] == pytest.approx(0.42)
    assert body["confidence_source"] == "model_estimate"
    assert body["foods"][0]["confidence"] == pytest.approx(0.42)
