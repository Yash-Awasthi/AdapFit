# State: where a service's records live

One path, three calls. A service in `backend/app/services/` either holds no user
records, or it is registered with `app.core.durable` so every write is a row in
`feature_state` and every process reads the same value.

This document is the contract. `docs/STATE-AUDIT.md` is the generated evidence
that every stateful service is on it, and `uv run python -m
scripts.audit_service_state --check` fails the build when a new
`self.<x> = {}` appears without a decision.

## The row

```
feature_state
  namespace TEXT    -- which service, and which dict inside it
  key       TEXT    -- whose record: a user id, or the dict key the service uses
  payload   BYTEA   -- sealed JSON snapshot of the value (app.core.crypto)
  seq       BIGINT  -- bumped on every write; workers follow it
  updated_at TIMESTAMPTZ
PRIMARY KEY (namespace, key)
```

Defined in `backend/supabase/migrations/008_feature_state.sql` (table) and
`015_multi_worker_state.sql` (`seq`, plus the tombstone rule). The local
development and test store is a SQLite file with the same shape
(`_SQLITE_SCHEMA` in `app/core/durable.py`), created under `ADAPFIT_DATA_DIR`.

Three properties a new service inherits for free:

- **Sealed at rest.** The payload is `crypto.seal(json, aad)` with
  `aad = "feature_state/<namespace>/<key>"`, so a row cannot be moved to another
  namespace or key without failing to open. Pickled rows are refused
  (`scripts/migrate_feature_state_json.py` converts the old format).
- **Shared between workers.** Before a request a process applies the rows others
  changed (`sync`); after it, writes every touched row whose content changed
  (`flush`), conditioned on the `seq` it read. A conflicting write is merged
  against the common base and retried.
- **Erasable.** `durable.erase_user(user_id)` deletes the user's own rows and any
  record inside another user's row whose id matches, which is what
  `app.core.privacy` uses for account deletion and export.

## Which call to use

| The state is | Use | Namespace / key |
|---|---|---|
| One instance per caller (the usual case: a service holding *my* logs) | `per_user(ServiceClass)` wrapped in `register(...)` | namespace = the registration string, key = the caller's user id |
| One instance for everyone, holding dicts keyed by user id | `durable.shared("…", instance, state=(...))` | namespace = `"<registration>.<attribute>"`, key = the dict key (normally a user id) |
| One module-level dict, not a class | `durable.durable_dict("namespace")` | namespace = the string you pass, key = the dict key |

`per_user` and `register` live in `app/core/per_user.py`; `shared` and
`durable_dict` in `app/core/durable.py`. Both are applied at the bottom of the
service module, after the class, and both must name the singleton that endpoints
already import, so no endpoint changes.

### Per-user service

```python
from app.core.per_user import per_user, register

class KneeLog:
    def __init__(self):
        self.entries: list[dict] = []

knee_log_service = register("knee_log.knee_log_service", per_user(KneeLog))
```

Every instance attribute that `_encode` can represent is persisted, so a new
`self.x = []` inside `__init__` needs no registration change. What must not be
stored — sockets, locks, clients — is skipped automatically, and anything that
cannot be encoded is left out rather than failing the write.

### Shared service

```python
from app.core.durable import shared

knee_log_service = shared(
    "app.services.knee_log.knee_log_service",
    KneeLog(),
    state=("entries", "notes"),   # attribute names, one row set per attribute
)
```

Only the attributes named in `state` persist; anything else stays process-local
by design. `shared` raises `TypeError` if a named attribute is not a dict, because
a row is keyed by the dict's key.

## Adding a service

1. Write the class with plain dict/list attributes. No persistence code.
2. Register it with one of the calls above, naming the module-level singleton.
3. Run `uv run python -m scripts.audit_service_state`; the new attribute appears
   with its classification, and `docs/STATE-AUDIT.md` is rewritten.
4. Run `uv run python -m scripts.audit_service_state --write-allowlist` and commit
   the allowlist. A digest of the decision, not the value.
5. If the state is genuinely process-local (a live socket, a frame buffer), record
   the reason in `backend/scripts/state_audit_decisions.json` instead of
   registering it. A `must-persist` row means the audit found user data that a
   restart loses.

## What this does not cover

- Cross-process *ordering* guarantees. Two workers editing the same list merge; the
  result is deterministic for appends, not for arbitrary rewrites.
- Background jobs that hold state between runs; those use the same calls but only
  when the job runs inside a request (`CURRENT_USER` is otherwise `__shared__`).
