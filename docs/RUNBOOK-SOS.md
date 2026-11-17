# Runbook — Emergency SOS

**Purpose.** Keep the SOS path honest: a user who taps SOS must have exactly one
live alert, every worker must see it, every transition must be provable in the
audit log, and the alert must never stay open after the emergency is over.

**Scope.** `app/services/emergency_sos.py`,
`app/api/v1/endpoints/emergency_api.py`, the `feature_state` rows under namespace
`emergency_sos.emergency_sos_service`, and the audit events listed below. Out of
scope: dialling 112 (the phone does that), and SMS/email delivery, which has no
provider yet (plan Appendix A1).

**Prerequisites.**

- A session against the API, with a Bearer access token for the affected account.
- `backend/` checked out, `uv sync --frozen` done.
- For the state checks: the same `DATABASE_URL` (or `ADAPFIT_DATA_DIR` locally) the
  service uses.
- Read access to the audit log (`GET /api/v1/auth/audit-log` as the account, or as
  an admin for another account).

## Behaviour the runbook assumes

| Fact | Value | Where it is defined |
|---|---|---|
| Alert state | one `SOSAlert` per user, persisted by the per-user proxy | `emergency_sos.py`, `register("emergency_sos.emergency_sos_service", per_user(...))` |
| Statuses | `idle`, `activated`, `confirmed`, `cancelled`, `resolved`, `expired` | `SOSStatus` |
| Stale window | 30 minutes unconfirmed and uncancelled | `EmergencySOSService.STALE_UNCONFIRMED_SECONDS` |
| Per-contact result | `sent`, `failed`, `no_channel` with a detail string | `_contact_outcomes()` |
| Audit events | `sos_activated`, `sos_activation_refused`, `sos_confirmed`, `sos_confirm_refused`, `sos_cancelled`, `sos_cancel_refused` | `emergency_api.py` |

## Procedure

### 1. Confirm the alert exists and which worker can see it

```
curl -s -X POST "$BASE/api/v1/emergency/activate" -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' -d '{}'
```

Expected: `{"activated": true, "alert_id": "sos_…", "contacts_notified": [...], "contact_outcomes": [...]}`.
A second immediate call answers `{"error": "SOS already active", "alert_id": "sos_…", "activated_at": …}`
and logs `sos_activation_refused` — that is the correct answer, not a failure.

### 2. Read the stored row

```
cd backend && uv run python -c "
from app.core import durable
for key, payload, seq in durable._store().fetch_namespace_sync('emergency_sos.emergency_sos_service'):
    print(key, seq, durable._decode(durable._open('emergency_sos.emergency_sos_service', key, payload))['_active_alerts'])
"
```

Expected: one row per affected account, `seq` present, and the user id inside
`_active_alerts`. Two rows for one account is the defect this runbook exists for.

### 3. Confirm from a different worker

Repeat the confirm call reaching another instance (a second `uvicorn` worker, or a
request after a deploy). Expected: `{"confirmed": true, …}` and a `sos_confirmed`
audit entry. `{"error": "Invalid alert ID"}` on a live alert means the row was not
persisted or was read under a different user key — stop and go to Escalation.

### 4. Close an abandoned alert

Nothing to do by hand: the next `POST /api/v1/emergency/activate` after the stale
window expires the old alert (`status: "expired"`, recorded in history,
`expired_previous_alert` in the response) and creates a new one. If an alert looks
live in the app but `/api/v1/emergency/history` shows it `expired`, the client is
showing a cached screen; the server is right.

### 5. Cancel at the end of a test or a drill

```
curl -s -X POST "$BASE/api/v1/emergency/cancel/$ALERT_ID" -H "Authorization: Bearer $TOKEN"
```

Expected: `{"cancelled": true}` plus a `sos_cancelled` audit entry, and the id
appears in `/api/v1/emergency/history` with status `cancelled`.

## Verification after any change to this path

```
cd backend && uv run python -m pytest tests/test_sos_cross_worker.py -q -p no:warnings
```

Expected: `5 passed`. The five cases are: activate in one process and confirm in
another with one stored row and one audit entry; a second activation refused with
the live id; a stale alert expired instead of blocking; per-contact outcomes
recorded; two accounts keeping their own alerts.

## Rollback

Revert the commit that changed this path (`git revert <sha>`). State is forward
compatible: `SOSAlert` gains fields with defaults, so rows written before the
revert still load, and an `expired` status only appears in history, not in a live
alert. No SQL rollback is needed; `feature_state` is a key/value table.

## Escalation

| Signal | Meaning | First action |
|---|---|---|
| Confirm returns `Invalid alert ID` for a live alert | the row is missing or keyed differently | check step 2, then the `feature_state` namespace in the definition table |
| More than one row for one account | a second service instance is writing the namespace | stop the deploy, read `docs/STATE.md`, and check for a duplicate `register(...)` |
| `contact_outcomes` shows `no_channel` while a provider is configured | the fan-out is not wired to the provider | check `_contact_outcomes()` — it is the single place that assigns a channel |
| No `sos_*` audit entry for a transition | the endpoint is bypassing `audit.record` | treat as a security defect; the entry is the record that help was requested |
