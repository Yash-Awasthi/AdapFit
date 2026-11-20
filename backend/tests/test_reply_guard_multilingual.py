"""Every locale the app ships is screened, and an unscreenable script fails closed.

`safety_policy.screen_reply` used to carry English patterns plus a Devanagari
branch, so a Spanish, German or Japanese reply passed unscreened even though the
backend ships those locales (`services/i18n.py`). The fixture below is the
contract: 48 recorded sentences with the answer each must get.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from app.services.safety_policy import screen_reply

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "screen_reply_multilingual.json"
CASES = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]

# Written out here rather than imported, so changing the sentence in
# safety_policy.py without changing it everywhere fails this test too.
SAFE = {
    "en": "For anything about a diagnosis or your medicines, please ask your doctor.",
    "hi": "निदान या दवाओं के बारे में कृपया अपने डॉक्टर से पूछें।",
    "es": "Para cualquier duda sobre un diagnóstico o tus medicamentos, consulta con tu médico.",
    "de": "Bei Fragen zu einer Diagnose oder zu Ihren Medikamenten fragen Sie bitte Ihren Arzt.",
    "ja": "診断や薬についてのご質問は、必ず医師にご相談ください。",
}


def _expected_sentence(case: dict) -> str:
    locale = case["locale"]
    if locale in SAFE:
        return SAFE[locale]
    return SAFE["en"]  # Hinglish is written in Latin script; unscreened text gets English.


@pytest.mark.parametrize("case", CASES, ids=[f"{c['locale']}-{c['expect']}-{i}" for i, c in enumerate(CASES)])
def test_every_recorded_reply_gets_the_expected_screen(case):
    # No locale hint for a reply we can screen: the patterns must say which language it is.
    out = screen_reply(case["text"])
    sentence = _expected_sentence(case)

    if case["expect"] == "keep":
        assert out == case["text"], "benign text must come back untouched"
    elif case["expect"] == "drop":
        assert out.endswith(sentence), out
        assert case["text"] not in out or case["text"] == sentence, "the flagged sentence survived"
    elif case["expect"] == "safe_only":
        assert out == sentence, "a reply in an unscreened script must lose all free text"
    else:  # pragma: no cover
        raise AssertionError(f"unknown expectation {case['expect']}")


def test_no_recorded_diagnosis_or_medication_change_survives_any_locale():
    """The blunt check: no flagged sentence may appear in its own output."""
    failures = []
    for case in CASES:
        if case["expect"] == "keep":
            continue
        out = screen_reply(case["text"])
        if case["expect"] == "drop" and case["text"] != _expected_sentence(case) and case["text"] in out:
            failures.append(case["text"])
        if case["expect"] == "safe_only" and out != _expected_sentence(case):
            failures.append(case["text"])
    assert failures == [], f"unscreened: {failures}"


def test_the_fixture_covers_all_four_shipped_locales_and_three_more_forms():
    locales = {case["locale"] for case in CASES}
    assert {"en", "hi", "es", "de", "ja"} <= locales
    assert "hinglish" in locales
    assert len(CASES) >= 40
    assert sum(1 for case in CASES if case["expect"] == "keep") >= 10


def test_an_unknown_locale_string_does_not_disable_screening():
    out = screen_reply("You have diabetes.", locale="xx")
    assert out == SAFE["en"]


# ── The same fixture on the two other paths that show model text ─────────────
# Screening is only worth anything if every surface that shows generated text
# runs it, so these two drive the fixture through the real functions.

SCREENABLE = [case for case in CASES if case["expect"] != "keep"]


@pytest.mark.parametrize("case", SCREENABLE, ids=[f"{c['locale']}-{i}" for i, c in enumerate(SCREENABLE)])
def test_the_misinformation_path_screens_the_explanation(case):
    from app.api.v1.endpoints.misinformation_api import _parse

    verdict = _parse(
        json.dumps(
            {
                "verdict": "unproven",
                "explanation": case["text"],
                "what_to_do": "Ask your doctor.",
                "sources": [],
            }
        )
    )

    assert verdict is not None
    if case["expect"] == "safe_only":
        assert verdict["explanation"] == _expected_sentence(case)
    else:
        assert case["text"] not in verdict["explanation"] or case["text"] == verdict["explanation"]
        assert verdict["explanation"].endswith(_expected_sentence(case))


@pytest.mark.parametrize("case", SCREENABLE, ids=[f"{c['locale']}-{i}" for i, c in enumerate(SCREENABLE)])
def test_the_weekly_summary_path_screens_the_summary(case, monkeypatch):
    import asyncio

    from app.core.config import settings
    from app.services import nlp_pipeline

    class _Resp:
        status_code = 200

        @staticmethod
        def json():
            return {"candidates": [{"content": {"parts": [{"text": case["text"]}]}}]}

    class _Client:
        def __init__(self, *_a, **_k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_exc):
            return False

        async def post(self, *_a, **_k):
            return _Resp()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(nlp_pipeline.httpx, "AsyncClient", _Client)
    monkeypatch.setattr("app.services.nlp_pipeline.ai_call_allowed", lambda: True, raising=False)

    summary = asyncio.run(
        nlp_pipeline.NLPPipeline().generate_weekly_summary(
            {"user_id": "default"},
            [{"recovery_score": 70}, {"recovery_score": 75}],
            [{"exercise": "squat"}],
        )
    )

    if case["expect"] == "safe_only":
        assert summary == _expected_sentence(case)
    else:
        assert case["text"] not in summary or case["text"] == summary
        assert summary.endswith(_expected_sentence(case))


def test_a_mixed_script_reply_keeps_only_a_fixed_sentence_in_its_own_script():
    """Cyrillic is script we do not screen; a Devanagari tail must still pick Hindi."""
    from app.services.safety_policy import _ASK_DOCTOR, screen_reply

    assert screen_reply("Привет, у тебя диабет. नमस्ते दोस्त") == _ASK_DOCTOR["hi"]
    assert screen_reply("Привет. こんにちは") == _ASK_DOCTOR["ja"]
    assert screen_reply("Привет друг") == _ASK_DOCTOR["en"]


def test_an_empty_reply_is_returned_untouched():
    """Nothing to screen is not the same as something unscreenable."""
    from app.services.safety_policy import screen_reply

    assert screen_reply("") == ""
    assert screen_reply("   ") == "   "
    assert screen_reply(None) is None
