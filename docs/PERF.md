# Performance and load

Budgets the app is held to, and how each one is measured. Numbers measured on the
reference device or against a Postgres instance are marked as such; unmeasured
budgets are budgets, not results.

| Budget | Target | Measured how | Status |
|---|---|---|---|
| Cold start to interactive | < 3 s | CI `mobile-e2e` cold-start step, reference device | measured on emulator only |
| JS bundle | < 7 MB | `npm run bundle:budget` | 6.71 MB after the Expo 58 upgrade |
| `/decision/today` p95 | < 800 ms | `adapfit_http_request_duration_seconds` | needs Postgres to measure |
| Check-in → decision (warm cache) | < 250 ms | histogram plus the cache hit path | needs Postgres |
| 10x peak | publish the breaking point | `scripts/load_test.py` | needs a load environment |

## Load test

`scripts/load_test.py` drives the real HTTP API; run it against a scratch
database, never production:

```sh
python scripts/load_test.py --users 200 --duration 300 --base-url http://127.0.0.1:8000
```

It prints p50/p95/p99 per endpoint and the first endpoint whose p95 breaches the
budget above. Record the run, the commit and the machine in this file, because a
number without its environment is not a measurement.

## Known next bottlenecks

1. Decision computation runs per request on a cache miss; the cache is keyed by
   the check-in fingerprint, so a new check-in is one computation.
2. Trends reads every workout in the window; pagination (see plan m3.3.2) is the
   fix, and the endpoint does not yet paginate.
3. Community feed sorts in Python; at 10x it needs an index on `shared_at`.
