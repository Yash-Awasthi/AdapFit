"""The state-audit gate: a new `self.<x> = {}` in a service must be a decision, not an accident.

`docs/STATE-AUDIT.md` is generated, so this file proves three things: the tree
matches the recorded allowlist, the committed document is the one the scanner
produces, and a newly added piece of process-only state fails the gate.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import audit_service_state as audit

NEW_SERVICE = """
class WidgetStore:
    def __init__(self):
        self.widgets: dict[str, dict] = {}

    def add(self, user_id: str, widget: dict) -> None:
        self.widgets[user_id] = widget
"""


def test_allowlist_matches_tree():
    report = audit.scan()
    assert audit.check(report) == 0


def test_committed_document_is_the_generated_one():
    generated = audit.render_markdown(audit.scan())
    committed = audit.DOC.read_text(encoding="utf-8")
    assert generated == committed, "docs/STATE-AUDIT.md is stale: run `uv run python -m scripts.audit_service_state`"


@pytest.fixture()
def synthetic_tree(tmp_path: Path) -> tuple[Path, Path]:
    services = tmp_path / "services"
    endpoints = tmp_path / "endpoints"
    services.mkdir()
    endpoints.mkdir()
    (services / "widget_store.py").write_text(NEW_SERVICE, encoding="utf-8")
    return services, endpoints


def test_new_stateful_attribute_fails_the_gate(synthetic_tree, capsys):
    services, endpoints = synthetic_tree
    report = audit.scan(services_dir=services, endpoints_dir=endpoints)
    assert "widget_store" in report
    assert audit.check(report) == 1
    captured = capsys.readouterr()
    assert "new service widget_store.py: widgets" in captured.err


def test_unregistered_state_is_classified_must_persist(synthetic_tree):
    services, endpoints = synthetic_tree
    report = audit.scan(services_dir=services, endpoints_dir=endpoints)
    classification = {
        attr.name: state.classification(attr) for state in report.values() for attr in state.attrs.values()
    }
    assert classification["widgets"] == "must-persist"


def test_no_service_ships_process_only_user_state():
    """The invariant behind M1.1: no attribute a restart would lose is left unregistered.

    `--check` allows a recorded `must-persist` row; this test does not. A record
    that only one worker knows about is the defect, so it must never be merged.
    """
    offenders = [
        f"{module}.py: {name} (endpoints: {', '.join(state.endpoints) or 'none'})"
        for module, state in audit.scan().items()
        for name, classification, _personal in state.rows()
        if classification == "must-persist"
    ]
    assert offenders == [], (
        "unregistered user state — register it with per_user/shared or record why in state_audit_decisions.json: "
        + "; ".join(offenders)
    )


def test_recorded_decisions_still_resolve():
    report = audit.scan()
    live = {f"{module}.{name}" for module, state in report.items() for name in state.attrs}
    stale = sorted(key for key in audit.load_decisions() if key not in live)
    assert stale == [], f"state_audit_decisions.json names attributes that no longer exist: {stale}"
