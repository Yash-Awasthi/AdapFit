# Runbook - Restore drill

**Purpose.** Prove that a dump taken today can be restored into an empty
database and that nothing goes missing, so a real recovery has a measured
duration and a known failure mode instead of a hope. A dump nobody has restored
is not a backup.

**Scope.** `backend/scripts/backup.py`, the Neon project `adapfit-staging`
(project id `divine-sea-53941722`, Postgres 17), and the Backups section of
`docs/DEPLOYMENT.md`. Out of scope: Neon point-in-time restore (the console
button), and the 7-day-old-dump erasure replay, which needs a dump old enough to
have events after it (plan m2.5.4).

**Prerequisites.**

- `DATABASE_URL` set to the direct (non-pooler) string of the branch being
  dumped. Never the pooled one: `pg_dump` needs a session for its transaction.
- `NEON_API_KEY` and `NEON_PROJECT_ID` for the branch calls, kept in the
  environment, never typed into a file or a commit.
- `PG_BIN` pointing at a client directory that has `pg_dump` and `pg_restore`
  (PostgreSQL 18 here against the Postgres 17 server is fine).
- The scratch branch is cheap and disposable: delete it at the end.

## Why the schema is dropped first

A Neon branch is a copy-on-write child of its parent, so a fresh branch already
holds the parent's rows. Restoring into it would prove nothing. The drill drops
and recreates `public` on the scratch branch first, so the restore starts from
zero and the row counts afterwards measure the archive, not the copy.

## Procedure

### 1. Create the scratch branch

```
curl -s -X POST "https://console.neon.tech/api/v2/projects/$NEON_PROJECT_ID/branches" \
  -H "Authorization: Bearer $NEON_API_KEY" -H "content-type: application/json" \
  -d '{"branch":{"parent_id":"<main branch id>","name":"restore-drill-<date>"},"endpoints":[{"type":"read_write"}]}'
```

Record `branch.id` and `connection_uris[0].connection_uri` from the response.
The URI carries the password: keep it in a shell variable, never echo it, never
write it to a tracked file.

### 2. Empty the scratch branch

```
psql "$SCRATCH_URL" -c 'drop schema public cascade; create schema public;'
```

Expected: `DROP SCHEMA`, `CREATE SCHEMA`, then
`select count(*) from information_schema.tables where table_schema = 'public'`
returns `0`. A non-zero count means the restore below would be measuring the
branch copy.

### 3. Dump the source branch (read-only)

```
cd backend
time DATABASE_URL="$SOURCE_URL" PG_BIN="$PG_BIN" python -m scripts.backup dump ../backups
```

Expected: one `adapfit-<stamp>.dump` and one `adapfit-<stamp>.ledger.json` per
run, and the printed dump path. `dump` only reads: `pg_dump --format=custom
--no-owner --no-acl` plus one `SELECT` over `security_audit` for the erasure
ledger.

### 4. Restore into the scratch branch

```
time DATABASE_URL="$SCRATCH_URL" PG_BIN="$PG_BIN" \
  python -m scripts.backup restore ../backups/adapfit-<stamp>.dump
```

Expected: `erasures replayed: {...}` and exit 0. A warning that the live
database is unreadable is normal on the first run against an empty branch - the
script reads erasure events from the target before it restores, and there is no
`security_audit` table there yet.

### 5. Compare the two sides

```
select count(*) from information_schema.tables where table_schema = 'public';
select table_name,
       (xpath('/row/c/text()',
              query_to_xml(format('select count(*) as c from public.%I', table_name), false, true, '')))[1]::text::int
from information_schema.tables
where table_schema = 'public'
order by 1;
```

Expected: the same table count and the same total row count on the source and
the scratch branch. 35 tables and 171 rows on 2026-11-26.

### 6. Delete the scratch branch

```
curl -s -X DELETE "https://console.neon.tech/api/v2/projects/$NEON_PROJECT_ID/branches/$SCRATCH_BRANCH_ID" \
  -H "Authorization: Bearer $NEON_API_KEY"
```

## Measured 2026-11-26

| Step | Result |
|---|---|
| Project | `adapfit-staging` (`divine-sea-53941722`), Postgres 17.12 |
| Parent branch | `main`, `br-sweet-cloud-az2c1rn2` |
| Scratch branch | `br-hidden-term-azeugfyc` (`restore-drill-20261126`), deleted after the drill |
| Source size | 10 MB, 35 public tables, 171 rows |
| Dump | 253,680 bytes in 40 s (`python -m scripts.backup dump`) |
| Restore | exit 0 in 169 s (`python -m scripts.backup restore`) |
| Row counts after restore | 35 tables, 171 rows, 0 mismatches, 0 missing tables |
| Extensions restored | `pgcrypto`, `plpgsql`, `uuid-ossp`, `vector` |
| Erasure replay | `erasures replayed: {}` - the staging ledger holds no erasure events |

169 s for 10 MB is dominated by round trips to Singapore, not by data volume.
Treat it as a floor: divide by the current size only with a second measurement.

## Defect the drill found and the fix

The first attempt failed with:

```
pg_restore: error: could not execute query: ERROR:  permission denied to change default privileges
Command was: ALTER DEFAULT PRIVILEGES FOR ROLE cloud_admin IN SCHEMA public GRANT ALL ON SEQUENCES TO neon_superuser WITH GRANT OPTION;
```

The archive carried the source cluster's default privileges, and a Neon branch
refuses to re-grant them for the platform roles. `pg_dump` now passes
`--no-acl`: the target cluster creates its own privileges, and a restore no
longer depends on the source cluster's internal role names. With that flag the
same archive restored clean.

## What this drill does not prove

- **Point-in-time restore.** Neon's own history is the tool for "the table was
  truncated an hour ago"; this drill covers the dump path only.
- **Erasure replay against an old dump.** `erasures replayed: {}` is honest but
  empty. The replay logic is covered by `backend/tests/test_backup_ledger.py`;
  a live proof needs a dump older than an erasure event (plan m2.5.4, parked).
- **A restore into the production branch.** The drill never writes to `main`.

## Failure table

| Signal | Meaning | First action |
|---|---|---|
| `permission denied to change default privileges` | the archive carries another cluster's ACLs | confirm `--no-acl` is in `dump()` |
| `relation "security_audit" does not exist` before the restore | expected on an empty target | none; continue |
| restore exits non-zero on `CREATE EXTENSION` | the branch does not carry the parent's extensions | install the extension on the branch, then rerun |
| table count differs | the dump was taken from the wrong branch, or the restore was not from empty | check step 2 returned 0, then re-dump |
| row counts differ on `feature_state` only | sealed payloads decoded by a different key ring | compare `DATA_ENCRYPTION_KEYS` on both sides |

## Cadence

Monthly, by hand until a scheduler owns it. The commands above are the whole
procedure; steps 1 and 6 are the only ones that touch the Neon API.
