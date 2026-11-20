# Testing

What runs, where, and what a green board does not cover.

## Commands

| Layer | Command | Where it runs |
|---|---|---|
| Backend unit + API | `cd backend && uv run pytest tests -q` | every push and PR |
| Backend coverage | the same command with `--cov=app --cov-branch --cov-report=json:coverage-summary.json`, then `uv run python -m scripts.coverage_gate coverage-summary.json` | CI |
| Lint | `uv run ruff check app scripts tests`, `uv run python -m scripts.typecheck` | CI |
| Durable-state audit | `uv run python -m scripts.audit_service_state --check` | CI |
| Mobile static | `cd mobile && npm run verify` | CI |
| Mobile bundle budget | `npm run bundle:budget` | CI |
| Mobile on a device | `mobile/e2e/run.sh` (Maestro, three flows + screenshots) | CI `mobile-e2e` job on master, or a PR labelled `e2e` |
| Image | `docker build --pull`, Trivy, licence scan, cv2/MediaPipe smoke test | CI |

## Coverage

Measured 2026-11-24 with `pytest --cov=app --cov-branch`: **61.78%** total,
recorded floor **60.3** (`backend/scripts/coverage_floor.json`). The four modules
whose failure mode is a wrong safety answer are at **100% branch** and their
floors are 100: `safety_policy.py`, `daily_decision.py`, `core/crypto.py`,
`core/rate_limiter.py`. A PR that lowers any of these fails the gate; raising one
is a one-line change in the same file.

The rest of the codebase is at 60% because most endpoints are thin wrappers over
in-memory stores; the plan's later waves add tests where behaviour lives, not
coverage for its own sake.

## Mutation score (plan m2.2.2)

`backend/scripts/mutate.py` (mutmut's engine, run on Windows through this wrapper)
on 2026-11-24:

| Module | Mutants | Killed | Survivors |
|---|---|---|---|
| `core/crypto.py` | 44 | 100% | 0 |
| `core/rate_limiter.py` | 129 | 94.6% | 7 |
| `services/safety_policy.py` | 154 | 92.2% | 12 |
| `services/daily_decision.py` | 141 | 59.6% | 57 |

Survivors are either listed in `backend/scripts/mutation_targets.json` as
`accepted_equivalent` (the mutant changes nothing observable, with the reason) or
are the reason `daily_decision` has no 100% floor: the remaining mutations change
weights and thresholds inside ranges the property tests only bound, not pin. The
safety module's score is the number that matters; every survivor there is a
comparison the tests do not reach, not an untested branch that ships unreviewed.

Running it writes a mutated file into `backend/app/services/`; always
`git checkout -- backend/app/services` afterwards and check `git status` before
trusting a test failure.

## Maestro pass rate and quarantine (plan m2.3.2)

The three flows are stable by construction: they target `testID`s (`today-check-in`,
`checkin-submit`, `workout-start`, `set-complete`, `workout-finish`,
`feedback-submit`, `sign-out`) instead of on-screen text, and they wait with
`extendedWaitUntil` rather than sleeping. There are no fixed sleeps to replace.

Pass rate is read from the `mobile-e2e` job history (each run is one sample). A
flow that fails twice in a row for a reason that is not the product gets an entry
here with the workflow run link, is skipped in `e2e/run.sh`, and is only re-enabled
by the PR that fixes it:

| Flow | Quarantined since | Reason | Defect |
|---|---|---|---|
| — | — | none | — |

## What is not covered

- Camera heart rate, form checker, GPS, voice log and Health Connect deletion need
  a phone and a body; the procedures and pass marks are in `docs/DEVICE-WALKS.md`.
- Family/community permissions need two accounts; the API tests cover the denial
  branches, not the two-device experience.
- No load test at production scale; `docs/PERF.md` records what was measured.
