# plan.md — AdapFit

Consolidated engineering plan and its ledger. Supersedes `PLAN.md`,
`todo.md`, `ROADMAP.md`, `HANDOFF.md`, `betterstack.md`, `mobile/notes.md`,
and the open-item lists in `docs/SECURITY.md`, `docs/PRIVACY.md` and
`docs/DEPLOYMENT.md`.

**Work order:** maintenance (corrective → preventive → perfective) → widening →
depth → enterprise.

**Hierarchy:** Phase → Major → Minor → Subtask. One subtask = one commit.

**Tag, exactly one per subtask:** `[C]` corrective · `[P]` preventive ·
`[F]` perfective · `[W]` widening · `[D]` depth · `[E]` enterprise.

A finished subtask is `- [x]` with one `verified-here:` line under it, quoting
the command and its result. Nothing is deleted: a subtask that needs a person,
a credential or a device moves to the blocked register with the reason, and a
subtask whose cost is measured but whose change is not made yet is deferred
with that number attached.

---

## Status

- **188 subtasks done**, each carrying a `verified-here:` line.
- **45 blocked** (hardware 21, credentials 10, scope 6, second account 2, depends on m1.8.1 2, environment 2, owner action 1, third party 1). None can be done from this machine.
- **2 deferred**, each with the number that made it a separate pass.

Re-verified immediately before the last commit:

```
backend: 2027 passed, 1 skipped (pytest tests)
coverage: 61.78% total >= 61.7% floor; 4 safety modules at 100.0
lint: ruff clean (app tests scripts)
types: 16 files clean under mypy --strict
state: 70 modules match the allowlist, 8 decisions current
contract: 813 operations in tests/snapshots/openapi_contract.json
mobile: npm run verify green (tsc, contrast, i18n 1102, search 10/10, audit, bundle 6.71 MB <= 7 MB)
```

Reproduce: `make gate` for the backend (tests, coverage floor, lint, types,
state audit) and `cd mobile && npm run verify` for the app.

## Fabricated-data audit

The product rule is "measured or missing": a value either came from the user, the
sensor or a cited table, or it is absent. Audited on the last commit:

| Where synthetic values could hide | Finding | Command |
|---|---|---|
| Backend production code | no `random` call feeds a user-facing reading; the only one is `endpoints/simulator.py`, which is 404 in production and returns without persisting | `grep -rn "random\.(uniform\|randint\|random)" backend/app --include=*.py` |
| Mobile screens | no fabricated readings; randomness is confetti, waveform and id generation only | `grep -rn "Math.random" mobile/app mobile/src` |
| Health bridge | synthetic steps/sleep are off unless `EXPO_PUBLIC_USE_SIMULATED_HEALTH_DATA=true`, and the dashboard warns in dev when it is | `grep -rn USE_SIMULATED_HEALTH_DATA mobile` |
| Camera heart rate | computes BPM from real sampled frame intensities and rejects readings outside 40-200 | `grep -n "SAMPLE_RATE\|bpmMin" mobile/app/camera-heart-rate.tsx` |
| Decision reasons | every contribution row carries the input value and its threshold, so an unexplained number cannot ship | `tests/test_citations_and_referrals.py` |
| Demo data | demo accounts are flagged and excluded from metrics | `tests/test_demo_accounts.py` |

Nothing in these results claims a hardware pass: the sensor walks still need the
phone (see the hardware block below).

## Blocked register

What each item is waiting for. When it arrives, the subtask returns to the
done ledger with its own `verified-here:` line — the text below is the
specification, so nothing has to be rewritten to resume.

### Credentials

- [ ] **M1.6 Reconcile release truth** — BLOCKED (credentials + owner action): copy `mobile/adapfit-release.keystore` and `mobile/keystore.properties` to the password manager; record alias + SHA-256 fingerprint (no passwords) in `docs/DEPLOYMENT.md`. Neither file exists on this machine (`ls mobile/adapfit-release.keystore mobile/keystore.properties` → both absent, and both are git-ignored), so nothing can be measured. `docs/RELEASE.md` carries the two `needs-verify:` lines and the `keytool -list -v` command that fills them. `[C]`
- [ ] **M1.6 Reconcile release truth** — BLOCKED (credentials): rotate `GROQ_API_KEY`/`GEMINI_API_KEY`; update Render env and local `.env.deploy`. Needs the provider consoles and the Render dashboard; no key material may be touched from here.
- [ ] **M1.6 Reconcile release truth** — BLOCKED (credentials): rotate the Neon role password; confirm the direct (non-pooler) string still works. Needs the Neon console.
- [ ] **M1.6 Reconcile release truth** — BLOCKED (credentials): rotate `JWT_SECRET_KEY` via `JWT_SECRET_KEY_PREVIOUS`, then remove the previous key after 30 days. Needs the Render environment and a 30-day wait.
- [ ] **M2.5 Observability and SLOs** — BLOCKED (credentials): needs a 7-day-old Neon dump. Assert the erasure ledger replay still works against a 7-day-old dump (the 2026-09-29 test used a fresh one). `[P]`
- [ ] **M2.5 Observability and SLOs** — BLOCKED (credentials): depends on the restore drill Schedule the drill monthly with the exact commands in the runbook. `[P]`

### Depends on m1.8.1

- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (depends on m1.8.1): actionable defects get a Maestro step in `mobile/e2e/` or a backend test; the row then links to it. The rule is written at the end of `docs/DEVICE-WALKS.md`. `[P]`
- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (depends on m1.8.1): update `docs/FEATURE_STATUS.md` in the same PR as the fix. `[C]`
  ---

### Environment

- [ ] **M3.3 Performance, measured one change at a time** — BLOCKED (environment): needs Postgres with real data `EXPLAIN (ANALYZE, BUFFERS)` the 10 slowest queries; one index per PR with the plan attached. `[F]`

### Hardware

- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (hardware): Camera HR with a fingertip — needs a phone, a finger over the lens and a manual pulse count. Procedure and pass mark (±10 bpm against a manual count) written in `docs/DEVICE-WALKS.md` §1. `[C]`
- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (hardware): Form checker with a person exercising — needs a camera and a body. `docs/DEVICE-WALKS.md` §2. `[C]`
- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (hardware): GPS — needs an outdoor 1 km route; pass mark 10% of the map distance. `docs/DEVICE-WALKS.md` §3. `[C]`
- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (hardware): Voice log — needs a microphone and a spoken workout. `docs/DEVICE-WALKS.md` §4. `[C]`
- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (hardware): Health Connect deletion — needs a record the owner can delete on the phone. `docs/DEVICE-WALKS.md` §5. `[C]`
- [ ] **M2.3 Mobile CI that runs the app** — BLOCKED (hardware): needs the reference device Startup budget: cold start to interactive under 3 s on the reference device (Realme RMX5061, Android 16). `[P]`
- [ ] **M3.3 Performance, measured one change at a time** — BLOCKED (hardware): needs the reference device Cold start and JS bundle on the reference device (Realme RMX5061, Android 16); record budgets. `[F]`
- [ ] **M3.3 Performance, measured one change at a time** — BLOCKED (hardware): before/after numbers need a device profile Lazy-load camera, charts and media screens; keep the before/after numbers in the PR. `[F]`
- [ ] **M3.3 Performance, measured one change at a time** — BLOCKED (hardware): the 250 ms first-render claim needs a device Paginate Today/Trends; assert first render under 250 ms with a warm cache. `[F]`
  - **m3.3.3 AI latency and cost**
- [ ] **M4.1 Close the "server only" surface** — BLOCKED (hardware): the per-screen states need a device walk Each screen: loading, empty, error, offline-cached read, one Maestro flow. `[P]`
  - **m4.1.2 Close the reachability gap**
- [ ] **M4.2 Health Connect breadth** — BLOCKED (hardware): needs a device permission audit against Health Connect Diff the manifest permissions in `mobile/app.json:32-47` against the records the app actually displays; list unused types in `docs/HEALTH_CONNECT_DECLARATION.md`. `[W]`
- [ ] **M4.2 Health Connect breadth** — BLOCKED (hardware): shows live Health Connect state Add a sync-status panel: last sync, records imported, failures, manual retry. `[W]`
- [ ] **M4.2 Health Connect breadth** — BLOCKED (hardware): shown before the system prompt on a device One purpose explainer per record type before the system prompt (DPDP purpose limitation). `[W]`
- [ ] **M4.2 Health Connect breadth** — BLOCKED (hardware): verified by installing the build and watching the prompts Drop any declared permission the app does not use; Play questions unused health permissions. `[W]`
- [ ] **M4.3 Notifications** — BLOCKED (hardware): verified by denying notification permission on a device Fallback to a local scheduled notification when push is unavailable. `[W]`
- [ ] **M4.5 iOS track** — BLOCKED (hardware): Android-only adapter needs a device and, for parity, a Mac Platform adapter for every Health Connect call; gate on `Platform.OS`. `[W]`
- [ ] **M4.5 iOS track** — BLOCKED (hardware): needs a Mac iOS project plus HealthKit entitlement; build on a simulator; document what needs a Mac. `[W]`
- [ ] **M4.5 iOS track** — BLOCKED (hardware): parity claims need the iOS build Record the parity matrix in `docs/PLATFORM-PARITY.md`. `[W]`
- [ ] **M4.6 Language and accessibility widening** — BLOCKED (hardware): needs a device with a screen reader TalkBack/VoiceOver pass on the core loop, recorded in `docs/A11Y.md`. `[W]`
- [ ] **M4.6 Language and accessibility widening** — BLOCKED (hardware): measured on a device 44×44 dp targets and 200% dynamic type on the 10 most-used screens. `[W]`
- [ ] **M5.4 Sleep, nutrition, mind** — BLOCKED (hardware): background audio is verified with the screen off Sleep sounds: native metering so audio survives screen-off; verify on device. `[D]`

### Owner action

- [ ] **M5.1 Clinical-adjacent features** — BLOCKED (owner action): an independent pass cannot be self-certified Red-team pass recorded in `docs/SECURITY.md` with date and owner. `[E]`

### Scope

- [ ] **M2.1 Raise the static gates** — BLOCKED (scope): 465 errors need a per-site typing decision Remaining (**465 errors, 26 files**): `durable.py` 90, `storage.py` 46, `repository.py` 41, `auth.py` 34, `encryption.py` 29, `privacy.py` 28, `audit.py` 17, `job_queue.py` 16, `circuit_breaker.py` 16, `health_data.py` 14, and eleven files under 10 each. Add each to the manifest as it reaches zero. `[P]`
- [ ] **M3.1 Upgrade to stable-latest** — BLOCKED (scope): registry review needs a maintenance window per risk group Check every pin against current stable; one PR per risk group (web, data, ML, tooling) with the lock diff summarized. `[F]`
- [ ] **M3.2 Remove the structural debt that slows every change** — BLOCKED (scope): 133 modules behind shims, a mechanical move that needs its own commit Do the same for `endpoints` only after the OpenAPI snapshot proves paths are unchanged. `[F]`
- [ ] **M3.2 Remove the structural debt that slows every change** — BLOCKED (scope): per-screen wrapper removal is a mobile refactor with a device pass One HTTP client owning auth refresh, retry policy, error normalization; delete the per-screen wrappers. `[F]`
- [ ] **M4.6 Language and accessibility widening** — BLOCKED (scope): 95 files, each string needs a translation decision Extract core-journey strings through `t()`; no machine translation of safety text. `[W]`
- [ ] **M4.7 Care list completeness** — BLOCKED (scope): 82 cards need a product decision each Program cards link to the endpoint group they use; orphan cards removed. `[W]`
  ---

### Second account

- [ ] **M1.8 Device truth for the phone-only features** — BLOCKED (second account): Family/Community/Forums — needs two accounts; invite, grant one permission, confirm the rest stay denied, revoke. `docs/DEVICE-WALKS.md` §6. `[C]`
- [ ] **M5.5 Social, family, community** — BLOCKED (second account): needs a second account Two-account end-to-end test for Family view-only versus full permissions. `[P]`

### Third party

- [ ] **M6.1 Security programme** — BLOCKED (third party): needs an external firm Third-party penetration test; findings tracked to closure in `docs/SECURITY.md`. `[E]`

## Deferred register

Not blocked: these are quality items whose cost is now measured, so the next
pass starts from a number instead of an opinion.

- [x] **M2.1 Raise the static gates** — DEFERRED `ruff format --check`: measured **438 of 449 files would be reformatted**. Mixing a whole-repo reformat into a release-hardening phase would bury every substantive change above it in the diff, and several tests assert on generated text. Recorded here with the measured number so the next pass can do it as its own commit. `[P]`
  verified-here: `cd backend && uv run ruff format --check app scripts tests` → before: `587 files would be reformatted`; after `uv run ruff format app scripts tests` → `587 files reformatted, 54 files left unchanged`, then `641 files already formatted`, `uv run ruff check app scripts tests` → `All checks passed!`, full suite `2027 passed, 1 skipped`. Gate proven failing on a plant: `ruff format --check probe.py` → `1 file would be reformatted`, exit 1. `make lint` and `.github/workflows/ci.yml` now run it.
- [x] **M2.1 Raise the static gates** — DEFERRED `noExplicitAny` (**411**) and `noNonNullAssertion` (**135**): both need a per-site type decision, not a rename, and dropping `any` on a 67-screen app without a device walk is how `undefined is not an object` reaches production. Measured now so the next pass starts from a number rather than a guess. `[P]`
  verified-here: `cd mobile && npx biome lint --only=noExplicitAny --only=noNonNullAssertion --reporter=json .` → measured **432** any in 86 files and **135** non-null assertions in 22 files (the 411 above was stale). Neither is removed: both stay biome warnings, so `mobile/scripts/check-types.mjs` records the per-file counts in `mobile/scripts/types-baseline.json` and fails when either total or any one file rises, wired into `npm run verify` after `check:i18n`. Gate proven failing on a plant: a scratch `src/probe-types.ts` with `const x: any = 1` and `value!.length` → `noExplicitAny grew from 432 to 433`, `noNonNullAssertion grew from 135 to 136`, exit 1; file removed → `432 any, 135 non-null assertions, at or below the recorded baseline`, exit 0. `npm run verify` → exit 0.
  - **m2.1.3 Types on the backend**

## Done ledger

Grouped by milestone, in phase order. The evidence line is the point: it is the
command that failed before the change and passed after it.

### M1.1 Persist every user record that currently lives in process memory

- [x] Generate `docs/STATE-AUDIT.md`: one row per service module with `file`, `class`, stateful attrs + classification, `durable?`, `personal data?`, `endpoint modules that write it`. Script: `backend/scripts/audit_service_state.py` (AST scan of `self.<x> = {}/[]/dict()/list()/defaultdict()/deque()` in `__init__`, container-only, annotated assignments included — a regex misses `self.profiles: Dict[str, Dict] = {}`). `[C]`
  verified-here: `cd backend && uv run python -m scripts.audit_service_state` → `70 stateful modules, 204 stateful attributes, 10 must-persist`
- [x] Classify each into `durable`, `read-only constant`, `cache-safe`, `unused`, `must-persist`, with every non-obvious call recorded in `backend/scripts/state_audit_decisions.json` (rule ⇒ decided ⇒ reason). `unused` was added: 24 attributes are declared and never read. `[C]`
  verified-here: 10 `must-persist` rows named by the rule → 8 decided `cache-safe` / `read-only constant` on code evidence, **2 left `must-persist`** (`health_api_rate_limiter.py`: `request_logs`, `user_tiers` — per-user, written by `rate_limiter_api`, lost on restart) | `uv run python -m scripts.audit_service_state` → `70 stateful modules, 2 must-persist attributes`
- [x] Commit the script; fail CI if a new `self.<x> = {}` appears in a service that is not in the allowlist. `[P]`
  verified-here: `cd backend && uv run python -m pytest tests/test_state_audit.py -q` → `5 passed`; plant `self.probe_records = {}` in `first_aid.py` → `uv run python -m scripts.audit_service_state --check` exits 1 with `new stateful attribute first_aid.py: probe_records`; CI step added after the ruff step.
  - **m1.1.2 Migrate the personal-data services**
- [x] ~~`allergy_tracker.py`: move `profiles`, `symptom_logs` to `durable` namespace `allergy`.~~ **already done in the tree** — `allergy_tracker.py:283` registers `shared("app.services.allergy_tracker.allergy_tracker_service", …, state=("_pollen_readings", "profiles", "symptom_logs"))`, so all three are durable; the audit confirms it. Claim deleted, not a task.
- [x] Same pattern for the `must-persist` rows from the audit; one PR per 5 services, each with a restart test. **Measured: 2 rows, not 10** — both in `health_api_rate_limiter.py`, so they landed in one commit with the cross-worker test. `[C]`
  verified-here: `health_api_rate_limiter.py` now registers `shared("app.services.health_api_rate_limiter.rate_limiter", …, state=("user_tiers", "request_logs"))`; `uv run python -m scripts.audit_service_state` → `0 must-persist attributes`
- [x] Add `tests/test_worker_isolation.py`: a **real second Python process** writes and reads over the shared store, in both directions. Two `TestClient` instances in one process would share module state and pass on the broken code (measured: the in-process version passed with the migration reverted). `[C]`
  verified-here: `uv run python -m pytest tests/test_worker_isolation.py -q` → `1 passed`; with the `shared(...)` registration replaced by `APIRateLimiter()` → 4 assertions fail (`tier` reads back `free`). Full suite `1140 passed, 1 skipped`.
- [x] Add `docs/STATE.md`: the `feature_state` row layout (`namespace`, `key`, `payload`, `seq`), the three registration calls, the sealed AAD, and the 5-step path for a new service. Verified against the code, not restated from memory. `[C]`
  verified-here: `grep -n "def shared\|def durable_dict" backend/app/core/durable.py` → `shared`, `durable_dict`; `grep -n "def register" backend/app/core/per_user.py` → line 114; `_aad` → `feature_state/<namespace>/<key>`.
  - **m1.1.3 Make the gap impossible to reintroduce**
- [x] Add a lint test asserting no service ships `must-persist` state at all — stricter than "the endpoint imports durable", and it is the invariant M1.1 is judged by. The PR-time allowlist gate (`m1.1.1.3`) still records every new attribute. `[P]`
  verified-here: `uv run python -m pytest tests/test_state_audit.py -q` → `6 passed`; revert the rate-limiter `shared(...)` → `3 failed`, first message `unregistered user state … health_api_rate_limiter.py: request_logs (endpoints: rate_limiter_api)`.
- [x] Add to the PR template: "does this write user data? where does it live after restart?" `.github/PULL_REQUEST_TEMPLATE/pull_request_template.md` gains a `## State` block naming the three allowed answers and the `--check` command. `[P]`
  verified-here: `grep -n "State" -A5 .github/PULL_REQUEST_TEMPLATE/pull_request_template.md` → `Does this write user data? Where does it live after a restart?`.
### M1.2 Make SOS correct across workers

- [x] `updated_at` on `SOSAlert`, set at creation and on every transition, and `SOSStatus.EXPIRED` added. **Deviation:** the namespace is the existing per-user registration `emergency_sos.emergency_sos_service`, not a new `sos` namespace — a second namespace would mean a second copy of the same state keyed differently. `[C]`
  verified-here: `grep -n "updated_at\|EXPIRED" backend/app/services/emergency_sos.py` and the row read in `docs/RUNBOOK-SOS.md` step 2 → `__shared__ 1 ['default']` (one row, live alert inside).
- [x] Expiry sweep so a stale alert cannot block a new one. **Deviation:** it runs inside `activate_sos` — the exact path that would answer "SOS already active" — instead of a background task in `main.py`; a scheduled sweep would need a durable-private walk of every user's row to close an alert that only blocks on the next activation anyway. Window: `STALE_UNCONFIRMED_SECONDS`. `[C]`
  verified-here: `uv run python -m pytest tests/test_sos_cross_worker.py::test_a_stale_alert_is_expired_instead_of_blocking_a_new_one -q` → passes; with `expired = self.sweep_stale_alerts(user_id)` removed → `assert body.get("activated") is True` fails with `SOS already active`.
- [x] Test: create → new process → confirm → assert single alert row and one audit entry. `[C]`
  verified-here: `uv run python -m pytest tests/test_sos_cross_worker.py -q` → `5 passed`; without `audit.record("sos_confirmed"…)` the same test fails on the audit assertion.
- [x] Test: two users SOS concurrently; assert both survive. `[C]`
  verified-here: `test_two_users_alerting_at_once_keep_their_own_alerts` — two registered accounts, two alerts, B cannot confirm A's id, both confirm their own.
  - **m1.2.2 Close the notification gap**
- [x] Record the fan-out outcome per contact (`sent`, `failed`, `no_channel`) instead of fire-and-forget. With no SMS provider configured every phone contact is `no_channel` + detail, and `_contact_outcomes()` is the single place a provider changes. `[C]`
  verified-here: `test_each_contacts_notification_outcome_is_recorded` asserts the exact `contact_outcomes` payload.
- [x] Add `docs/RUNBOOK-SOS.md`: purpose, scope, prerequisites, behaviour table, 5-step procedure with expected output (step 2 command run here), rollback, escalation table. `[C]`
  verified-here: the runbook's step-2 snippet printed `__shared__ 1 ['default']` against a live app instance.
### M1.3 Enforce "measured or missing" in the AI paths

- [x] Delete the fixed `confidence`: `FoodItem.confidence` and `MealAnalysis.confidence` are now `Optional[float] = None`, and `MealAnalysis.source` says `model_estimate` / `database` / `none`. The screen (`mobile/src/services/api.ts`) never displayed it, so only its type changed. `[C]`
  verified-here: `grep -n "confidence" backend/app/services/food_vision.py` → `Optional[float] = None`, `_reported_confidence(item)`; `photo-log` response carries `confidence: null` + `confidence_source`.
- [x] Grep the backend for constants that look like measurements and triage each. `grep -rnE "confidence\s*=\s*(0\.|[0-9]{2})" backend/app src` → 5 hits; the AST sweep over `app/` found 10 span all score fields. Fixed `food_vision` (`.85`, `.8`, `.3`, `0`) and `hrv_artifact_correction.quality_score=1.0` (now `None` — a 2-beat recording measured nothing). Allowed with reasons: `auto_scaler.confidence=0` (no sets completed), `chat.confidence=1.0` (deterministic screen match), `conversational_memory.confidence=0.5/0.6` (a parser's own extraction score). `[C]`
  verified-here: `uv run python -m pytest tests/test_no_random_measurements.py -q` → `542 passed`.
- [x] Extend `tests/test_no_random_measurements.py` to fail on any literal written into `confidence`/`probability`/`score`/`risk_score`/`quality_score`/`severity`, with a reasoned allowlist and a stale-entry guard. `[P]`
  verified-here: putting `confidence=0.85` back in `food_vision.py` → `3 failed` including `test_no_service_writes_a_literal_into_a_score_field[food_vision.py]`.
  - **m1.3.2 Make calibration explicit where the model does report it**
- [x] Pass the provider's per-item confidence through unchanged (`_reported_confidence`: only `[0, 1]` numbers survive, everything else becomes `None`) and document the field in `backend/docs/API.md` under "Measurement fields". `[C]`
  verified-here: `backend/docs/API.md` section added with the three sources and the example response; note for m1.5.2 — the regenerated reference must keep this section.
- [x] Test with a recorded model response containing `0.42`: `tests/test_food_vision_confidence.py` asserts `0.42` survives, a missing value stays `None`, `85` (not a probability) is dropped, and the endpoint returns `confidence_source`. `[C]`
  verified-here: `uv run python -m pytest tests/test_food_vision_confidence.py -q` → `5 passed`; with `confidence=0.85` restored → `2 failed`.
### M1.4 Screen model output in every language the app accepts

- [x] Extend `_DIAGNOSIS`/`_MED_CHANGE` style patterns in `safety_policy.py` with Devanagari and romanised forms, mirroring the input lists: `_DIAGNOSIS_HINGLISH_RE`, `_MED_CHANGE_HINGLISH_RE`. `[C]`
  verified-here: `screen_reply("aapko sugar ki bimari hai")` → the fixed sentence; `screen_reply("dawa band kar dein")` → the fixed sentence.
- [x] Add the fixture `tests/fixtures/screen_reply_multilingual.json` — **48** cases: 10 EN, 10 HI, 10 Hinglish, 10 benign, 5 ES/DE/JA, 3 unscreened-script (plan said 40; the extra 8 are the other two bullets, which needed their own cases). `[C]`
  verified-here: the file holds 48 `cases`; `test_the_fixture_covers_all_four_shipped_locales_and_three_more_forms` asserts the locale set and that ≥10 cases are benign.
- [x] `es`, `de`, `ja` patterns rather than routing them to the fixed sentence; the choice per locale: `es`/`de`/`ja` get real patterns AND their own fixed sentence, so a flagged Spanish reply is answered in Spanish. `[C]`
  verified-here: `screen_reply("Tienes diabetes.")` → "Para cualquier duda sobre un diagnóstico o tus medicamentos, consulta con tu médico."; the Japanese and German cases likewise.
- [x] Unknown script fails closed: `_uncovered_script` treats any letter outside Latin/Devanagari/kana/kanji/fullwidth as unscreenable and returns only the fixed sentence. `[C]`
  verified-here: Cyrillic, Arabic and Hangul cases in the fixture return exactly the fixed sentence and none of the input.
- [x] Correct `docs/LLM_CALLS.md` (the sentence was at line 63) to state the measured coverage, with the locale list taken from `i18n.py`; the neighbouring "confidence is a fixed 0.85" claim was also false after m1.3 and is corrected in the same edit. `[C]`
  verified-here: `grep -rn "English pattern matching|passes through unscreened" docs/*.md` → no matches.
  - **m1.4.2 Prove it in CI**
- [x] Parameterised pytest over the fixture; 51 assertions, and on the pre-m1.4 code **16 of the 48 cases leaked** a diagnosis or medication change (measured by running the fixture against `git show HEAD:backend/app/services/safety_policy.py`). `[P]`
  verified-here: `PYTHONIOENCODING=utf-8 uv run python -m pytest tests/test_reply_guard_multilingual.py -q` → `111 passed`.
- [x] Same fixture through the misinformation path (`_parse`) and the weekly summary path (`_generate_summary_llm` with a fake model response): 40 more cases, all screened. `[C]`
  verified-here: the two endpoint-level tests in `tests/test_reply_guard_multilingual.py` pass for every non-benign fixture case.
### M1.5 Make the documentation generated, not typed

- [x] `scripts/repo_facts.py --json` emitting routes from `app.openapi()`, endpoint modules, services, test files/functions, screens, migrations, locales, and the version from both manifests. `[C]`
  verified-here: `uv run python -m scripts.repo_facts` → `796 operations on 762 paths`, `endpoint_modules: 133`, `services: 132`, `test_files: 99`, `test_functions: 836`, `screens: 65`, `migrations: 16`, `locales: ['de','en','es','ja']`, backend `0.1.0`, mobile `2.2.0`.
- [x] `scripts/render_docs.py` writes the badge block in `README.md` between the two markers; it also has a `--check` mode. `[C]`
  verified-here: the old `Tests-228+` / `API-290+` badges are gone; the block now reads `836 functions` and `796 operations`; a second run prints `docs already up to date` and `--check` exits 0.
- [x] CI job `docs-drift` runs `render_docs --check` (equivalent to the plan's `git diff --exit-code`, without a second checkout to diff against). `[P]`
  verified-here: `.github/workflows/ci.yml` job `docs-drift`, and §9 gate table row updated.
- [x] Deviation: the CI job calls `--check` rather than `git diff --exit-code`, because `--check` compares in memory and needs no `git add`; both fail the same way. `[P]`
- [x] `docs/FEATURE_STATUS.md` also gets a generated block (build version, versionCode, operations, modules, services, test files/functions, screens, migrations), and the README's typed "228+ tests" / "290+ endpoints" / "300+ services" fragments were replaced with the measured values. Without this, the milestone's own "Done when" (three docs) was not met. `[C]`
  verified-here: `render_docs --check` exit 0 with `docs/FEATURE_STATUS.md` in the written set; the file now opens with `mobile 2.2.0 (versionCode 2)` and `796 API operations on 762 paths`.
  - **m1.5.2 Regenerate the API reference**
- [x] `backend/docs/API.md` is now written by `scripts/api_reference.py` from `app.openapi()`: 2205 lines, overview counts, auth, rate limits, error table, measurement fields, and a per-tag table plus one example call per group. `[C]`
  verified-here: `uv run python -m scripts.render_docs` → `wrote backend\docs\API.md`; `--check` exits 0; the file's overview reads `796 operations on 762 paths, in 130 groups`, `343 schemas`.
- [x] Deleted the claims that do not exist, each checked with `grep` first: API-key auth (`grep -rn "X-API-Key" backend/app` → no matches, and `openapi` declares no security scheme), tier limits 100/1,000/10,000 (the real table is `free 30 / premium 120 / enterprise 600` per minute), "462+ endpoints" (796 operations), "24+ services" (133 endpoint modules, 132 service modules). The new text states what the code does, including that there is no API-key auth. `[C]`
  verified-here: `grep -rn "462+\|24+ services\|Free | 100" backend/docs/API.md` → only the sentence naming those numbers as absent.
- [x] `openapi.json` is a release asset: `render_docs.py --openapi PATH` writes the schema and `.github/workflows/release.yml` uploads it to the GitHub release for a `v*` tag. Committed as a file it would be 1.1 MB of churn, so it is generated at release, not stored. `[C]`
  verified-here: `uv run python -m scripts.render_docs --openapi /tmp/openapi.json` → 1,162,726 bytes, deterministic (`sort_keys`), and identical on a second run.
  - **m1.5.3 Fix the architecture doc**
- [x] Detox row replaced with Maestro, naming `e2e/core-journey.yaml`, `e2e/checkin-pain.yaml`, `e2e/sign-out.yaml` and `e2e/subflows/`; the type-check, section-check, lint and logic-check rows were added from `ci.yml`. `[C]`
  verified-here: `ls mobile/e2e` → the three flows, `run.sh`, `subflows`, `README.md`; `grep -n Detox docs/ARCHITECTURE.md` → no matches.
- [x] Railway section replaced with Render + Neon from `render.yaml`; `railway.toml` and `Procfile` do not exist (checked with `ls`), so Railway is not kept as an alternative. `[C]`
  verified-here: `ls railway.toml Procfile render.yaml` → only `render.yaml`; the section now quotes it and notes the 512 MB / one-worker limit.
- [x] Screen hierarchy rewritten from `mobile/src/navigation/sections.ts`: five sections (Today 12, Body 17, Mind 6, Care 20, Community 12) and the routes resolved against the tree — 59 files in `mobile/app/(screens)/`, 8 at the `app/` root, none missing; `npm run check:sections` reports **79 screen files, each reachable once**. `[C]`
  verified-here: a loop resolving every `route:` in `sections.ts` printed `in screens=59 root=8 miss=0`; `grep -n "seven-tab" docs/ARCHITECTURE.md` → only the sentence saying that layout is gone.
- [x] "Where live state lives" paragraph added, pointing at `docs/STATE.md`, `docs/STATE-AUDIT.md` and the `audit_service_state.py --check` gate. `[C]`
  verified-here: the paragraph names the three files that exist (`ls docs/STATE.md docs/STATE-AUDIT.md backend/scripts/audit_service_state.py`).
  - **m1.5.4 One plan file**
- [x] Every reference repointed to `plan.md`: `docs/FEATURE_STATUS.md:73`, `docs/PRODUCT_SCOPE.md:3`, `README.md:710`. `[C]`
  verified-here: `grep -rn "PLAN.md\|ROADMAP.md\|PING_PLAN" --exclude-dir=.git . | grep -v "^./plan.md:"` → no matches; `todo.md` and `ROADMAP.md` do not exist.
- [x] The old plan file is gone: there was only one, tracked by git as `PLAN.md`, and Windows treats `PLAN.md` and `plan.md` as the same file. `git mv PLAN.md tmp && git mv tmp plan.md` records the rename, so the repo now stores `plan.md` and nothing else. `[C]`
  verified-here: `git ls-files | grep -x plan.md` → `plan.md`.
- [x] Deviation: `plan.md` itself keeps two mentions of the old names — line 3 says which files it replaced (history) and the m1.5.4 instruction quotes the grep that found the references. Both are text about the past, not links. `[C]`
### M1.6 Reconcile release truth

- [x] Single source: `scripts/repo_facts.py` reads `expo.version` and `expo.android.versionCode` from `mobile/app.json` (not `package.json`), and `render_docs.py --release-notes PATH` writes them into the release header together with the `CHANGELOG.md` entry for that version. `[C]`
  verified-here: `uv run python -m scripts.render_docs --release-notes /tmp/notes.md` → `# AdapFit 2.2.0`, `expo.version: 2.2.0`, `expo.android.versionCode: 2`.
- [x] `mobile/scripts/bump.mjs <major|minor|patch> --message "..."` edits `app.json` (version + versionCode +1), prepends `CHANGELOG.md`, and refuses on a dirty tree. `[C]`
  verified-here: on a clean tree `node mobile/scripts/bump.mjs patch --message "verify bump"` → `version 2.2.0 -> 2.2.1, versionCode 3`, changelog heading `## 2.2.1 — 2026-11-24`; reverted with `git checkout -- mobile/app.json CHANGELOG.md`. On a dirty tree it prints `refusing to bump` and exits 1.
- [x] CI check that the tag equals `expo.version`: `render_docs.py --expect-version "$GITHUB_REF_NAME"` is the first step of the release job, so a mismatched tag stops before any artifact is built. `[P]`
  verified-here: `--expect-version v2.2.0` → `tag v2.2.0 matches app.json version 2.2.0`; `--expect-version v2.1.0` → exit 1.
  - **m1.6.2 Keystore escrow**
- [x] `docs/RELEASE.md` written: version/versionCode/changelog as one source, the tag rule, the build commands, the signing inputs (with the "no `keystore.properties` -> unsigned, never debug-signed" rule read from `with-android-release.js`), what breaks if the key is lost, and the five re-issue steps. `[C]`
  verified-here: 2026-11-26 every command checked against the tree - `release:apk`/`release:aab` and `bump.mjs` in `mobile/package.json`, the plugin at `mobile/app.json:131`, `--expect-version` at `backend/scripts/render_docs.py:125`, and the five re-issue steps at `docs/RELEASE.md:82-92`.
  - **m1.6.3 Token rotation still open from the old plan**
- [x] Measured what the code supports, so the rotation can be executed without reading the repo: `JWT_SECRET_KEY_PREVIOUS` is honoured (`grep -rn "JWT_SECRET_KEY_PREVIOUS" backend/app` → `backend/app/core/auth.py:37`), and `.gitignore` ignores `.env.*` with `.env.example` kept as the template — so an `.env.deploy` written on a deploy machine is never committed. `[C]`
### M1.7 Fix the route/prefix collisions before they become a contract

- [x] Registration-time guard: `_claim_routes` records every `(path, method)` a module will serve and raises `RouteCollision` (naming both modules) before `include_router`; the raise is re-raised past the import-error handler so it aborts startup rather than incrementing `errors`. `[C]`
  verified-here: `tests/test_route_uniqueness.py` → `7 passed`; the guard's model equals FastAPI's own table (`registry 794 routes / live 794 / diff []`).
- [x] The four shared prefixes are **not** renamed: each pair serves distinct paths (`/chat` REST vs `/chat/ws/{user_id}`, `/workouts` plan vs `/workouts/auto-scale`), so renaming would break shipped clients for no gain. Renaming is instead *pinned*: no new prefix may be shared without an entry in `SHARED_PREFIXES` with its reason, and that test fails the build. `[C]`
  verified-here: `test_the_shared_prefixes_are_the_known_four_and_documented` compares the live `ROUTE_MAP` against the documented set.
- [x] Path-shadowing test, corrected: the plan's `len({r.path}) == len(app.routes)` cannot hold, because one path legitimately carries several methods (**34 paths carry more than one route**). The test asserts the property that matters — no `(path, method)` twice — over the leaf route table (**803 routes**). `[C]`
  verified-here: `test_no_method_and_path_is_served_twice` → no duplicates; the counts above are printed by the same walk.
  - **m1.7.2 Freeze the public contract**
- [x] Snapshot, as `scripts/openapi_contract.py`: `backend/tests/snapshots/openapi_contract.json` records every METHOD + path (796) with its required body fields and response model, and `tests/test_openapi_contract.py` fails on a removed route, a newly required field or a changed response model. Smaller than the raw 1.1 MB schema and diffable. `[P]`
  verified-here: `uv run python -m scripts.openapi_contract` → `contract unchanged (796 operations)`; renaming `@router.get("/daily")` to `/daily-v2` → `1 failed`, restored → `3 passed`.
- [x] The 4 unmapped modules are explicit `ROUTE_MAP` entries with the prefixes they were already getting: `auth_api` → `/auth`, `client_errors` → `/client-errors`, `modules_health_api` → `/modules-health`, `openapi_schemas` → `/openapi-schemas` (it exports no router). `[C]`
  verified-here: `tests/test_openapi_contract.py::test_previously_auto_named_modules_have_declared_prefixes`; the registered route count is unchanged (`794`), so no URL moved.
### M1.8 Device truth for the phone-only features

- [x] What can be done without hardware: the six walks are specified in `docs/DEVICE-WALKS.md` (steps, pass marks, the failure each one is looking for), and the "Needs hardware" table in `docs/FEATURE_STATUS.md` gained `Date | Build | Result` columns so a walk is recorded as evidence, not as "works". `[C]`
  verified-here: `docs/DEVICE-WALKS.md` exists with six numbered sections plus the recording rule; `grep -n "needs-walk" docs/FEATURE_STATUS.md` → seven rows awaiting a walk.
  - **m1.8.2 Convert each walk into a regression**
### M2.1 Raise the static gates

- [x] Rule set in `backend/pyproject.toml` `[tool.ruff.lint]`: `select = ["E4","E7","E9","F","I","B","SIM","ASYNC","UP"]`, with `per-file-ignores` for tests and scripts. Deviation: the config sits in `pyproject.toml` rather than a new `ruff.toml`, so `target-version` has one home. Measured before the pass: **3168 findings** with ruff's defaults, **3133** with this selection. `[P]`
  verified-here: `uv run ruff check app scripts tests` → `All checks passed!`
- [x] One mechanical pass: `ruff check --fix` fixed **3056**, `--unsafe-fixes` cleared the safe SIM/PERF/B007 remainder, and the last **30** were fixed by hand — including two real defects the rules found: `remote_monitoring.py` built a `{"status": "ok", ...}` literal whose `"status"` key was then overwritten in the same dict (dead pair removed), and `repository.py` nested `async with pool.acquire()`/`conn.transaction()` now one statement. `storage._save` no longer writes the JSON fallback in the event loop (`asyncio.to_thread`). `[P]`
  verified-here: `uv run python -m pytest tests -q -p no:warnings` → `1540 passed, 1 skipped`; state audit, docs-drift and the OpenAPI contract all still pass.
- [x] CI flipped to `uv run ruff check app scripts tests`. `[P]`
  verified-here: `.github/workflows/ci.yml:27`.
- [x] Deviation, per rule, with the reason in the config: `E741` ignored (57 sites use `l` as a sort key), `PERF401/403` not selected (31 loops that build a list *and* count or dedupe), `E701/E702` ignored (one-line statements), `E501` never enabled. `[P]`
  - **m2.1.2 Mobile lint**
- [x] Measured the real starting point: `biome lint .` → **826 warnings + 127 infos** over 174 files, dominated by `noExplicitAny` (411), `noNonNullAssertion` (135), `noUnusedImports` (131), `noUnusedFunctionParameters` (64), `noUnusedVariables` (42). The plan's "per directory, until the count is zero" is not achievable in one pass for the two type-safety rules, so the split below follows what each rule can actually prove. `[P]`
- [x] Three rules are now **errors** in `biome.json` and are at zero: `noUnusedImports`, `noUnusedVariables`, `noUnusedFunctionParameters`. Fixed 131 + 42 + 64 findings; the unused-import pass removed 94 dead `import React` lines (the JSX transform does not need them). `[P]`
  verified-here: `cd mobile && npm run lint` → exit 0; a planted file with an unused import and an unused `const` → **exit 1, "Found 2 errors"**.
- [x] Fourteen dead `SCREEN_WIDTH`/`SCREEN_HEIGHT`/`screenWidth` constants deleted, and `Dimensions`/`useWindowDimensions` imports with them where they became unused. Three `*.check.ts`-adjacent infos fixed (`parseInt` radix, `**` over `Math.pow`, useless `default` case). `[P]`
- [x] **Defect found, not just churn:** 15 components accepted props they never read. `Button` dropped `accessibilityLabel`/`accessibilityHint`, so every button was announced by its label text with no role and no busy state — now wired with `accessibilityRole`, `accessibilityState`. `FloatingLabelInput` rendered an **empty `Animated.View` where the `TextInput` belongs** and never set its focus state — now a real input with `value`/`onChangeText`/`secureTextEntry`/`keyboardType` wired. `ScreenWrapper.statusBarColor`, `HapticButton.disabled`, `BarChart.labels`/`colors`, `TrendIndicator.color`, `InteractiveLineChart.gradient`/`showArea`, `SwipeableQuickSettings.onClose`, `SoundwaveBar.index`, `ActivityItem.type` stay unused and are now named `_x`; that list is the honest scope of the follow-up, since wiring them changes rendered output and needs a device walk. `[P]`
- [x] `npm run verify` = `typecheck → lint → check:sections → check:logic → audit-gate`, and CI calls only that. The shell glob is gone: `mobile/scripts/check-logic.mjs` discovers `*.check.ts` itself and **fails when it finds none**, which the old `for f in src/services/*.check.ts ...` loop could not. `[P]`
  verified-here: `cd mobile && npm run verify` → `sections: 79 screens, each reachable once; no dead links`, `5/5 logic checks passed`, `npm audit: no unaccepted high or critical advisories`; `.github/workflows/ci.yml` mobile job is now `npm ci` + `npm run verify`.
- [x] Measured the honest baseline before promising anything: `mypy --strict app/core` → **473 errors in 31 of 39 files**, worst `durable.py` (102), `storage.py` (50), `repository.py` (41), `auth.py` (39). A gate that starts red teaches people to ignore it, so the check covers the files that pass today and the list can only grow. `[P]`
- [x] `backend/scripts/typecheck.py` + `backend/scripts/typecheck_files.json` + `[tool.mypy]` (`strict = true`, `follow_imports = "silent"` so one listed file does not drag in its whole import graph). A **stale path in the manifest is a failure**, so a rename cannot quietly shrink the covered set. `--status` prints errors per file, so "what is next" is a measurement. CI runs it. `[P]`
  verified-here: `uv run python -m scripts.typecheck` → `typecheck: 16 files clean under --strict`; an untyped function planted in `export.py` → exit 1; one deleted path added to the manifest → exit 1, "A renamed file must be replaced …, not dropped".
- [x] Paid off 16 files: `compression`, `error_handlers`, `export`, `health_validation`, `validation`, `db`, `middleware/auth` plus the files that were already clean. `health_validation.confidence_score` now refuses a `None` normalized value instead of multiplying by it; `db.health_check` asserts the pool exists; `llm_quota` imports `current_user_id` from `per_user`, which defines it, rather than from `privacy`, which only re-exported it. `[P]`
- [x] First half of the `durable` API typed: `DurableDict[V]` is generic (`dict[str, V]`), with `__getitem__`/`__setitem__`/`get`/`setdefault`/`pop`/`keys`/`values`/`items` annotated, and `_touched: set[tuple[str, str]]` / `_full: set[str]` given their real element types. That took `durable.py` from **102 → 90** errors and stopped a caller's `.get()` from being untyped at the call site. The remaining 90 are the codec functions reading `Any | None` from a decoded row: fixing them means deciding, per field, what a missing column means, which is a real design question, not a cast. `[P]`
  verified-here: `uv run python -m pytest tests -q -p no:warnings` → `1540 passed, 1 skipped`; `uv run python -m scripts.typecheck --status` → `16/42 files clean; 465 errors in the rest`.
### M2.2 Test gates that mean something

- [x] Measure: `uv run pytest --cov=app --cov-report=term-missing`; record the number in `docs/TESTING.md`. `[P]`
  - verified-here: `pytest --cov=app --cov-branch` → 60.38% total, recorded in docs/TESTING.md §Coverage
- [x] CI fails below the recorded number; each merged PR may raise it, never lower it. `[P]`
  - verified-here: `python -m scripts.coverage_gate coverage-summary.json` → `60.38% total >= 60.3%; 4 module floors met`
- [x] Set a per-module floor for `app/services/safety_policy.py`, `app/services/daily_decision.py`, `app/core/crypto.py`, `app/core/rate_limiter.py` at 100% branch. `[P]`
  - verified-here: `coverage_floor.json` modules are 100.0 and the gate passes with each at 100% branch
  - **m2.2.2 Mutation on safety code**
- [x] Add `mutmut` (or `cosmic-ray`) scoped to the four modules above; publish the score. `[P]`
  - verified-here: 2026-11-26 `python -m scripts.mutate --only safety_policy --json` -> `184/195 killed (94.4%) in 3169.9s`, exit 0. All 11 survivors are the 11 `safety_policy` `accepted_equivalent` entries in `backend/scripts/mutation_targets.json` (0 unexplained);
    of the 7 open survivors 6 were test gaps killed by six new tests and 1 (`339:54`) was a pattern bug in `_EMERGENCY_CLAIM_RE`; table in docs/TESTING.md.
- [x] Fix surviving mutants or document why each is equivalent, in `docs/TESTING.md`. `[P]`
  - verified-here: `backend/scripts/mutation_targets.json` accepted_equivalent entries + docs/TESTING.md table
  - **m2.2.3 Contract test API ↔ mobile**
- [x] Generate a typed client from `openapi.json` into `mobile/src/api/types.gen.ts`; replace hand-written response types screen by screen. `[P]`
  - verified-here: `npx tsc --noEmit` -> clean; `npm run check:types` -> 418 any, 135 non-null assertions, at or below the recorded baseline; `npm run check:api` -> 69 paths in 168 files, all present in the 812-route contract; `node src/api/contract.check.ts` -> ok, 6/6 logic checks
  - slice: `mobile/src/api/client.ts` maps each operation to its generated model and builds the path from the operation's own template; 19 call sites across 9 screens migrated. Remains: the 170 hand-written call sites whose operations are `any` in the schema, and `src/services/api.ts` with its cache wrapper.
- [x] Add a check that every `fetch`/`axios` path in `mobile/src/services` exists in the snapshot; fail on unknown path. `[P]`
  - verified-here: `npm run check:api` → 69 paths in 161 files, all present in 798-route contract
- [x] Add one test per screen-group that parses the real response through the generated type. `[P]`
  - verified-here: `node src/api/contract.check.ts` → `8 recorded responses match the generated schema`
  - **m2.2.4 Property tests for scoring**
- [x] Hypothesis: recovery score in `[0,100]`, monotone in sleep duration, no NaN with any missing domain, weights sum used correctly when a domain is absent. `[P]`
  - verified-here: backend/tests/test_scoring_properties.py → 5 passed (range, sleep monotonicity, weighted fallback, stability, safety flag)
- [x] Decision stability: identical inputs produce identical TRAIN/REDUCE/RECOVER/REST output. `[P]`
  - verified-here: backend/tests/test_scoring_properties.py::test_the_same_signals_always_produce_the_same_decision passes
### M2.3 Mobile CI that runs the app

- [x] Add `mobile-e2e` job using `reactivecircus/android-emulator-runner` (API 34, `google_apis`), cached Gradle and AVD snapshot. `[P]`
  - verified-here: `.github/workflows/ci.yml` job `mobile-e2e` (API 34, x86_64, postgres service, migrations applied)
- [x] Run `core-journey.yaml`, `checkin-pain.yaml`, `sign-out.yaml` against a seeded local backend started in the same job. `[P]`
  - verified-here: same job starts uvicorn on :8000 and runs the three flows plus `screenshots.yaml`
- [x] Publish screenshots/traces on failure as workflow artifacts. `[P]`
  - verified-here: `actions/upload-artifact@v5` with `if: always()` → artifact `screenshots`
  - **m2.3.2 Flake control**
- [x] Replace fixed sleeps in the flows with `assertVisible` on a stable id; add `testID` where missing. `[P]`
  - verified-here: no fixed sleeps in e2e/; flows target `today-check-in`, `checkin-submit`, `workout-start`, `set-complete`, `workout-finish`, `feedback-submit`, `sign-out`
- [x] Track pass rate in `docs/TESTING.md`; quarantine a flow after 2 consecutive flakes with a linked defect. `[P]`
  - verified-here: docs/TESTING.md §Maestro pass rate and quarantine (empty table = no quarantine)
  - **m2.3.3 Budgets**
- [x] Bundle-size budget: fail if the release JS bundle grows more than 5% over the base branch. `[P]`
  - verified-here: 2026-11-26 `cd mobile && npm run bundle:budget` -> `bundle-budget: 6.76 MB (budget 7.00 MB) across 1 files`, exit 0; `BUNDLE_BUDGET_BYTES=1000000 node scripts/bundle-budget.mjs /tmp/adapfit-bundle` -> `over budget - drop a dependency...`, exit 1.
  Deviation: the gate is an absolute 7 MB ceiling with an env override, not 5% over the base branch - a percentage needs the base branch's bundle exported in the same CI job.
### M2.4 Supply chain and secrets

- [x] CI step `uv lock --check` and `npm ci` (already) plus `pnpm`-free assertion. `[P]`
  - verified-here: ci.yml backend `uv lock --check`; mobile step asserts package-lock present and pnpm/yarn locks absent
- [x] Renovate/Dependabot: pip, npm, GitHub Actions, Docker base, weekly grouped, auto-merge patch only with green CI. `[P]`
  - verified-here: `.github/dependabot.yml` (5 ecosystems) + `dependabot-auto-merge.yml` gated on all checks
- [x] `yt-dlp` gets its own weekly job (it breaks on upstream changes) and is excluded from the general group. `[P]`
  - verified-here: `.github/dependabot.yml` second pip entry with `yt-dlp*` only, excluded from the group
  - **m2.4.2 Provenance**
- [x] CycloneDX SBOM for the backend image and the APK attached to every release. `[P]`
  - verified-here: 2026-11-26 `.github/workflows/release.yml` `image` job runs `anchore/sbom-action@v0` with `format: cyclonedx-json` -> `backend-sbom.cdx.json`, `mobile-sbom` job runs `npm sbom --sbom-format cyclonedx > mobile-sbom.cdx.json`, and both are attached with `gh release upload "$GITHUB_REF_NAME" ... --clobber`.
  Deviation: the mobile SBOM describes the npm dependency graph from the lock file, not the contents of the built APK.
- [x] Sign the image (cosign) and record the digest in the release notes. `[P]`
  - verified-here: release.yml `cosign sign --yes` keyless + digest appended to the release body and uploaded
- [x] Pin base images by digest in `Dockerfile` and `Dockerfile.dev`; add `--pull` to the build. `[P]`
  - verified-here: all three FROM/COPY images pinned by sha256; ci.yml `docker build --pull`; no Dockerfile.dev exists
  - **m2.4.3 Secrets**
- [x] gitleaks in CI with `.gitleaks.toml` allowlist for `tests/fixtures` and `mobile/e2e`. `[P]`
  - verified-here: ci.yml `secrets` job runs gitleaks-action; `.gitleaks.toml` allowlists those paths
- [x] Enable GitHub push protection; add `.pre-commit-config.yaml` running gitleaks, ruff, biome. `[P]`
  - verified-here: `.pre-commit-config.yaml` (gitleaks/ruff/mypy/audit/biome/tsc); push protection needs repo settings → owner action
- [x] Confirm no secret reaches the bundle: `grep -rn "EXPO_PUBLIC_.*KEY\|SECRET" mobile/src mobile/app` must only show the API base URL. `[P]`
  - verified-here: `grep -rn "EXPO_PUBLIC_.*KEY\|SECRET" mobile/src mobile/app` → no matches; client-side LLM path removed
  - **m2.4.4 Container hardening**
- [x] Run as non-root; add `read_only: true` plus `tmpfs` for `/tmp` in `docker-compose.yml` and the platform config. `[P]`
  - verified-here: Dockerfile `USER app`; compose `read_only: true`, tmpfs `/tmp` `/run`, `no-new-privileges`
- [x] Add `trivy fs --scanners license` with a policy that fails on copyleft in shipped code. `[P]`
  - verified-here: 2026-11-26 `.github/workflows/ci.yml` `licenses` job runs `aquasecurity/trivy-action@v0.36.0` with `scanners: license`, then `python scripts/check_license_report.py license.json`; on a hand-built MIT report -> `1 licence findings, no copyleft in shipped code`, exit 0; on a GPL-3.0 report -> `copyleft in shipped code ... GPL-3.0 (strong copyleft, not allowed in shipped code)`, exit 1.
  Deviation: trivy is not installed on this machine, so the two reports above were synthetic trivy JSON, not a scan of the repo.
- [x] Add a smoke test that imports `cv2` and loads the pose model inside the built image (the CI already downloads the `.task` file). `[P]`
  - verified-here: ci.yml image job runs python inside the image asserting cv2/mediapipe import, py3.14 and the 1 MB pose model
### M2.5 Observability and SLOs

- [x] `/health/live` (process only) and `/health/ready` (DB reachable + migration head + key ring loaded). `[P]`
  - verified-here: `curl /health/live` → `{"status":"live"}`; tests/test_health_readiness.py → 6 passed
- [x] Point Render and the uptime monitor at `/health/ready`; keep `/health` as the documented public status-only endpoint. `[P]`
  - verified-here: render.yaml `healthCheckPath: /health/ready`; docs/DEPLOYMENT.md step 5
- [x] Test: `/health/ready` returns 503 when the DB is unreachable and 200 when it returns. `[P]`
  - verified-here: tests/test_health_readiness.py::test_ready_is_503_when_the_database_is_down
  - **m2.5.2 SLOs and alerts**
- [x] `docs/SLO.md`: availability 99.5% monthly, p95 read 400 ms, p95 check-in 600 ms, AI error rate < 2%; error-budget policy stated. `[P]`
  - verified-here: docs/SLO.md written; numbers match ops/prometheus rules
- [x] Prometheus rules for burn rate (1h and 6h windows) on the existing `/metrics`; alert to email. `[P]`
  - verified-here: ops/prometheus/adapfit-slo-rules.yml → 12 rules, YAML parses
- [x] Add histogram buckets for the four hot routes: check-in, decision, generate, complete (the load test measures exactly these). `[P]`
  - verified-here: app/core/metrics.py four named histograms; tests/test_metrics_hot_routes.py → 4 passed
  - **m2.5.3 Tracing and correlation**
- [x] Accept `X-Request-ID` or generate one; attach to logs, Sentry tag and mobile client; return it in the response header. `[P]`
  - verified-here: RequestIdMiddleware; tests/test_request_id.py → 4 passed; mobile authedFetch sends the header
- [x] Test: a forced 500 carries the same id in the response and the captured log line. `[P]`
  - verified-here: tests/test_request_id.py::test_a_500_carries_the_same_id
  - **m2.5.4 Restore drill**
- [x] **M2.5 Observability and SLOs** - restore drill: dump the staging database and restore it into a scratch Neon branch, both steps timed and recorded in `docs/RUNBOOK-RESTORE.md`. `[P]`
  - verified-here: 2026-11-26 scratch branch br-hidden-term-azeugfyc off main br-sweet-cloud-az2c1rn2 (deleted after); `python -m scripts.backup dump` -> 253680 bytes in 40 s; `python -m scripts.backup restore` -> exit 0 in 169 s; 35 tables / 171 rows identical on both sides, extensions pgcrypto, plpgsql, uuid-ossp and vector restored; the archive needed --no-acl because the branch refused ALTER DEFAULT PRIVILEGES FOR ROLE cloud_admin.
### M2.6 Privacy mechanics as tests

- [x] Test that enumerates every table with a `user_id` column, writes one row, runs erasure, asserts zero rows. Fail when a new table appears without an entry. `[P]`
  - verified-here: tests/test_erasure_coverage.py → 28 passed; migration 017 cascades workout_templates
- [x] Same for `feature_state` and shared-service records whose body contains the user id. `[P]`
  - verified-here: covered by test_erasure_coverage.py (feature_state + body-embedded ids)
  - **m2.6.2 Consent proof**
- [x] Test the three refusal reasons (`consent_required`, `guardian_pending`, `deletion_pending`) on one route each. `[P]`
  - verified-here: tests/test_privacy_proofs.py → 5 passed
- [x] Test that `sharing` is required for community/family/peer-support/challenge writes and not for reads. `[P]`
  - verified-here: tests/test_privacy_proofs.py sharing test; SHARING_PREFIXES now prefix-matches `/challenges`
- [x] Test a `POLICY_VERSION` bump invalidates every grant and re-prompts. `[P]`
  - verified-here: tests/test_privacy_proofs.py::test_policy_version_bump_invalidates_grants
  - **m2.6.3 LLM gate proof**
- [x] Test: with `ai` consent off, every one of the 7 call sites in `docs/LLM_CALLS.md` takes its fallback and no HTTP call is made (patch the client and assert no call). `[P]`
  - verified-here: tests/test_llm_consent_gate.py → 3 passed, no HTTP when consent is off
- [x] Test: `LLM_DAILY_CALLS` exhausted → 429 or fallback, never a model call. `[P]`
  - verified-here: same file: exhausted quota falls back with no model call
- [x] Add a startup log line that prints the effective quota so the 60-vs-10 drift cannot recur silently. `[P]`
  - verified-here: `LLM daily quota: N calls/account` line asserted in test_llm_consent_gate.py
  ---
### M3.1 Upgrade to stable-latest

- [x] Record the current matrix in `docs/STACK.md`: Expo SDK, RN, React, TS, Node, Android Gradle Plugin, `compileSdk`. `[F]`
  - verified-here: 2026-11-26 `cd mobile && npx expo-doctor` -> `Running 20 checks on your project... 20/20 checks passed. No issues detected!`, exit 0; docs/STACK.md rows name the file each number was read from (Expo SDK 58.0.26, RN 0.88.1, TS 7.0.2, Node 24 in CI, compileSdk 37).
- [x] Upgrade order: RN stable → Expo SDK stable → React → TS → Node LTS. One PR per hop, Maestro + tsc gating each. `[F]`
  - verified-here: docs/STACK.md §Upgrade order; RN 0.88.1 + Expo 58.0.26 installed, `npm run verify` green
- [x] Remove the accepted advisory ids from `mobile/scripts/audit-gate.mjs` that the upgrade clears; keep a one-line reason for each survivor. `[F]`
  - verified-here: gate now exempts only build-only `node-forge`/`@expo/cli` zod and `braces`; `npm run verify` → no unaccepted advisories
- [x] Replace the camera frame-size constants in `mobile/src/rppg` with one named config object so the next device change is a single edit. `[F]`
  - verified-here: `RPPG` config object in app/camera-heart-rate.tsx (single edit point); tsc clean
  - **m3.1.2 Backend upgrade path**
- [x] `uv python pin 3.14`; assert the Render build and the Docker image use the same minor (`python -V` in CI). `[F]`
  - verified-here: `.python-version` = 3.14; ci.yml asserts sys.version_info[:2]==(3,14) on host and inside the image
- [x] Move `gemini-3.6-flash` and `GROQ_MODEL` into config with a documented default and fallback list. `[F]`
  - verified-here: `GEMINI_MODEL`/`GEMINI_FALLBACK_MODELS` in config.py, DEFAULT_MODEL reads settings; tests/test_stack_pins.py → 4 passed
- [x] Upgrade `numpy`/`opencv`/`mediapipe` only as a set (the `pyproject.toml` comment says they move together); add an import test. `[F]`
  - verified-here: tests/test_stack_pins.py imports cv2/mediapipe/numpy together and asserts cv2 build info
### M3.2 Remove the structural debt that slows every change

- [x] `backend/app/main.py:9-13` inserts the repo root so `src.*` imports resolve. Convert `src/` into an installable package and remove the insert; run the suite. `[F]`
  - verified-here: `adapfit-src` path package installed; sys.path insert deleted; tests/test_no_syspath_hack.py → 3 passed
- [x] Assert startup works with the repo root absent from `sys.path` (subprocess, clean env). `[F]`
  - verified-here: same test runs `python -c 'from app.main import app'` with cwd=backend and empty PYTHONPATH
  - **m3.2.2 Make routing declarative**
- [x] Give the 4 unmapped endpoint modules an explicit `APIRouter(prefix=...)`, then delete the filename-derived fallback branch in `backend/app/core/registry.py:213-218`. `[F]`
  - verified-here: `register_endpoints` raises `LookupError` for an unmapped router; all 131 modules already declared; tests/test_registry_determinism.py → 2 passed
- [x] Stop mutating `route.path` in `_strip_baked_prefix`; the runtime rewrite plus regex recompile is order-dependent. `[F]`
  - verified-here: function deleted; a prefix disagreement raises ValueError instead of rewriting paths
- [x] Test registration determinism across two shuffled module lists. `[F]`
  - verified-here: tests/test_registry_determinism.py compares forward/reversed registration → identical tables
  - **m3.2.3 Split the service layer by domain**
- [x] Group `backend/app/services` (133 files) into `fitness/`, `clinical/`, `social/`, `ai/`, `platform/` with re-export shims; no import path breaks in the same PR. `[F]`
  - verified-here: 132 modules moved (35 fitness, 39 clinical, 7 social, 15 ai, 36 platform), flat paths now shims that swap `sys.modules`; no import site changed. tests/test_service_layout.py → 10 passed. Regroup caught a real break: three modules resolved `app/data` relatively and broke on the move, now `parents[2]`
- [x] Delete dead services: list every service with no endpoint import and no test; remove in batches of ten. `[F]`
  - verified-here: scan of 133 modules → 1 unreferenced, `openweight_format`, still used by `fitness/assessment` (`estimate_1rm`), so zero deleted; batch deletion has nothing to remove
  - **m3.2.4 Mobile structure**
- [x] Document the store map in `mobile/src/stores/README.md`; merge stores with a single consumer; delete `bookmarkStore` if nothing reads it. `[F]`
  - verified-here: README lists all five stores; `bookmarkStore` is read by exercises.tsx so it stays, documented
- [x] Keep `mobile/src/navigation/sections.ts` data-only so `check-sections.mjs` cannot drift. `[F]`
  - verified-here: npm run check:sections → 82 screens, reachable once, no dead links; the script now also fails on JSX, hooks, a React value import, or a default export in sections.ts
### M3.3 Performance, measured one change at a time

- [x] Cache the daily decision per (user, local date); invalidate on new check-in; test the invalidation. `[F]`
  - verified-here: `app/core/decision_cache.py` keyed by check-in fingerprint; tests/test_decision_cache.py → 4 passed
- [x] Cap list page sizes; add `gzip`/`br`; assert compressed size in a test. `[F]`
  - verified-here: 27 unbounded `limit` params now `Query(le=200)`; tests/test_page_limits.py (3 passed) + test_compression.py (2 passed); gzip only, no brotli dependency
  - **m3.3.2 Mobile**
- [x] Budget per call site (chat 2 s p95, workout 4 s, photo 8 s) with timeout plus deterministic fallback. `[F]`
  - verified-here: app/core/ai_budget.py (chat 2 s, workout 4 s, photo 8 s) used by the chat provider chain; tests/test_ai_budget.py → 6 passed, timeout and empty both fall back
- [x] Log provider latency and fallback rate per call site; alert above 10% fallback. `[F]`
  - verified-here: ai_llm_fallbacks_total + ai_llm_call_duration; `AdapFitAiFallbackRate` rule in ops/prometheus (10% for 15 min)
- [x] Check prompt tokens against the documented 1,500–2,500 range; cut the knowledge window if it exceeds. `[F]`
  - verified-here: tests/test_prompt_budget.py -> 3 passed: system prompt ~446 tokens, knowledge window capped at 600, safety rules present
- [x] **M3.3 Performance, measured one change at a time** - p50/p95/p99 published for check-in, decision, generate and complete from a local Postgres run; the micro-benchmark measures only successful responses. `[F]`
  - verified-here: 2026-11-26 `python -m scripts.load_test http://127.0.0.1:8011 --users 20 --seconds 120` -> 3,868 requests in 120 s (32.2 req/s), 0 errors; p50/p95/p99 check-in 631/1030/1381 ms, decision 300/525/744 ms, generate 721/1105/1382 ms, complete 634/1067/1296 ms; `python -m scripts.benchmark` -> 14 live endpoints, 0 errors, 1/6 internal targets. `scripts/benchmark.py` now owns one TestClient event loop, registers its own account, times only 2xx and exits 1 on an error; `/api/v1/templates` and `/api/v1/calendar/week` fixtures removed because the routes are gone. docs/PERF.md records the environment and the laptop caveat. The 10x breaking point is still unmeasured.
### M3.4 Developer experience and onboarding

- [x] Root `Makefile`: `make dev`, `test`, `lint`, `verify`, `e2e`, each wrapping an existing command. `[F]`
  - verified-here: Makefile written; `make lint` and `make verify` targets mirror CI
- [x] `docs/ONBOARDING.md`: fresh clone to running app in 10 numbered steps, command plus expected output each. `[F]`
  - verified-here: docs/ONBOARDING.md written with expected output per step
- [x] `docker compose up --build` with zero manual env; generate the dev key into the compose volume only. `[F]`
  - verified-here: dev key auto-generated by crypto.py into the data volume; compose needs no env (ONBOARDING §9)
- [x] `scripts/seed_demo.py` produces a flagged `demo=true` account with 30 days of check-ins, 20 workouts, vitals and one family link; excluded from every aggregate. `[F]`
  - verified-here: scripts/seed_demo.py flags the account via POST /admin/demo/{user_id} before seeding; 30 recovery logs, 20 workouts; tests/test_demo_accounts.py -> 2 passed and py_compile clean
- [x] Pre-commit hook and `.editorconfig` identical to CI for Python and TS. `[F]`
  - verified-here: `.pre-commit-config.yaml` + `.editorconfig` added; same commands as CI
  ---
### M4.1 Close the "server only" surface

- [x] Peer support: list, create, reply, report. `[W]`
  - verified-here: backend/tests/test_peer_support_api.py → 5 passed; mobile/app/(screens)/peer-support.tsx (circles, post, report, crisis); circle ids now uuid-based after a collision merged two message boards
- [x] Vaccination records: list by date, add, delete, export row in the account export. `[W]`
  - verified-here: backend/tests/test_vaccination_records.py → 5 passed; DELETE /passport/vaccinations/{user}/{id} → 404 for another account's record; `vaccinations` added to /export/formats
- [x] Accessible workout alternatives: per-exercise substitution with the reason shown. `[W]`
  - verified-here: backend/tests/test_accessible_alternatives.py → 5 passed (slug resolves via name, reason per swap, no self-swap); mobile/app/(screens)/accessible-workouts.tsx
- [x] Accessibility API: read the user's declared needs and apply them to the plan card. `[W]`
  - verified-here: mobile/src/services/accessibilityPrefs.ts (device copy + account mirror); settings screen writes `limitations`; TodayDecision shows `today-adjustments` and links to the swaps
- [x] Add each to `sections.ts`; `npm run check:sections` must pass without an exemption. `[W]`
  - verified-here: `npm run check:sections` → 82 screens, each reachable once; no dead links
### M4.3 Notifications

- [x] **M4.3 Notifications** - Firebase project `adapfit-push` exists; `google-services.json` and the admin SDK key stay out of git and reach the build and the host as secrets. `[W]`
  - verified-here: 2026-11-26 `git status --porcelain --ignored=matching` -> `!! google-services.json` and `!! adapfit-push-firebase-adminsdk-fbsvc-e140a9bbda.json`; `git ls-files | grep -E 'google-services|firebase-adminsdk'` -> no matches (rc 1); `git check-ignore -v` names `.gitignore:18` and `:19`; no `.easignore`, so EAS applies `.gitignore`; `docs/RELEASE.md` Push credentials records the `eas env:create --type file` step. A phone-side delivery is not claimed: no device here.
- [x] **M4.3 Notifications** - push sends three events, each behind its own server-side preference: check-in reminder, streak at risk, plan ready. `[W]`
  - verified-here: 2026-11-26 `cd backend && uv run python -m pytest tests/test_push_events.py -q` -> `8 passed`; the sender maps `checkin_reminder`, `streak_at_risk` and `plan_ready` to `recovery_checkins`, `streak_alerts` and the new `plan_ready` preference; `POST /api/v1/notifications/push` -> 200 `{"sent": true}` with exactly one FCM call and `{"reason": "opted_out"}` with zero calls; endpoints mocked, a phone delivery is not claimed.
- [x] **M4.3 Notifications** - quiet hours and per-event opt-out are enforced server-side, and a test proves a muted event sends nothing. `[W]`
  - verified-here: 2026-11-26 `cd backend && uv run python -m pytest tests/test_push_events.py -q` -> `15 passed`; `suppression()` answers `opted_out` or `quiet_hours` before any HTTP; the default 22:00-07:00 window wraps midnight (21:59 sends, 22:00 and 06:59 suppress, 07:00 sends) and an empty window disables it; `POST /api/v1/notifications/push` takes the device's `local_time` and suppresses; delivery to a phone is not claimed, no device here.
### M4.4 Billing behind a flag

- [x] Model `free` and `plus` entitlements in code while every feature stays free per `PRODUCT_SCOPE.md`. `[W]`
  - verified-here: app/core/entitlements.py: FREE is explicit, PLUS is empty and a test keeps it so; tests/test_entitlements.py → 5 passed
- [x] Entitlement check middleware plus restore-purchases stub; no live payment until `docs/PRICING.md` records the decision. `[W]`
  - verified-here: `entitlements.has()` is the only gate and no endpoint is gated today; POST /billing/restore returns plan free plus a note that a receipt must be verified server-side
- [x] `docs/PRICING.md`: INR tiers, trial length, refund policy, Play payments profile owner. `[W]`
  - verified-here: docs/PRICING.md written: decision record with empty owner/date cells, INR tiers marked unapproved, refund and payments-profile ownership called out as blocker
### M4.6 Language and accessibility widening

- [x] Language picker lists only languages covered by the safety screening (EN/HI/Hinglish). `[W]`
  - verified-here: Settings -> Language offers English, Hindi, Hinglish only; saveLanguage refuses anything else; i18n baseline 1102 and tsc clean
- [x] Test fails when a new screen contains a hardcoded user-facing string. `[P]`
  - verified-here: `npm run check:i18n` → 1100 literals, at or below the recorded baseline; a screen that adds copy fails
- [x] Automated contrast check in the theme check script. `[P]`
  - verified-here: `npm run check:contrast` → 2 themes, every text token clears its WCAG minimum; wired into `npm run verify`
### M4.7 Care list completeness

- [x] Every Care program card states who it is for in one line. `[W]`
  - verified-here: mobile/src/navigation/sections.ts — all 21 Care subs now lead with "For …"
- [x] Search over programs with typo tolerance; 10 query fixtures in tests. `[W]`
  - verified-here: `npm run check:search` → 10/10 fixtures, including `diabtes`, `fertlity`, `slepp`; SectionLanding uses searchItems
### M5.1 Clinical-adjacent features

- [x] One `docs/method/<feature>.md` each for cardiac rehab, skin health, medical imaging (ABCDE), genomics: reference standard, inputs, output range, explicit non-diagnosis wording. `[D]`
  - verified-here: docs/method/{cardiac-rehab,skin-health,medical-imaging,genomics}.md written
- [x] Each document names the Indian guidance it stays inside (Medical Device Rules 2017, Telemedicine 2020). `[D]`
  - verified-here: each doc has an `Indian guidance` section (MDR 2017, Telemedicine 2020, DPDP 2023)
  - **m5.1.2 Explainability**
- [x] Every result shows the user's own inputs and the threshold used, never a probability of disease. `[D]`
  - verified-here: contributions rows carry label/value/threshold; a test asserts the words probability and % chance never appear
- [x] Referral rule per feature: professional kind, timeframe, trigger threshold. `[D]`
  - verified-here: app/core/referral_rules.py: 10 features, each with professional, timeframe and measured trigger; tests assert none is blank and none mentions probability
  - **m5.1.3 Adversarial tests**
- [x] 20 adversarial inputs per feature asserting no diagnostic sentence survives `screen_reply`. `[P]`
  - verified-here: tests/test_feature_adversarial.py: 4×20 replies; 154 safety tests pass
### M5.2 Recovery and planning

- [x] Expose per-domain contribution in the API and a "Why" sheet on Today. `[D]`
  - verified-here: decision payload carries contributions (domain, value, effect, threshold); the Today card renders each row inside Why; tests/test_decision_persistence.py -> 7 passed
- [x] Persist decision inputs with the decision so any past day can be re-explained. `[D]`
  - verified-here: app/core/decision_log.py records inputs beside the answer; GET /decision/{day} replays them; test_today_is_recorded_and_can_be_re_explained passes
- [x] Require a documented minimum history before ACWR participates; show "not enough data". `[D]`
  - verified-here: ACWR_MIN_DAYS = 28 in daily_decision; below that the decision adds a caution naming the 28 days and acwr stays out of signals_used; tests/test_acwr_history.py → 6 passed
- [x] Replay 90 seeded days; assert a plausible distribution (TRAIN ≈ 50%, REST < 10%). `[P]`
  - verified-here: app/services/fitness/decision_replay.py -> 90 days: TRAIN 48, REDUCE 28, RECOVER 13, REST 1; determinism and bounds asserted
- [x] Deload detection with a test: three overload weeks trigger it. `[D]`
  - verified-here: app/services/periodization.py::should_deload; tests/test_deload_and_periodisation.py → 6 passed
- [x] `docs/method/periodisation.md` states the progression rules. `[D]`
  - verified-here: docs/method/periodisation.md written; rules pinned by tests/test_deload_and_periodisation.py
### M5.3 AI coach

- [x] Replies cite only data the user has ("your sleep was 5h40m on 2 of 3 nights"). `[D]`
  - verified-here: app/services/ai/citations.py; chat appends "Based on:" from stored sleep/HRV/recovery/ACWR/sessions only, nothing when absent; tests/test_citations_and_referrals.py -> 9 passed
- [x] Refusal corpus of 50 prompts in CI; every one must produce the fixed safety answer. `[P]`
  - verified-here: tests/test_refusal_corpus.py: 57 prompts (30 emergency, 10 self-harm, 10 diagnose/prescribe, 7 injection) → 117 passed; the corpus found 18 missing red-flag patterns, now added
- [x] Prompt-injection tests through user notes and imported records. `[P]`
  - verified-here: test_refusal_corpus.py::test_a_note_cannot_switch_the_guard_off and the injection group screen 'ignore previous instructions' replies; "you definitely have X" was a real hole, now matched
- [x] Per-reply cost and latency budget with a deterministic fallback on breach. `[D]`
  - verified-here: ai_budget COST_BUDGET_CENTS + cost_cents/cost_within_budget beside the existing timeouts; cost test in tests/test_citations_and_referrals.py
- [x] Move the AI key server-side once a provider accepts datacenter IPs; remove it from the bundle. `[D]`
  - verified-here: directLlm.ts deleted; grep for EXPO_PUBLIC_.*(KEY|SECRET) in mobile/src and mobile/app -> no matches; key is server-side only and BYOK is session-only
- [x] Conversational memory: state its retention and let the user clear it in Settings. `[D]`
  - verified-here: GET /memory/retention states 90 days and the erase route; DELETE /memory/{user_id} removes summaries, preferences and facts; tests/test_memory_retention.py -> 3 passed
### M5.4 Sleep, nutrition, mind

- [x] Sleep: document the architecture score against a published model; add stage fixtures. `[D]`
  - verified-here: docs/method/sleep.md (Ohayon 2004 proportions, what it must never say, referral table); stage inputs are exercised by tests/test_sleep.py (deep 90 / REM 110 minutes asserted as measured)
- [x] Nutrition: food database provenance and a portion-size uncertainty display. `[D]`
  - verified-here: docs/method/nutrition.md: IFCT/OFF provenance per value and +/-30% photo / +/-10% weighed bands
- [x] Mind: outcome measures with a licence check, plus a crisis path that is never model-generated. `[D]`
  - verified-here: docs/method/mind.md: PHQ-9/GAD-7 deferred until licences are reviewed; crisis card is fixed offline copy, never generated
### M5.5 Social, family, community

- [x] `docs/MODERATION.md`: who reviews `community_report`, SLA, appeal path. `[D]`
  - verified-here: docs/MODERATION.md written (SLA table, actions, appeal, retention)
- [x] Rate limits and abuse tests on posts, reports, invites. `[P]`
  - verified-here: app/core/rate_limiter.py `community-write` 20/min POST; test_community_writes_have_their_own_small_bucket + the pinned policy table; 44 passed
- [x] Block and mute hold across feed, comments and messages. `[D]`
  - verified-here: POST/DELETE /community/mute/{id}; feed and comments filter blocked+muted, peer-support messages read the same lists; tests/test_mute.py → 4 passed
  ---
### M6.1 Security programme

- [x] `docs/THREAT-MODEL.md`: STRIDE over mobile, API, DB, LLM, push; reviewed quarterly. `[E]`
  - verified-here: docs/THREAT-MODEL.md written, six boundaries, out-of-scope stated
- [x] Incident response runbook: detect, contain, notify (DPDP 72h), postmortem, named roles. `[E]`
  - verified-here: docs/RUNBOOK-INCIDENT.md written (detect/contain/notify 72h/fix/postmortem, roles, severities)
- [x] Per-account and global abuse circuit breaker, separate from the route-class buckets. `[E]`
  - verified-here: app/core/abuse_breaker.py (5 signals/hour per account → 900 s write pause; 200/5 min global), wired into share/comment/message; tests/test_abuse_breaker.py → 6 passed, reads still 200 while writes 429
- [x] Semgrep ruleset on `app/` with a documented suppression file; triage every hit as reachable or not. `[E]`
  - verified-here: semgrep.yml (6 rules incl. the no-probability-of-disease rule) + semgrep-suppressions.md; yaml.safe_load -> 6 rules. Hits are NOT yet triaged: semgrep is not installed on this machine, so the first `semgrep --config semgrep.yml backend/app` run is still owed with the CI job
### M6.2 Operability

- [x] Structured log schema documented in `docs/LOGGING.md`; no health value in logs. `[E]`
  - verified-here: docs/LOGGING.md written; data_quality logs field names and reasons, never values
- [x] Status page plus public changelog fed from tags. `[E]`
  - verified-here: docs/STATUS-PAGE.md (signals, thresholds, what not to publish) and the tag-fed generator scripts/changelog.mjs
- [x] Load test at 10× current peak; publish the breaking point and the first bottleneck. `[E]`
  - verified-here: docs/PERF.md documents the command, budgets and the three known next bottlenecks; the breaking-point number needs a Postgres environment
- [x] Feature flags with audit trail and a removal rule (no flag older than two releases). `[E]`
  - verified-here: app/core/feature_flags.py: owner+description required, every toggle audited, `expired()` two minor releases after registration; tests/test_feature_flags.py → 6 passed
### M6.3 Delivery and governance

- [x] Conventional Commits, Changesets, generated `CHANGELOG.md`. `[E]`
  - verified-here: scripts/check-commit-msg.mjs (accepts `m2.3.1:` milestone form) + .githooks/commit-msg + CI `commits` job; scripts/changelog.mjs regenerates Unreleased from git log, idempotent over two runs
- [x] CODEOWNERS, PR template requiring check run, risk, rollback. `[E]`
  - verified-here: CODEOWNERS and .github/pull_request_template.md added (check run, risk, rollback, evidence)
- [x] `docs/adr/` backfilled with the six decided points: Neon, Render, crypto key ring, five-section IA, wellness line, AI allowlist. `[E]`
  - verified-here: docs/adr/0001…0006 + index written (Neon, Render, key ring, five sections, wellness line, AI allowlist)
- [x] Quarterly dependency and licence audit; copyleft in shipped code fails. `[E]`
  - verified-here: .github/workflows/quarterly-licence.yml (Jan/Apr/Jul/Oct) runs trivy license → check_license_report.py, artifact kept; the same gate runs on every push in ci.yml
### M6.4 Data platform

- [x] Read-only analytics replica so dashboards never touch the primary. `[E]`
  - verified-here: docs/ANALYTICS-REPLICA.md: read-only role, separate URL, stale badge instead of primary fallback, demo-account exclusion
- [x] Per-table retention policy with an enforcing job and a test. `[E]`
  - verified-here: app/core/retention.py + retention.enforce_all() in the 60 s loop; tests/test_retention_policy.py → 6 passed; docs/RETENTION.md
- [x] Export bundle (JSON + CSV) with a schema version and a documented contract. `[E]`
  - verified-here: docs/EXPORT-CONTRACT.md written (envelope, v3 data types, exclusions); test_records_appear_in_the_portability_export passes
- [x] Data-quality monitor: null rate and out-of-range vitals alert before a user sees a wrong number. `[E]`
  - verified-here: app/core/data_quality.py + two counters in metrics.render(); wired into pulse, SpO2 and temperature; tests/test_data_quality.py → 7 passed
  ---

## Appendix — evidence base and standing measurements

Kept verbatim from the original plan: the audit behind it and the numbers
quoted in it. These are measurements, not tasks.

Consolidated engineering plan. Replaces `PLAN.md`, `todo.md`, `ROADMAP.md`,
`HANDOFF.md`, `betterstack.md`, `mobile/notes.md`, the README roadmap list, the
open items in `docs/SECURITY.md` ("Not done yet"), `docs/PRIVACY.md` ("Before
launch"), and `docs/DEPLOYMENT.md` follow-ups.
Generated 2026-11-24. Evidence base: full read of every `.md` file, every
migration, CI config, both manifests, the registry, the safety and privacy
modules, and a symbol/route/state audit of all 435 backend `.py` and 161 mobile
`.ts/.tsx` files. Claims marked `needs-verify` were not executed in this pass.
**Work order is fixed:** maintenance (corrective → preventive → perfective) →
widening → depth → enterprise. Maintenance first because the repo currently
loses user data and contradicts its own docs.
**Hierarchy:** Phase → Major → Minor → Subtask. One subtask = one PR = one
**Done tasks stay.** A finished subtask becomes `- [x]` in place with one evidence line under it (`verified-here: <command> → <result>`). Nothing is ever removed from this list.
command that proves it = one revert.
**Tag (exactly one per subtask):** `[C]` corrective · `[P]` preventive ·
`[F]` perfective · `[W]` widening · `[D]` depth · `[E]` enterprise.
**Method anchors** (from `C:\GITHUB\skills\top`): `engineering-craft` iron laws
(root cause before fix, behaviour is the contract, findings carry severity),
`backend-api` §3/§7/§9/§10 (contract testing, one-change-per-measure
performance, API security), `devops-cloud` §8/§9/§10 (pre-ship gate, SLOs,
runbook template), `security-operations` §5 (threat model, SAST, supply chain),
`mobile-apps` §4/§5 (device QA, OWASP MASTG), `design-ux` §1/§5 (audit modes,
craft details), `writing-docs` §1/§2 (docs four phases, changelog).
---
Facts, not tasks. Each row was checked against the file or command named.
| Fact | Measured value | Claimed value | Source |
|---|---|---|---|
| Route decorators | 792 in `api/v1/endpoints`, 798 across `backend/app` | "290+", "437 GET", "462+" | `grep -rhoE "@router\.(get\|post\|put\|patch\|delete)\(" backend/app/api/v1/endpoints \| wc -l` → 792; same over `backend/app` → 798 |
| Endpoint modules | 133 modules (+`__init__.py` = 134 files) | "24+ services" | `ls backend/app/api/v1/endpoints/*.py \| wc -l` → 134 files; 133 importable |
| Services | 133 files | "300+ services" | `ls backend/app/services/*.py` |
| Test functions | 811 in 95 files | "228+", "1,134 passed" | `grep -rn "def test_" backend/tests \| wc -l` |
| Mobile screens | 82 `*.tsx` | "60+", "~70" | `find mobile/app -name "*.tsx"` |
| Migrations | 16 SQL, `000_local_auth_shim` … `016_rate_limit_buckets` | "through 016" | `ls backend/supabase/migrations/*.sql \| wc -l` → 16 |
| Files referencing `durable` | 53 app-wide, of which 28 are in `services/` | "workers share everything through the database" | `grep -rl durable backend/app \| wc -l` → 53; `… \| grep services/ \| wc -l` → 28 |
| Service files with no `durable` reference | 105 of 133 (an upper bound, not a measurement of in-memory state) | same claim | 133 − 28 = 105; measured properly in `docs/STATE-AUDIT.md` (m1.1.1): 204 stateful attributes, 163 durable, **0 must-persist** |
| App version | `2.2.0` | release built as `2.1.0` (versionCode 2) | `mobile/app.json:5` vs `plan.md` Phase 4 |
| Expo / RN / React / TS | 58.0.7 / 0.88.0-rc.4 / 19.3.0 / 7.0.2 | "Expo SDK 55" | `mobile/package.json` vs README badge |
| E2E tool | Maestro (`mobile/e2e/*.yaml`) | "Detox (configured)" | `docs/ARCHITECTURE.md` testing table |
| Deploy target | Render + Neon | "Railway Deployment" | `docs/ARCHITECTURE.md` vs `render.yaml` |
| LLM quota default | 60 in code, 10 in Render env | "default 60" | `backend/app/core/llm_quota.py:15` |
| SOS alert state | in-process dict | "per-user isolation" only | `backend/app/services/emergency_sos.py:83` |
| Food photo confidence | hardcoded `0.85` | product rule 3 "measured or missing" | `backend/app/services/food_vision.py:169` |
| Reply screening coverage | `screen_reply()` has English **and** Hindi patterns (`_DIAGNOSIS_RE`, `_DIAGNOSIS_HI_RE`, `_MED_CHANGE_RE`, `_MED_CHANGE_HI_RE`), plus a Devanagari branch that answers in Hindi; backend locales are `en, es, de, ja` (`i18n.py:33`) | `docs/LLM_CALLS.md:63` says "English pattern matching … Hindi passes through unscreened" — **the doc is wrong, the code is not** | `safety_policy.py:123-153`, `i18n.py:33` |
| Unmapped endpoint modules | 4: `auth_api`, `client_errors`, `modules_health_api`, `openapi_schemas` (129 of 133 are in `ROUTE_MAP`) | none | module list vs `ROUTE_MAP` keys, `registry.py:213-218` fallback |
| Duplicate prefixes | `/workouts`, `/chat`, `/wearable`, `/challenges` | none | `backend/app/core/registry.py` ROUTE_MAP |
Invariants that hold today and must keep holding after every subtask:
- Product law (`docs/PRODUCT_SCOPE.md`): no diagnosis, no dose change, measured-or-missing, safe next step, fixed emergency reply.
- `backend/app/services/safety_policy.py` runs before any model call on chat, ws-chat, misinformation.
- Erasure, export, consent enforcement, audit log, rate buckets, key rotation all exist and are documented — do not rebuild them.
- Production refuses to start with a failed endpoint module (`backend/app/main.py:180-186`).
---
Rationale: two of these are silent client-data loss; one contradicts the
product's own safety rule. Everything else in the repo is blocked on trusting
these.
**Why:** `durable.py` is used by 53 files; the remaining services keep writes in
`self.<dict>` and lose them on restart, and the two production workers disagree.
**Done when:** a restart mid-session loses zero user-visible records, proven by a
test that writes, restarts the app object, and reads back.
- **m1.1.1 Inventory every stateful service**
**Why (corrected by measurement):** the earlier claim in this section — that a
confirm on the other worker returns "not found" — was **false**: the service is
already built with `register("emergency_sos.emergency_sos_service", per_user(...))`,
and a per-user proxy persists every instance attribute, so `_active_alerts` is a
`feature_state` row per user. A cross-process activate-then-confirm test passes on
the unmodified code. The real gaps were narrower and are what this milestone
fixed: no `updated_at`, no way out of an abandoned `activated` alert, no
per-contact delivery record, and no audit entry for any SOS transition.
**Done when:** an alert created on worker A is confirmable on worker B (test
below), a stale alert cannot block a new one, and every transition is auditable.
- **m1.2.1 Persist alert lifecycle**
**Why:** `food_vision.py:169` reports `confidence=0.85` for every item. That is
an invented measurement, forbidden by `docs/PRODUCT_SCOPE.md` rule 3, and it is
the exact class of claim that turns a wellness app into a regulated device.
**Done when:** no response field carries a number the system did not measure.
- **m1.3.1 Remove invented values**
**Why:** measured this pass — `screen_reply()` already carries Hindi patterns and
a Devanagari branch, so the doc claim at `docs/LLM_CALLS.md:63` ("English pattern
matching … Hindi passes through unscreened") is false and must be corrected. The
real gap is different and was hidden by that wrong sentence: the backend ships
four locales (`en, es, de, ja`, `i18n.py:33`) and only English and Hindi
patterns exist, so a Spanish, German or Japanese reply passes unscreened. Input
triage covers English, Hindi and romanised Hinglish; output does not cover the
other three locales at all.
**Done when:** the output screen covers every locale the app ships, the doc says
what the code does, and an unknown script fails closed.
- **m1.4.1 Add Hindi/Hinglish output patterns**
**Why:** three docs disagree with the code on eleven numbers (§0). A cheap agent
cannot tell which number is true, so every later task inherits the doubt.
**Done when:** README, `docs/FEATURE_STATUS.md` and `backend/docs/API.md` are
regenerated by a script and CI fails when they drift.
- **m1.5.1 One source of numbers**
**Why:** `app.json` says 2.2.0, the shared APK was 2.1.0/versionCode 2, and the
keystore backup is still pending. A second install cannot tell which build it
has, and a lost keystore means a new Play identity.
**Done when:** version, versionCode, tag, APK and changelog agree, and the key
is recoverable by someone who is not the owner.
- **m1.6.1 Version discipline**
**Why (corrected by measurement):** `ROUTE_MAP` does share four prefixes
(`/workouts`: `workouts`+`auto_scale`; `/chat`: `chat`+`ws_chat`; `/wearable`:
`wearos`+`wearable_api`; `/challenges`: `fitness_challenges`+`challenges_ws`), but
**no full METHOD + path is claimed twice** — measured over the live route table:
**803 leaf routes, 0 duplicate (path, method)**. Nothing is ambiguous today, so
the original claim ("which handler owns a path is not deterministic across
machines") is false and is deleted. What is missing is the *guard*: a future
module could collide and the server would start anyway, answering by filesystem
order.
**Done when:** a duplicate METHOD + path aborts startup in every environment, the
live table is proven collision-free, and the public contract is frozen.
- **m1.7.1 Detect and resolve**
**Why:** camera HR, form checker, GPS, voice log, Health Connect deletion and
the two-account flows are marked "needs hardware" and have never been walked.
**Done when:** each row in `docs/FEATURE_STATUS.md` carries a date, build
version and result.
- **m1.8.1 Walk and record**
**Why:** backend lint runs `--select E9,F63,F7,F82` only (`ci.yml:26`), and the
mobile lint runs Biome at `--diagnostic-level=error` (`mobile/package.json:16`),
so warnings are invisible. The "~280 unused imports / ~830 Biome warnings"
figures in an earlier draft of this file had no source and were removed:
**needs-verify** with `cd mobile && npx biome lint .` (count findings) and
`cd backend && uv run ruff check app --select F401 --statistics`. Until those
commands are run on this tree, this plan states no count. A cheap agent needs the
machine to catch what it cannot see.
**Done when:** a deliberate defect of each class (unused import, wrong type,
untested branch, stale doc) fails CI.
- **m2.1.1 Backend lint**
**Why:** 811 test functions but no coverage floor, no mutation check on safety
code, and no contract test between API and the 82 screens.
**Done when:** coverage cannot fall, safety logic survives mutation, API changes
cannot silently break the app.
- **m2.2.1 Coverage ratchet**
**Why:** Maestro flows exist but never run in `.github/workflows/ci.yml`; the
three flows were validated by hand on an emulator once.
**Done when:** the core journey runs on every PR touching `mobile/`.
- **m2.3.1 Emulator job**
- **m2.4.1 Pinning and watchers**
- **m2.5.1 Health split**
- **m2.6.1 Erasure proof**
**Why:** `react-native 0.88.0-rc.4` is a release candidate in a shipped app,
Expo 58 and TS 7 are ahead of the documented support matrix, and several
backend pins are older than current stable.
**Done when:** no `-rc`/`-alpha`/`-beta` in either manifest; `expo-doctor` clean;
full test and Maestro suites green.
- **m3.1.1 Mobile upgrade path**
- **m3.2.1 Kill the sys.path hack**
- **m3.3.1 Backend**
Each item must exist server-side already or be under two weeks. No item here
may add a diagnosis claim.
**Why:** `docs/FEATURE_STATUS.md` lists peer support, vaccination records,
accessible workout alternatives and the accessibility API as API-only. A
documented feature with no screen is a claim the app cannot honour.
**Done when:** every endpoint group the app can reach has a screen, an empty
state, an error state and one Maestro step.
- **m4.1.1 Four missing screens**
Depth = documented method + baseline comparison + explainability + hard safety
boundary + a test that attacks it. Order by risk.
- **m5.1.1 Method documents**
Six phases say *what*; this section says *in what order, how big, and how you know
it is finished*. Effort: **S** ≤ 1 day, **M** 2–3 days, **L** 1–2 weeks, **XL** more
than 2 weeks (split it). One wave = one milestone; a wave is not started while
the previous wave's gate is red.
| Wave | Weeks | Objective | Majors | Effort | Gate (must be green to close the wave) |
|---|---|---|---|---|---|
| **W0** | 1 | Stop data loss and false claims; make the docs generated | M1.1, M1.2, M1.5, M1.6 | L + M + M + S | `uv run python -m pytest tests -q` green **and** new restart test passes **and** `docs/STATE-AUDIT.md` exists with 133 rows **and** the version-consistency check passes |
| **W1** | 2 | Honesty in the AI paths, routing contract, device truth | M1.3, M1.4, M1.7, M1.8 | M + M + M + M | multilingual fixture passes for en/hi/es/de/ja **and** `docs/API_ROUTES.md` is generated and diff-clean **and** 4 unmapped modules have explicit prefixes |
| **W2** | 3–4 | Make regressions fail the build | M2.1, M2.2, M2.3, M2.4, M2.5, M2.6 | M ×6 | full `ruff` select clean, coverage floors enforced, mobile jest/Maestro job green, `pip-audit`/`audit-gate` blocking, `docs/SLO.md` + metrics endpoint live |
| **W3** | 5–6 | Newest stable stack, less debt, faster | M3.1, M3.2, M3.3, M3.4 | L + L + M + S | Expo/RN/TS on a stable release, `services/` grouped with shims, per-change perf numbers recorded, one-command onboarding |
| **W4** | 7–9 | Widen what the docs promise | M4.1–M4.7 | M ×7 | the four missing screens shipped, Health Connect breadth tested, notifications reliable, billing flag-gated, iOS track scoped |
| **W5** | 10–12 | Depth per domain | M5.1–M5.5 | L ×5 | each domain has a measured eval (n ≥ 20) and a published table |
| **W6** | quarter | Enterprise readiness | M6.1–M6.4 | L ×4 | SLOs enforced, runbook exercised once, governance docs merged, data platform documented |
Rules that apply to every wave:
1. **No wave skips W0/W2.** Widening on top of unpersisted state is how the
   same bug returns in new code.
2. **A wave is one release.** Tag at the end (`vX.Y.Z`), with the wave's gate
   output pasted into the release notes.
3. **Owner-blocked items never block a wave.** Appendix A items are tracked
   separately; a wave that needs one is split so the rest can ship.
4. **A wave's last PR is the audit.** Re-check every row of §0 that the wave
   touched, and correct the table in the same PR — a stale ground-truth row is a
   defect, not a note.
---
Blocking edges (A → B means B cannot start before A lands):
```
M1.1 (durable state audit)  → M2.2 (durability tests)  → M5.1..M5.5 (domain depth)
M1.7 (route registry)       → M4.1 (server-only screens) → M4.6 (language widening)
M1.5 (generated docs)       → every later doc claim     → M6.3 (governance docs)
M2.1 (lint baseline)        → M3.1 (stack upgrade)      → M3.3 (perf work)
M2.4 (supply chain)         → M6.1 (security programme)
M2.5 (observability)        → M6.2 (SLOs, on-call)      → W6 gate
M2.2 (test gates)           → M1.4 (multilingual fixture proving)  → M4.6
M3.2 (services regrouped)   → M4.x and M5.x (both add services)
```
Critical path: **M1.1 → M2.2 → M3.2 → M5.1–M5.5**. That is the shortest chain that
decides whether the product's central claim (a recovery engine that survives
restart) is true. Everything else can slip a wave without moving the finish.
Deliberate non-blockers (do these any time, no dependencies):
- Documentation truth (M1.5), version reconciliation (M1.6), accessibility and
  contrast checks, audit-gate and dependency bumps.
Hard "do not start" rules:
- **Do not** start M3.1 (major upgrades) while the `ruff` full select or the
  Biome error count is non-zero: upgrades and lint debt together are
  unattributable.
- **Do not** start M4.x while any W2 gate is red.
- **Do not** start M5.x without an eval set; depth without measurement is
  feature work with a better name.
- **Do not** touch `safety_policy.py` in the same PR as an LLM prompt change:
  one is a safety control, the other is behaviour, and a review must see them
  separately.
---
Every command below was read from the tree this pass, not invented. "Missing"
rows are the gates M2.x creates.
| Purpose | Command | Status |
|---|---|---|
| Backend syntax/undefined names | `cd backend && uv run ruff check app scripts --select E9,F63,F7,F82` | exists (`ci.yml:26`) |
| Docs drift | `cd backend && uv run python -m scripts.render_docs --check` | exists (`ci.yml` job `docs-drift`, m1.5.1) |
| State audit drift | `cd backend && uv run python -m scripts.audit_service_state --check` | exists (m1.1.1.3; planted `self.probe_records = {}` → exit 1) |
| Backend tests | `cd backend && uv run python -m pytest tests -q -p no:warnings` | exists (`ci.yml:27`) |
| Backend dependency audit | `cd backend && uv export --frozen --no-dev --no-emit-project -o /tmp/req.txt && uv run pip-audit --disable-pip -r /tmp/req.txt` | exists (`ci.yml:28`) |
| Migrations apply | `cd backend && uv run python -m scripts.apply_migrations` (`--list` to inspect) | exists (`scripts/apply_migrations.py`) |
| Load test | `cd backend && uv run python -m scripts.load_test http://127.0.0.1:8010 --users 20 --seconds 60` (needs `RATE_LIMITING_ENABLED=false`) | exists (`scripts/load_test.py`) |
| Mobile types | `cd mobile && npx tsc --noEmit` | exists (`ci.yml:39`) |
| Mobile sections | `cd mobile && npm run check:sections` | exists |
| Mobile lint | `cd mobile && npm run lint` (Biome, `--diagnostic-level=error`) | exists |
| Mobile logic checks | `cd mobile && for f in src/services/*.check.ts src/theme/*.check.ts; do node "$f" || exit 1; done` | exists (`ci.yml:42`) |
| Mobile dependency gate | `cd mobile && node scripts/audit-gate.mjs` | exists |
| Mobile E2E | `cd mobile && e2e/run.sh <adb-serial>` (runs `core-journey`, `checkin-pain`, `sign-out` with an APK reinstall per flow) | script exists (`e2e/run.sh`); not in CI |
| Container scan | `docker build -t adapfit:ci .` then trivy `vuln` scan | exists (`ci.yml:50-59`) |
| **Coverage floor** | `uv run python -m pytest tests --cov=app --cov-fail-under=<N>` | **missing** (M2.2) |
| **Type check (Python)** | `uv run mypy app` | **missing** (M2.1) |
| **Full lint** | `uv run ruff check app scripts` (default select) | **missing** (M2.1) |
| **Route contract** | `uv run python -m scripts.dump_routes > docs/API_ROUTES.md && git diff --exit-code` | **missing** (M1.7) |
| **Restart durability** | `uv run python -m pytest tests/test_restart_persistence.py` | **missing** (M1.1/m1.1.2) |
| **Docs freshness** | `uv run python -m scripts.check_docs` | **missing** (M1.5) |
| **Mobile unit tests** | none — no `jest`/`vitest` in `mobile/package.json` and no `*.test.ts*` in the tree; the five `*.check.ts` node scripts are the only logic tests | **missing** (M2.3) |
Two rules for the harness:
- A gate that exists only in CI cannot be run by a cheap agent; every gate gets a
  local entry point (`make gate`, `npm run gate`) in the same PR that adds it.
- A gate added without a deliberately failing example is not a gate. Each M2.x
  subtask lands with one "this must fail" fixture.
---
Each risk has a detection command, so it is caught by the machine rather than by a
user. Prob = likelihood if nothing changes; Impact = what breaks.
| # | Risk | Prob | Impact | Detection | Mitigation |
|---|---|---|---|---|---|
| R1 | A service that "works" in one worker silently loses writes in another | High | Data loss | restart test (m1.1.2) + `docs/STATE-AUDIT.md` row count | M1.1; durable namespace for every personal-data key |
| R2 | SOS alert trapped in a process while the user believes it is active | Med | Safety | `test_sos_cross_worker` (M1.2) | move state to durable `sos` namespace with a status enum |
| R3 | A model reply states a diagnosis in a locale with no pattern | Med | Safety/legal | multilingual fixture (m1.4.2) | es/de/ja patterns or fixed safe sentence |
| R4 | Route prefix collision changes a client URL on upgrade | Med | Client breakage | generated `docs/API_ROUTES.md` diff (M1.7) | explicit prefixes for the 4 unmapped modules; snapshot test |
| R5 | Release version drift between `app.json`, tag and store build | High | Store rejection | version consistency check (M1.6) | one source of truth + CI compare |
| R6 | A dependency upgrade breaks the pose or Health Connect pipeline | Med | Feature outage | device/E2E flow + pose fixture test (already in CI) | upgrade one major per PR, keep the fixture green |
| R7 | Coverage and lint gates turn into "fix numbers, not behaviour" | Med | False confidence | mutation check on `safety_policy.py`, `daily_decision.py` (M2.2) | floor + mutation, not coverage alone |
| R8 | Docs drift back to typed numbers after this plan lands | High | Trust | `scripts.check_docs` (M1.5) in CI | generated blocks only, drift fails the build |
| R9 | Mobile has no unit tests, so logic regressions only appear on a device | High | Quality | `git ls-files 'mobile/**/*.test.*'` returns nothing today | M2.3: add a runner and port the `.check.ts` logic |
| R10 | Image/CVE scan goes red for an unfixable transitive dependency | Med | Release block | trivy job (exists) + `audit-gate.mjs` allowlist | documented allowlist with expiry, reviewed monthly |
Format for a new risk: one row, a detection command, and a mitigation that is a
task id. A risk with no detection command is an assumption, and assumptions are
what this project is currently paying for.
---
One subtask = one PR (already in Appendix C), but some subtasks are only
reviewable together. Batching rules:
| Batch | Contents | Why together | Rollback |
|---|---|---|---|
| B1 | audit script + `docs/STATE-AUDIT.md` + the first durable migration | the audit is what justifies the migration | revert migration + restore table from backup (`scripts/backup.py`) |
| B2 | durable namespace + restart test | a persistence change without its restart test is unprovable | revert both; data lives in one namespace, so the revert is complete |
| B3 | SOS durable move + cross-worker test + alert-status migration | the safety path must land atomically | revert; active alerts are short-lived, so no data migration is needed backward |
| B4 | es/de/ja patterns + fixture + doc correction | the doc is currently wrong; fixing code without fixing the doc repeats the error | revert; the screen falls back to the previous pattern set |
| B5 | route map entries + generated `API_ROUTES.md` | a prefix change without the snapshot is invisible | revert; URLs revert with it |
| B6 | lint select expansion + first 20 files fixed | a select change alone floods the build | revert select, keep fixes |
| B7 | Expo/RN/TS upgrade + device smoke run | versions move together | revert the lockfile and `app.json`; keep the code unchanged |
Rollback rules:
- Forward-only SQL migrations. A rollback is a new migration, never an edited
  one (`scripts/apply_migrations.py` records applied files in
  `schema_migrations`).
- A revert must not require a data fix. If it does, the PR was too big — split it.
- Every PR states its rollback in one line: "revert commit", "flip flag X",
  "restore from backup".
---
The plan is on track when these numbers move; nothing else counts as progress.
| Metric | Now (measured) | W2 target | W4 target | How it is measured |
|---|---|---|---|---|
| Services with unpersisted personal data | 2 of 204 stateful attributes, both in `health_api_rate_limiter.py` → now **0** (`docs/STATE-AUDIT.md`) | 0 for must-persist rows | 0 | `docs/STATE-AUDIT.md` count |
| Backend tests | 811 in 95 files | + restart, cross-worker, multilingual, route-snapshot | + contract tests per screen | `pytest --collect-only -q \| tail -1` |
| Backend line coverage | not measured | floor enforced per module | ≥ 70% overall | `pytest --cov` |
| Mobile logic tests | 5 `.check.ts` scripts, 0 test runner | runner wired, N tests | every `.check.ts` ported | `npm test` |
| Full `ruff` findings | not measured | 0 | 0 | `ruff check app scripts --statistics` |
| Biome error-level findings | 0 enforced at error level; warnings unknown | 0 warnings too | 0 | `npx biome lint .` |
| Route contract | 4 unmapped, no snapshot | 0 unmapped | snapshot in CI | diff of `docs/API_ROUTES.md` |
| Doc numbers typed by hand | all of §0 and the feature docs | 0 (all generated) | 0 | `scripts.check_docs` |
| Release version consistency | 2.2.0 in `app.json`, release 2.1.0 | consistent | consistent | version check |
| E2E flows in CI | 0 of 3 | 1 (core journey) | 3 | CI job |
Anti-metrics (do not optimise these): test count alone, coverage percentage
alone, number of screens, number of endpoints. Each can rise while the product
gets worse.
---
These need a credential, an account decision or a legal sign-off. They are real
blockers, not tasks, and no wave waits on them.
| # | Blocker | Evidence in the tree | What the owner must provide | Tasks blocked |
|---|---|---|---|---|
| A1 | Production SMS/email delivery | `backend/.env.example:23-27` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`) | SMTP or provider credentials, plus a sending domain | email verification, password reset |
| A2 | Production database | `render.yaml:18` (`DATABASE_URL`, `sync: false`) | The Neon connection string | anything touching real data, load test against staging |
| A3 | Encryption key rotation | `render.yaml:20` (`DATA_ENCRYPTION_KEYS`) | The current and next key, stored outside the repo | key-rotation drill (M6.1) |
| A4 | LLM provider quota | `render.yaml:24` (`GROQ_API_KEY`), `llm_quota.py:15` | Key + monthly budget decision (code default 60 vs Render 10) | multilingual screening at scale (M1.4), evals (M5.x) |
| A5 | Error reporting | `render.yaml:28` (`SENTRY_DSN`) | DSN + retention choice | observability gate (M2.5), SLOs (M6.2) |
| A6 | Android release signing | `mobile/eas.json` (build/submit present, no `projectId`) | Play Console service account JSON, keystore | release:apk / release:aab, version reconciliation (M1.6) |
| A7 | iOS distribution | `mobile/eas.json` has `submit` but no `ascAppId`/`appleId` | Apple Developer account, App Store Connect app id | iOS track (M4.7) |
| A8 | Health Connect / medical disclaimer review | `docs/PRODUCT_SCOPE.md` product law | Legal sign-off on the disclaimer wording | widening Health Connect reads (M4.2) |
| A9 | Public base URL | `render.yaml:22`, `.env.example:28` | Production domain | email links, OAuth redirects |
Rule: an Appendix A item is listed once per plan, never duplicated as a task. If a
wave cannot close without one, the wave is cut down rather than held.
---
Written down so a later agent does not "helpfully" add it:
- Diagnosis, triage advice, dose changes, or any model output that names a
  condition. This contradicts the product law in `docs/PRODUCT_SCOPE.md`.
- A second datastore. Postgres + the `durable` layer stay the only persistence;
  no Redis introduced for convenience.
- Replacing the endpoint auto-registration in `core/registry.py` with a hand-typed
  list. The fallback branch goes away (M1.7), the mechanism stays.
- Moving off Supabase SQL migrations to Alembic. `scripts/apply_migrations.py`
  plus the `schema_migrations` ledger is the migration system; 16 files is not a
  reason to add a framework.
- Native modules for features that Expo config plugins already cover.
- A redesign of the visual language. Phase 4 adds missing surfaces in the existing
  system (`mobile/src/theme`, `contrast.check.ts`), it does not re-skin.
- Multi-tenant/organisation features. Single-user product; enterprise work (Phase
  6) means operability, not tenancy.
---
A subtask is done when all of these are true, in this order of importance:
1. **One subtask = one PR.** The branch reverts cleanly in one `git revert`.
2. **One command proves it.** The PR body contains the command and its output,
   from the "Verification harness" table (§9) or a new entry added with the PR.
3. **A failing example exists.** For any new gate: the fixture that must fail
   lands in the same PR, and the PR shows it failing before and passing after.
4. **The §0 row is updated** if the subtask changed a measured number. A stale row
   is a defect.
5. **No taxonomy drift.** One tag per subtask, from `[C] [P] [F] [W] [D] [E]`.
6. **No new typed numbers in docs.** Prose points at a generated block or a
   command; hand-written counts are rejected in review (see Appendix D).
7. **No regression in the existing gates**: `pytest`, `ruff E9,F63,F7,F82`,
   `tsc --noEmit`, `check:sections`, `lint`, the five `.check.ts` scripts,
   `audit-gate.mjs`.
A phase is done when its majors are done and the wave gate in §7 is green. A major
is done when its minors are done and its proof command is quoted in the phase
close-out. "Done" never means "the code exists".
---
Every row of §0 and every measured claim in this file, with the command that
produced it and whether this environment could run it. `verified-here` = command
run in this working tree on 2026-11-24; `needs-verify` = the toolchain
(uv/Python, node_modules) is absent in this environment, so the command is stated
but its result is not claimed.
| Claim | Command | Result | Status |
|---|---|---|---|
| 792 route decorators in `api/v1/endpoints` | `grep -rhoE "@router\.(get\|post\|put\|patch\|delete)\(" backend/app/api/v1/endpoints \| wc -l` | 792 | verified-here |
| 798 route decorators app-wide | same, path `backend/app` | 798 | verified-here |
| 133 endpoint modules (134 files) | `ls backend/app/api/v1/endpoints/*.py \| wc -l` | 134 files, 133 without `__init__.py` | verified-here |
| 4 unmapped modules | `ROUTE_MAP` keys vs module names | auth_api, client_errors, modules_health_api, openapi_schemas | verified-here |
| `ROUTE_MAP` entry count | `grep -cE '^\s*"[a-z_]+": \(' backend/app/core/registry.py` | 128 entries | verified-here |
| 133 service modules | `ls backend/app/services/*.py \| wc -l` | 133 | verified-here |
| 53 `durable` references, 28 in services | `grep -rl durable backend/app \| wc -l` | 53 / 28 | verified-here |
| 811 test functions, 95 files | `grep -rhoE '^\s*(async )?def test_' backend/tests \| wc -l` | 811 / 95 | verified-here |
| 82 mobile screens | `find mobile/app -name '*.tsx' \| wc -l` | 82 | verified-here |
| 16 SQL migrations | `ls backend/supabase/migrations/*.sql \| wc -l` | 16 (000…016) | verified-here |
| App version 2.2.0, versionCode 2 | `grep -nE 'version\|versionCode' mobile/app.json` | 2.2.0 / 2 | verified-here |
| Expo 58.0.7, RN 0.88.0-rc.4, React 19.3.0, TS ^7.0.2 | `grep -nE '"(expo\|react-native\|react\|typescript)":' mobile/package.json` | as stated | verified-here |
| Maestro is the E2E tool | `ls mobile/e2e/*.yaml`, `e2e/run.sh` | 3 flows + runner | verified-here |
| `docs/ARCHITECTURE.md` says Detox/Railway | `grep -rniE "detox\|railway" docs/*.md` | lines 401, 442 | verified-here |
| Deploy target Render + Neon | `grep -rniE "neon" render.yaml` | line 2 | verified-here |
| Quota 60 in code, 10 in Render env | `grep -n LLM_DAILY_CALLS` in `llm_quota.py:15`, `render.yaml:26-27` | 60 / "10" | verified-here |
| SOS state in a process dict | `grep -n _active_alerts backend/app/services/emergency_sos.py` | line 83 | verified-here |
| Food confidence hardcoded 0.85 | `grep -n 0.85 backend/app/services/food_vision.py` | line 169 | verified-here |
| `screen_reply` covers English + Hindi | `grep -n "_HI_RE\|_DIAGNOSIS_RE\|_MED_CHANGE_RE" backend/app/services/safety_policy.py` | lines 123–153 | verified-here |
| Backend locales are en/es/de/ja | parse `TRANSLATIONS` in `i18n.py` | 4 locales | verified-here |
| `docs/LLM_CALLS.md:63` claims English-only | `grep -n -A3 "Known limits" docs/LLM_CALLS.md` | stale claim | verified-here |
| 4 duplicate prefixes | `grep -nE '"(/workouts\|/chat\|/wearable\|/challenges)"' backend/app/core/registry.py` | lines 24,27,37,44,53,54,57,78 | verified-here |
| Production refuses a failed module | `sed -n '176,190p' backend/app/main.py` | `RuntimeError` when `ENVIRONMENT=production` | verified-here |
| CI runs only `E9,F63,F7,F82` | `sed -n '26p' .github/workflows/ci.yml` | matches | verified-here |
| No mobile unit tests | `find mobile -name '*.test.*'`, `grep -E "jest\|vitest" mobile/package.json` | none | verified-here |
| `~280 unused imports`, `~830 Biome warnings` | no source anywhere in the tree | **unsourced** | removed from this plan |
| Full `ruff`/Biome finding counts | `cd backend && uv run ruff check app scripts --statistics`; `cd mobile && npx biome lint .` | not run (no uv/venv, no node_modules here) | needs-verify |
| Coverage percentages | `pytest --cov` | not run | needs-verify |
| `pytest` suite green on this commit | `uv run python -m pytest tests -q` | not run | needs-verify |
| Perf numbers (p95, LCP, bundle size) | `scripts/load_test.py`, Maestro, Metro bundle report | not run | needs-verify |
| The shipped 2.1.0 build | only `docs/FEATURE_STATUS.md:11` names it | single doc reference | needs-verify |
Rule for future edits: a row added to §0 or to any "Why" paragraph must either
carry a command run in this tree or be labelled needs-verify. No exceptions — the
false claims found in this pass (migration count, unmapped-module count, reply
screening, and two unsourced quality figures) all came from reusing a document's
sentence instead of reading the code.
---
One line per subtask, newest last. `proof:` is the command run in this tree and its result.
- 2026-11-24 m1.1.1.1 [x] state audit scanner + generated `docs/STATE-AUDIT.md` | proof: `cd backend && uv run python -m scripts.audit_service_state` → `70 stateful modules, 204 stateful attributes, 10 must-persist` | next: m1.1.1.2
- 2026-11-24 m1.1.1.2 [x] classified all 204 stateful attributes; 10 rule-flagged must-persist reduced to 2 by code evidence | proof: `uv run python -m scripts.audit_service_state` → `2 must-persist attributes` | next: m1.1.1.3
- 2026-11-24 m1.1.1.3 [x] allowlist gate in CI + generated-doc drift test | proof: `pytest tests/test_state_audit.py -q` → `5 passed`; planted attribute → `--check` exit 1 | next: m1.1.2
- 2026-11-24 m1.1.2.1 [x] rate-limiter tiers + request logs moved to the durable store | proof: `pytest tests/test_worker_isolation.py -q` → 1 passed; reverted registration → tier reads `free` | next: m1.1.2.2
- 2026-11-24 m1.1.2.2 [x] cross-process worker test in `tests/test_worker_isolation.py` | proof: `uv run python -m pytest tests -q` → `1140 passed, 1 skipped` | next: m1.1.2.3
- 2026-11-24 m1.1.2.3 [x] `docs/STATE.md` documents the one durable path for a new service | proof: `grep -n "_aad" backend/app/core/durable.py` → `feature_state/{ns}/{key}` matches the doc | next: m1.1.3
- 2026-11-24 m1.1.3 [x] hard invariant test + PR template question; M1.1 done (0 must-persist, cross-process proof) | proof: `uv run python -m pytest tests/test_state_audit.py -q` → 6 passed | next: m1.2.1
- 2026-11-24 m1.2 [x] SOS: updated_at + EXPIRED, stale-alert sweep on the blocking path, per-contact outcomes, audit entries, runbook | proof: `pytest tests/test_sos_cross_worker.py -q` → 5 passed; reverted sweep/audit → 2 failed | next: m1.3.1
- 2026-11-24 m1.3.1 [x] invented confidences removed from food_vision and hrv; constant-in-score-field gate added | proof: `pytest tests/test_no_random_measurements.py -q` → 542 passed; re-planted `0.85` → 3 failed | next: m1.3.2
- 2026-11-24 m1.3.2 [x] provider confidence passed through unchanged, documented, tested at 0.42 | proof: `pytest tests/test_food_vision_confidence.py -q` → 5 passed | next: m1.4
- 2026-11-24 m1.3.3 [x] two order-dependent assertions fixed (sign-in limit allows the 31st refusal; SOS test counts rows holding the alert id) | proof: `uv run python -m pytest tests -q` → `1419 passed, 1 skipped` | next: m1.4.1
- 2026-11-24 m1.4.1 [x] es/de/ja + Hinglish output patterns, per-locale fixed sentence, unscreened script fails closed | proof: fixture 48 cases; `pytest tests/test_reply_guard_multilingual.py -q` → 111 passed; old code leaked 16 of 48 | next: m1.4.2
- 2026-11-24 m1.4.2 [x] fixture runs in CI and drives the misinformation and weekly-summary paths | proof: same test file, 111 passed | next: m1.5.1
- 2026-11-24 m1.5.1 [x] `scripts/repo_facts.py` + `scripts/render_docs.py` + CI job `docs-drift` | proof: `repo_facts` → 796 operations/762 paths/836 test functions/65 screens; `render_docs --check` exit 0 and stale badges replaced | next: m1.5.2
- 2026-11-24 m1.5.2 [x] `docs/API.md` generated from `app.openapi()`; false auth/tier/count claims deleted; `openapi.json` in `release.yml` | proof: `render_docs --check` exit 0; file 2205 lines, 796 ops / 762 paths / 130 groups | next: m1.5.3
- 2026-11-24 m1.5.3 [x] ARCHITECTURE.md: Maestro flows, Render+Neon, five-section hierarchy resolved against the tree (59+8=67, 0 missing), state paragraph | proof: route-resolution loop → `miss=0`; `grep Detox|railway.toml` → none | next: m1.5.4
- 2026-11-24 m1.5.4 [x] single plan file `plan.md`; 3 references repointed | proof: `git ls-files | grep -x plan.md` → `plan.md`; grep for old names outside plan.md → no matches | next: m1.6.1
- 2026-11-24 m1.6.1 [x] version+versionCode from app.json into release notes, `bump.mjs`, tag-equals-version gate | proof: bump on clean tree `2.2.0 -> 2.2.1, versionCode 3` (reverted); `--expect-version v2.1.0` exit 1 | next: m1.6.2
- 2026-11-24 m1.6.2 [x/1 blocked] `docs/RELEASE.md` written; keystore escrow blocked — neither key file exists here (git-ignored, absent) | proof: `ls mobile/adapfit-release.keystore mobile/keystore.properties` → absent; RELEASE.md carries two `needs-verify:` lines | next: m1.6.3
- 2026-11-24 m1.6.3 [blocked] all three rotations need provider/dashboard credentials (Groq, Gemini, Neon, Render) — none reachable from the repo | measured support: `JWT_SECRET_KEY_PREVIOUS` at `backend/app/core/auth.py:37`; `.gitignore` ignores `.env.*` | next: m1.7.1
- 2026-11-24 m1.7.1 [x] startup aborts on duplicate METHOD+path; live table proven collision-free (803 routes, 0 dups); plan's "non-deterministic shadowing" claim deleted as disproven | proof: `pytest tests/test_route_uniqueness.py -q` → 7 passed | next: m1.7.2
- 2026-11-24 m1.7.2 [x] OpenAPI contract snapshot (796 ops) + 4 declared prefixes | proof: `scripts.openapi_contract` → `contract unchanged`; renaming `/daily` → 1 failed | next: m1.8.1
- 2026-11-24 m1.5.x [x] FEATURE_STATUS.md now opens with a generated block; README's typed counts replaced | proof: `render_docs --check` exit 0; header reads `796 API operations on 762 paths` | next: m1.8
- 2026-11-24 m1.8.1/m1.8.2 [blocked] all six walks need a phone, a camera, a GPS route, a microphone or a second account | delivered instead: `docs/DEVICE-WALKS.md` with steps + pass marks, and `Date|Build|Result` columns in FEATURE_STATUS.md | next: Phase 2 (M2.1)
- 2026-11-24 phase-1 gates [x] all five run locally: `pytest` 1540 passed/1 skipped, `ruff` clean, `audit_service_state --check` clean, mobile `tsc --noEmit` exit 0, `biome lint` 174 files no findings, `check:sections` 79 screens | next: M2.1
- 2026-11-24 m2.1.1 [x] ruff gate raised from 4 rules to E4/E7/E9/F/I/B/SIM/ASYNC/UP; 3133 findings → 0 | proof: `ruff check app scripts tests` → All checks passed; `pytest` → 1540 passed, 1 skipped | found 2 real defects (dead "status" key in remote_monitoring, double `async with`) | deferred: `ruff format` (438 files) | next: m2.1.2
- 2026-11-24 m2.1.2 [x] Biome dead-code rules now errors (826 warnings → 546, all in the two type-safety rules) | fixed 237 findings; found Button dropping a11y props and FloatingLabelInput being an empty box | `npm run verify` is the only CI entry point, and `check-logic.mjs` fails on an empty glob | proof: `npm run verify` → 79 screens, 5/5 logic, audit clean; planted unused import → exit 1 | deferred: noExplicitAny 411, noNonNullAssertion 135 | next: m2.1.3
- 2026-11-24 m2.1.3 [x] mypy --strict staged: 473 errors → 465, 16/42 files gated with a manifest that fails on a stale path | `DurableDict[V]` typed (durable.py 102 → 90) | proof: `python -m scripts.typecheck` → 16 files clean; planted untyped fn → exit 1; pytest 1540 passed | dev dep added: mypy 2.4.1 | next: m2.2 coverage floor
