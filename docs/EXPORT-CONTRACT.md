# Export contract

The portability export is a promise: a user can take their data and another tool
can read it without this repository. That promise needs a version and a shape.

## Endpoints

| Endpoint | Body | Use |
|---|---|---|
| `GET /api/v1/export/formats` | `{"formats": ["csv","json"], "data_types": [...]}` | What can be exported |
| `GET /api/v1/export/{data_type}?format=json` | Envelope with one key | One record type |
| `GET /api/v1/export/{data_type}?format=csv` | CSV, one row per record | Spreadsheet |
| `GET /api/v1/export/all` | Envelope with every source | Portability request (DPDP) |

## Envelope

```json
{
  "export_date": "2026-10-05T07:14:22.481+00:00",
  "app": "AdapFit",
  "format_version": "3",
  "user_id": "<uuid>",
  "data": { "<data_type>": [ ... ] }
}
```

Rules that hold for every version:

- `format_version` is a string and changes only when a consumer would need to
  change code to keep reading.
- `data` is an object keyed by data type; each value is an array of records.
- Every record has a stable field name; a renamed field is a version bump.
- Timestamps are ISO 8601 with an offset; unix timestamps appear only inside
  service payloads that already used them.
- The export contains no computed score without the inputs behind it: a recovery
  score is stored with the sleep/HRV/soreness values that produced it.

## Data types (v3)

| Key | Contains |
|---|---|
| `workouts` | Completed sessions with exercises, sets, RPE |
| `recovery` | Daily check-ins and recovery scores |
| `nutrition` | Meals with macros |
| `body` | Weight, body fat, circumferences |
| `sleep` | Nights, with stages where a wearable measured them |
| `vaccinations` | Doses the user entered, with lot numbers |
| `profile`, `baseline` | Account profile and the personal baseline |
| `coach_memory` | Conversation memory kept for the coach |
| `feature_data` | Per-user service state (see `docs/STATE-AUDIT.md`) |
| `shared_feature_data` | The user's rows inside shared services (circles, family) |
| `account` | Identity record, minus password hash |
| `privacy` | Consent history and the erasure ledger entries about this account |

## What is deliberately excluded

- Password hashes and refresh tokens. An export is not a credential dump.
- Other people's data. A circle post the user can read is not theirs to export;
  `shared_feature_data` carries only rows the user authored.
- Model prompts and provider responses beyond what the user saw.

## Verified here

```
pytest backend/tests/test_vaccination_records.py::test_records_appear_in_the_portability_export
→ 1 passed   (the new source appears in /formats and in the JSON export)
```

A consumer reading v3 should treat an unknown key inside `data` as extra
information, not an error — new sources are added inside a version.
