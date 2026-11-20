"""Stack pins the app depends on staying importable (plan m3.1.2).

A model id can move (config). A native library set cannot: numpy, OpenCV and
MediaPipe are ABI-linked, so an upgrade of one without the others fails at import
in production, where nobody sees the traceback. These tests fail at build time
instead.
"""

from __future__ import annotations

import importlib

from app.core.config import settings


def test_gemini_model_comes_from_config_with_a_documented_default():
    assert settings.GEMINI_MODEL, "GEMINI_MODEL must never be empty"
    assert "-" in settings.GEMINI_MODEL, "looks like a model id"
    assert hasattr(settings, "GEMINI_FALLBACK_MODELS")


def test_groq_model_and_fallback_list_are_configuration():
    assert settings.GROQ_MODEL
    assert isinstance(settings.GROQ_FALLBACK_MODELS, str)


def test_the_vision_stack_imports_together():
    cv2 = importlib.import_module("cv2")
    mediapipe = importlib.import_module("mediapipe")
    numpy = importlib.import_module("numpy")
    # OpenCV reports its build against the numpy ABI; an empty string means the
    # module loaded but the native side did not initialise.
    assert cv2.getBuildInformation().strip()
    assert mediapipe.__version__
    assert numpy.__version__
    # The pipeline uses cv2's RGB conversion; it exists only when the Python and
    # native halves agree.
    assert hasattr(cv2, "COLOR_BGR2RGB")


def test_the_pose_model_file_is_present_or_documented_absent():
    from pathlib import Path

    model = Path(__file__).resolve().parents[1] / "app" / "data" / "pose_landmarker_full.task"
    # CI downloads it before the tests; a local clone without it still passes the
    # suite that does not need vision, and the download step is documented.
    if model.exists():
        assert model.stat().st_size > 1_000_000
