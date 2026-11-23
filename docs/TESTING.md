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
rewrites one module in place per mutant and restores it in a `finally` block.

Measured 2026-11-26, after the targets were pointed at the implementation instead
of the re-export shims (`app/services/ai/safety_policy.py`,
`app/services/fitness/daily_decision.py`):

| Module | Mutants | Last run | Killed | Survivors |
|---|---|---|---|---|
| `core/crypto.py` | 44 | 2026-11-24 | 100% | 0 |
| `core/rate_limiter.py` | 140 | 2026-11-24 (129 then) | 94.6% | 7 |
| `services/ai/safety_policy.py` | 195 | 2026-11-26 | 94.4% | 11 |
| `services/fitness/daily_decision.py` | 208 | never since the move (141 then, 59.6%) | not measured | not measured |

The 2026-11-26 `safety_policy` run after the fixes below:
`184/195 killed (94.4%) in 3169.9s`, exit 0. All 11 survivors are the 11
`safety_policy` `accepted_equivalent` entries in
`backend/scripts/mutation_targets.json`: nine locale tags, where a blank tag falls
through to script detection and answers the same language, and two Devanagari range
ends that only add unassigned or non-letter code points. None are unexplained.

The previous run was `178/196 killed (90.8%)` with exit 1 and seven survivors.
Six were test gaps, now killed by six tests in `backend/tests/test_safety_policy.py`:
`263:18` and `263:21`, the `_DISEASE_EN[1:-1]` slice in the "it is <disease>"
branch; `266:40` and `271:22`, trailing `\b` in the diagnosis and medication
patterns; `339:33` and `339:42`, the `|` join and the leading `\b` of
`_EMERGENCY_CLAIM_RE`. The seventh, `339:54`, was a pattern bug, not a missing
test: `_EMERGENCY_CLAIM_RE` put a trailing `\b` after every red flag, but the list
is written as prefixes (`suicid`, `anaphyla`, `convuls`), so those three could
never match "suicidal", "anaphylaxis" or "convulsions". The trailing boundary is
gone and the leading one stays; the mutant site went with it, which is why the
module is 195 mutants, not 196.

This is why the gate was silently green until now: both safety targets pointed at
re-export shims, which parse to zero mutants and scored `0/0 killed (100.0%)`. A
target with no mutation sites is now a failure, and both targets name the real
module.

`daily_decision` keeps no 100% floor: its surviving mutations change weights and
thresholds inside ranges the property tests bound rather than pin, so the number is
recorded, not gated.

Running it rewrites the module under test; check `git status` afterwards and
`git checkout --` it if a run was interrupted.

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
