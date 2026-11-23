# Performance and load

Budgets the app is held to, and how each one is measured. Numbers measured on the
reference device or against a Postgres instance are marked as such; unmeasured
budgets are budgets, not results.

| Budget | Target | Measured how | Status |
|---|---|---|---|
| Cold start to interactive | < 3 s | CI `mobile-e2e` cold-start step, reference device | measured on emulator only |
| JS bundle | < 7 MB | `npm run bundle:budget` | 6.71 MB after the Expo 58 upgrade |
| `/decision/today` p95 | < 800 ms | `adapfit_http_request_duration_seconds` | 525 ms, local Postgres, 20 users (2026-11-26) |
| Check-in p95 | < 600 ms | same histogram, `docs/SLO.md` | 1030 ms, local Postgres, 20 users: breach on one worker |
| Check-in -> decision (warm cache) | < 250 ms | histogram plus the cache hit path | not measured; the load test writes a new check-in per loop, so every decision is a cache miss |
| 10x peak | publish the breaking point | `scripts/load_test.py` | baseline 32.2 req/s at 20 users, 0 errors; the breaking point still needs a load environment |

## Load test

`scripts/load_test.py` drives the real HTTP API; run it against a scratch
database, never production:

```sh
python -m scripts.load_test http://127.0.0.1:8011 --users 20 --seconds 120
```

It prints p50/p95/p99 per endpoint. Record the run, the commit and the machine in
this file, because a number without its environment is not a measurement.

## Measured 2026-11-26 (local)

- Machine: Windows development machine, one uvicorn worker, Python 3.14.
- Database: PostgreSQL 18.7 at 127.0.0.1:55432, migrations through 017.
- Server env: `RATE_LIMITING_ENABLED=false`, `OPENBLAS_NUM_THREADS=1`.
- Parent commit: `7dead75`.
- Command: `python -m scripts.load_test http://127.0.0.1:8011 --users 20 --seconds 120`.

| Route | n | p50 | p95 | p99 | Errors |
|---|---|---|---|---|---|
| check-in | 957 | 631 ms | 1030 ms | 1381 ms | 0 |
| decision | 957 | 300 ms | 525 ms | 744 ms | 0 |
| generate | 957 | 721 ms | 1105 ms | 1382 ms | 0 |
| complete | 957 | 634 ms | 1067 ms | 1296 ms | 0 |

3,868 requests in 120 s (32.2 req/s), zero errors. `register` and `profile` ran
20 times each and took 3.4-6.4 s: bcrypt and the first write on a single worker,
not a repeat path.

The decision p95 is inside its 800 ms budget. Check-in breaches its 600 ms SLO
at this concurrency: recovery scoring and the write share one worker and one
CPU. Generate and complete stay inside the 4 s per-call budget in
`app/core/ai_budget.py`. These are laptop numbers, not a production capacity
claim; the 10x breaking point remains unmeasured.

## Micro-benchmark

`scripts/benchmark.py` runs each live endpoint 30 times in-process against a
fresh account it registers, so the user-scoped routes measure real 200s. It no
longer times error pages: any non-2xx counts as an error, and the process exits
1 if any remain.

2026-11-26, same machine and database, medians:

| Endpoint | Median | P95 | P99 |
|---|---|---|---|
| health | 15.0 ms | 22.1 ms | 37.0 ms |
| exercises_list | 15.7 ms | 27.0 ms | 33.0 ms |
| exercise_detail | 14.4 ms | 51.6 ms | 56.6 ms |
| recovery_log | 29.8 ms | 59.2 ms | 98.0 ms |
| workout_generate | 38.4 ms | 84.4 ms | 165.3 ms |
| auto_scale | 16.8 ms | 55.4 ms | 109.6 ms |
| intent_classify | 10.6 ms | 12.7 ms | 58.4 ms |
| voice_parse | 18.4 ms | 23.1 ms | 44.2 ms |
| trends_acwr | 13.4 ms | 15.5 ms | 33.5 ms |
| nl_workout_parse | 16.7 ms | 20.2 ms | 21.6 ms |
| meal_plan_targets | 18.7 ms | 33.3 ms | 37.6 ms |
| injury_risk | 19.5 ms | 23.1 ms | 23.2 ms |
| hydration_log | 20.1 ms | 41.3 ms | 96.3 ms |
| routine_warmup | 14.6 ms | 16.6 ms | 16.8 ms |

All 14 endpoints returned zero errors. The script's own aspirational targets
(`recovery_log` < 5 ms, the parse routes < 2 ms) are not met on this machine:
1 of 6 passes. They measure Python plus a local round trip, not a production
budget, so they should be re-based before they gate anything. Two fixtures were
removed with this run because their routes no longer exist:
`/api/v1/templates` and `/api/v1/calendar/week`.

## Known next bottlenecks

1. Check-in is one worker's CPU: recovery scoring plus the row write set the
   1030 ms p95. Scale by worker before tuning the formula.
2. Generate recomputes the plan on every call (1105 ms p95); cache a plan per
   (user, check-in fingerprint) the way the decision already is.
3. Trends reads every workout in the window; pagination (plan m3.3.2) is the
   fix, and the endpoint does not yet paginate.
