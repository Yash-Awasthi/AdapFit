# Retention

Every table that holds user content has an age. One job enforces the list; a
table missing from it is a bug, not a default.

## Policy

| Table / store | What it holds | Age | Enforced by |
|---|---|---|---|
| `peer_support.messages` | Circle posts | 180 days | `app/core/retention.py` → `enforce_all()` |
| `peer_support.reports` | Moderation reports | 365 days | same |
| audit ledger | Who did what, when | 400 days | `app/core/audit.py` → `purge_expired()` |
| `rate_limit_buckets` | Token buckets per caller | 1 hour idle | `app/core/rate_limiter.py` prune |
| `decision_cache` | Today's decision per check-in fingerprint | in-process, 512 entries | `app/core/decision_cache.py` |
| Account data | Everything held for the account | until erasure request + 7-day grace | `app/core/privacy.py` |
| Backups | Neon point-in-time + dump ledger | 7 days | `docs/RUNBOOK-RESTORE.md` |

The two peer-support rows and the audit window are the only ones that delete
content automatically. Everything else is either ephemeral or removed with the
account — deleting a user's health history on a timer is a product decision that
has not been made, and pretending otherwise in code would be worse than the gap.

## The job

`app/main.py` runs one loop every 60 seconds:

```
privacy.run_due_deletions()   # accounts past their grace period
durable.flush()               # persist what changed
audit.purge_expired()         # 400-day window
retention.enforce_all()       # per-table policy above
```

A failure in any step is logged and the loop continues; it never dies on one bad
row.

## How a new table gets an age

1. Add a `Retention(days=…, timestamp=…, clock=…)` entry to `POLICY` in
   `app/core/retention.py`.
2. Call `enforce(<store>, "<table>")` from `enforce_all`.
3. Add a case to `backend/tests/test_retention_policy.py`: one expired row, one
   fresh row, one row with no timestamp (kept).

`expired_ids` raises `KeyError` for an unknown table, so step 1 cannot be
skipped silently.

## What "no timestamp" means

A record that cannot be dated is kept. Deleting it would turn "we cannot read
this row" into data loss. The test pins that behaviour.

## Verified here

```
pytest backend/tests/test_retention_policy.py -q   → 6 passed
```

Database-side enforcement for tables this service does not own (anything added
outside `app/services`) is **not** covered by the job; those need a migration with
a `DELETE ... WHERE created_at < now() - interval` and a scheduled statement, and
none are declared today.
