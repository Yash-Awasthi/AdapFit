# 0001 — Postgres on Neon as the only database

## Context

The data is relational (accounts, check-ins, workouts, permissions) and some
queries are vector searches over exercise text. A second datastore would double
the backup, restore and erasure stories for a one-person operations team.

## Decision

Postgres is the only durable store. Neon hosts it; `pgvector` lives in the same
database. In-process state is either a cache with a documented TTL or a durable
dict flushed by `app/core/durable.py` — never a second database.

## Consequences

- Erasure is one `DELETE` cascade plus the ledger, not a cross-store sweep.
- Vector search shares the connection pool and the backup with everything else.
- A Neon outage is a full outage; the client caches the last read locally.
- Migrations are plain SQL in `backend/supabase/migrations/`, checked by
  `scripts.migrate` and asserted by the readiness probe.

## Revisit if

- A workload needs more than one primary's write throughput.
- The vector index outgrows the instance size that the product can pay for.
