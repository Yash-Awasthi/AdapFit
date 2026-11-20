# Read-only analytics replica

**Status:** every dashboard query is served by the primary today, which is why
this is written down as a required change rather than a nice-to-have.

## Why

A dashboard that scans `health_data` on the primary competes with the app for the
same connection pool. The 10x load test (see `docs/PERF.md`) is where this stops
being theoretical.

## Design

| Piece | Choice |
|---|---|
| Replica | Neon read replica of the primary branch |
| Connection | `ANALYTICS_DATABASE_URL`, separate role with `SELECT` only |
| Access | analytics code path only; the API never writes through it |
| Refresh | Neon's replication lag (seconds); dashboards state "as of" time |
| Failure | replica unreachable → dashboard shows stale badge, never falls back to primary |

## Rules

- The analytics role has no `INSERT`, `UPDATE` or `DELETE` grant; this is checked
  by the role's `pg_roles` config and recorded here.
- Any dashboard that needs a number the replica cannot compute is a schema
  question, not a reason to read the primary.
- Demo accounts (`demo-*` and flagged accounts) are excluded in SQL, not in the
  dashboard tool.

## Verification (when the replica exists)

```sh
psql "$ANALYTICS_DATABASE_URL" -c "select current_user, pg_is_in_recovery();"
# expect: analytics_ro | t
```
