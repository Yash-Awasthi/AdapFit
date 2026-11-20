"""Every table that carries a user id has a defined erasure path (plan m2.6.1).

The plan asks for a test that writes a row in every table, runs erasure and counts
zero. That needs a live Postgres; the suite runs without one, so this is the part
that can be proved here and the part that drifts: an enumeration of the schema
itself. It fails when a migration adds a `user_id` table that nobody classified,
which is exactly the mistake that leaves rows behind after an erasure.

The two non-cascade cases are named, with their reason:

* `security_audit.user_id` is TEXT on purpose (009's comment: the record of an
  erasure must outlive the account). Rows are purged by `audit.purge_expired()`
  after the documented retention window.
* Anything else must reach `users` through `ON DELETE CASCADE`, or the in-memory
  store's `erase_user` must name it.
"""

import re
from pathlib import Path

import pytest

MIGRATIONS = Path(__file__).resolve().parent.parent / "supabase" / "migrations"

# table -> why its rows do not survive an erasure
ERASURE_PATH = {
    "user_baselines": "fk_cascade",
    "daily_recovery_logs": "fk_cascade",
    "workouts": "fk_cascade",
    "hydration_logs": "fk_cascade",
    "meal_plans": "fk_cascade",
    "sleep_logs": "fk_cascade",
    "body_composition_logs": "fk_cascade",
    "goals": "fk_cascade",
    "achievements": "fk_cascade",
    "workout_shares": "fk_cascade",
    "workout_share_likes": "fk_cascade",
    "workout_share_comments": "fk_cascade",
    "challenge_participants": "fk_cascade",
    "chat_sessions": "fk_cascade",
    "chat_messages": "fk_cascade",
    "training_schedule": "fk_cascade",
    "notification_preferences": "fk_cascade",
    "user_preferences": "fk_cascade",
    "prediction_feedback": "fk_cascade",
    "workout_templates": "fk_cascade",
    "workout_logs": "fk_cascade",
    "workload_history": "fk_cascade",
    "agent_memory": "fk_cascade",
    "diet_plans": "fk_cascade",
    "user_sessions": "fk_cascade",
    "rotated_refresh_tokens": "fk_cascade",
    "security_audit": "retained_erasure_trail",
}


def _tables_with_user_id() -> dict[str, str]:
    """table -> the last user_id line that defines it, newest migration wins."""
    found: dict[str, str] = {}
    for migration in sorted(MIGRATIONS.glob("*.sql")):
        text = migration.read_text(encoding="utf-8")
        for match in re.finditer(r"CREATE TABLE(?:\s+IF NOT EXISTS)?\s+([a-z_]+)\s*\((.*?)\n\);", text, re.S | re.I):
            name, body = match.group(1), match.group(2)
            for line in body.splitlines():
                if re.search(r"\buser_id\b", line):
                    found[name] = line.strip()
                    break
        # A later migration may re-point the foreign key. One ALTER statement at a
        # time: a greedy match across statements invents a user_id for the wrong table.
        for match in re.finditer(r"ALTER TABLE\s+([a-z_]+)\s+(.*?);", text, re.S | re.I):
            body = match.group(2)
            if "user_id" in body.lower() and "ON DELETE" in body.upper():
                found[match.group(1)] = " ".join(body.split())[:160]
    return found


def test_every_table_with_a_user_id_has_a_defined_erasure_path():
    tables = _tables_with_user_id()
    assert tables, "the migration scan found no tables; the parser or the directory moved"
    unclassified = sorted(set(tables) - set(ERASURE_PATH))
    assert not unclassified, (
        "new table(s) carry a user id with no erasure classification: "
        + ", ".join(unclassified)
        + ". Add the table to ERASURE_PATH with fk_cascade, or wire its deletion and justify it here."
    )
    stale = sorted(set(ERASURE_PATH) - set(tables))
    assert not stale, f"ERASURE_PATH names tables that no longer exist: {', '.join(stale)}"


@pytest.mark.parametrize("table", [t for t, path in ERASURE_PATH.items() if path == "fk_cascade"])
def test_each_cascade_table_really_declares_on_delete_cascade(table):
    definition = _tables_with_user_id()[table]
    assert re.search(r"ON DELETE CASCADE", definition, re.I), (
        f"{table}.user_id does not cascade: {definition}. Erasure would leave this row behind."
    )


def test_the_audit_trail_is_retained_by_design_and_has_a_purge():
    definition = _tables_with_user_id()["security_audit"]
    assert "REFERENCES" not in definition.upper(), "the audit trail must outlive the account row"
    from app.core import audit

    assert hasattr(audit, "purge_expired"), "a retained table needs a purge job"
