"""
No service invents a number it reports as a measurement.

Twenty-odd services filled in their own inputs with `random`, which is how the
app came to report atrial fibrillation, melanoma suspicion, breathing pauses,
air quality, ER wait times and an employee wellness score that nobody had
measured. Each is fixed; this test is what stops the pattern coming back,
because a fabricated reading is invisible in review — it looks exactly like a
real one.

Generating an identifier is not a measurement, so those uses are listed
explicitly rather than matched by shape.
"""

import ast
import pathlib

import pytest

APP = pathlib.Path(__file__).resolve().parent.parent / "app"
SERVICES = APP / "services"
ENDPOINTS = APP / "api" / "v1" / "endpoints"

# Uses of `random` that produce an id or pick between equivalent phrasings,
# neither of which claims anything about the user. Each entry is one file.
ALLOWED = {
    # Identifiers.
    "ambient_health.py": {"randint"},
    "peer_support.py": {"randint"},
    # Wording and content variety: choosing which tip, recipe or phrasing to
    # show makes no claim about a measurement.
    "ai_coach.py": {"choice"},
    "habit_coach.py": {"choice"},
    "recipe_generator.py": {"choice"},
    "workplace_ergonomics.py": {"choice", "sample"},
    # Labelled synthetic data for exercising the pipeline in development.
    "simulator.py": {"uniform", "randint"},
}

# Functions that produce a number or a verdict rather than choosing wording.
MEASURING = {"randint", "uniform", "random", "gauss", "normalvariate", "betavariate", "expovariate"}


def _random_calls(path: pathlib.Path):
    """Every `random.<fn>` called in the file, with its line number."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:  # pragma: no cover - a broken file fails elsewhere
        return []
    found = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "random"
        ):
            found.append((node.func.attr, node.lineno))
    return found


from scripts.audit_service_state import service_files

ALL_SERVICES = service_files() + sorted(ENDPOINTS.glob("*.py"))


@pytest.mark.parametrize("path", ALL_SERVICES, ids=lambda p: p.name)
def test_no_service_generates_a_measurement(path):
    allowed = ALLOWED.get(path.name, set())
    offenders = [
        f"{path.name}:{line} random.{fn}" for fn, line in _random_calls(path) if fn in MEASURING and fn not in allowed
    ]
    assert offenders == [], (
        "These produce a number that reaches the user as a measurement:\n  "
        + "\n  ".join(offenders)
        + "\n\nDerive it from real input, or report that the input is missing. "
        "If it genuinely picks between equivalent options, add the file to ALLOWED."
    )


def test_the_sweep_actually_covers_the_services():
    """A guard on the guard: an empty file list would make this vacuous."""
    assert len(ALL_SERVICES) > 250


def test_the_allowlist_has_no_stale_entries():
    """An entry left behind after a fix would quietly re-open the hole."""
    stale = []
    for name, allowed in ALLOWED.items():
        path = next((p for p in service_files() if p.name == name), ENDPOINTS / name)
        if not path.exists():
            stale.append(f"{name} (no such file)")
            continue
        used = {fn for fn, _ in _random_calls(path)}
        unused = allowed - used
        if unused:
            stale.append(f"{name} no longer uses {', '.join(sorted(unused))}")
    assert stale == [], "Stale allowlist entries: " + "; ".join(stale)


# ── Constants that read like measurements ───────────────────────────────────
# A hardcoded 0.85 is the same defect as `random.uniform(0.7, 0.95)`, and it is
# harder to see in review because it looks deliberate: food_vision reported
# confidence=0.85 for every item in every photo. A number written into a
# confidence/probability/score field is a claim; this test makes it show up.

SCORE_FIELDS = {"confidence", "probability", "probability_score", "score", "risk_score", "quality_score", "severity"}

# Values that are not a claim about the user, one reason each.
CONSTANT_ALLOWED = {
    # 0 when no sets were completed: the absence of data, not a measurement.
    "auto_scaler.py": {"confidence"},
    # 1.0 for a deterministic safety-screen match, which is certain by construction.
    "chat.py": {"confidence"},
    # Heuristic confidence of a parsed memory (0.5/0.6): a parser's own score,
    # not a reading of the user's body.
    "conversational_memory.py": {"confidence"},
}


def _literal_score_fields(path: pathlib.Path):
    """(field, value, line) for every score-like field given an int/float literal."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:  # pragma: no cover
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if (
                    keyword.arg in SCORE_FIELDS
                    and isinstance(keyword.value, ast.Constant)
                    and isinstance(keyword.value.value, (int, float))
                    and not isinstance(keyword.value.value, bool)
                ):
                    found.append((keyword.arg, keyword.value.value, node.lineno))
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if (
                isinstance(target, ast.Attribute)
                and target.attr in SCORE_FIELDS
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, (int, float))
                and not isinstance(node.value.value, bool)
            ):
                found.append((target.attr, node.value.value, node.lineno))
    return found


@pytest.mark.parametrize("path", ALL_SERVICES, ids=lambda p: p.name)
def test_no_service_writes_a_literal_into_a_score_field(path):
    allowed = CONSTANT_ALLOWED.get(path.name, set())
    offenders = [
        f"{path.name}:{line} {field}={value!r}"
        for field, value, line in _literal_score_fields(path)
        if field not in allowed
    ]
    assert offenders == [], (
        "These report a constant as if it were measured:\n  "
        + "\n  ".join(offenders)
        + "\n\nReport the measurement, or report that it is missing (None). "
        "If the constant is not a claim about the user, add the file and field to CONSTANT_ALLOWED with a reason."
    )


def test_the_constant_allowlist_has_no_stale_entries():
    stale = []
    for name, allowed in CONSTANT_ALLOWED.items():
        path = next((p for p in service_files() if p.name == name), ENDPOINTS / name)
        if not path.exists():
            stale.append(f"{name} (no such file)")
            continue
        used = {field for field, _value, _line in _literal_score_fields(path)}
        unused = allowed - used
        if unused:
            stale.append(f"{name} no longer assigns {', '.join(sorted(unused))} a literal")
    assert stale == [], "Stale allowlist entries: " + "; ".join(stale)
