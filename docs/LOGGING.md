# Logging

What a log line contains, what it must never contain, and how to find one.

## Format

One line per event, JSON when `LOG_JSON=1` (production default in `render.yaml`),
plain text otherwise. Fields:

| Field | Always | Example |
|---|---|---|
| `ts` | yes | `2026-10-05T07:14:22.481Z` |
| `level` | yes | `INFO`, `WARNING`, `ERROR` |
| `logger` | yes | `adapfit.decision`, `adapfit.data_quality` |
| `msg` | yes | `decision computed` |
| `request_id` | when in a request | `7f3c2a9e-...` (from `X-Request-ID`, validated) |
| `user` | when known | first 12 chars of a SHA-256 of the user id (`_digest`) |
| `event` | for audited actions | `export_all`, `community_report`, `account_delete` |
| `route`, `status`, `duration_ms` | for request completion | `POST /api/v1/checkin 201 42` |
| `error_type`, `error_code` | on failure | `ValidationError`, `E_DB_TIMEOUT` |

`request_id` also comes back in the response header, so a user can quote it from
the error screen.

## Never in a log

- A health value: heart rate, HRV, sleep hours, weight, glucose, mood score.
  Log the field name and the reason instead — `bpm:out_of_range`, not `bpm=190`.
- A token, password, API key or the body of an auth request.
- A full user id or email. `_digest()` is used for correlation; the audit ledger
  keeps the real id where an operator with database access needs it.
- Free-text a user wrote (chat message, journal, circle post). Length and a
  classification are enough to debug.

The data-quality monitor (`app/core/data_quality.py`) is the one place that sees
values, and its log line carries only field names and reasons.

## Levels

| Level | Use | Paged? |
|---|---|---|
| `DEBUG` | Local diagnosis, off in production | no |
| `INFO` | One line per request completion, startup facts (`LLM_DAILY_CALLS`, migration head) | no |
| `WARNING` | Degraded path taken: fallback model, data-quality issue, rate-limit trip | dashboard only |
| `ERROR` | A request failed for a reason the user did not cause | yes, above 1% of requests |
| `CRITICAL` | Readiness failed, key ring unusable, database unreachable | yes, immediately |

## Correlating a user report

1. Ask for the `X-Request-ID` shown on the error screen (or the time, to the minute).
2. Search the log stream for `request_id`. All lines for that request share it,
   including the exception traceback.
3. The audit ledger has the account-level trail: `GET /api/v1/admin/audit?user_id=…`
   (operator-only) or the `audit` table.

## Retention and size

Production keeps 14 days of application logs in the platform's log store. The
audit ledger is separate and longer-lived: 400 days (`app/core/audit.py`).
Neither is a data store for personal records; both exclude the fields above.

## Adding a log line

```python
logger.info("decision computed", extra={"event": "decision", "decision": name})
```

Rules:

- Include an `event` key for anything that changes state.
- No f-string interpolation of user input into `msg`; pass it as a field so the
  value is quoted and cannot forge a log line.
- Never `logger.exception` with a token in the message; attach the exception and
  keep the message about the operation.
