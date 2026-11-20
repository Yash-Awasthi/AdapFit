# Threat model

Scope: the AdapFit mobile app, the FastAPI service, its Postgres database, the
model providers it calls, and the push/notification path. Reviewed quarterly;
the review date and owner are recorded at the bottom.

Method: STRIDE per trust boundary. Each row names the control that exists in this
repository (file path) and the residual risk that the control does not cover.

## Trust boundaries

| # | Boundary | What crosses it |
|---|---|---|
| 1 | Phone ↔ API | Check-ins, workouts, health data, auth tokens |
| 2 | API ↔ Postgres / object storage | Every stored record, including health values |
| 3 | API ↔ model providers | Chat text, prompts, sometimes user notes |
| 4 | API ↔ other users' phones | Community feed, circles, family sharing |
| 5 | Operator ↔ production | Deploys, env vars, logs, backups |
| 6 | Store ↔ app | The APK/AAB bundle itself |

## 1. Phone ↔ API

| Threat | Control | Residual |
|---|---|---|
| Spoofing a user | JWT with rotating key ring (`app/core/crypto.py`, `JWT_SECRET_KEY_PREVIOUS`), per-email lockout in `UserManager` | A stolen unlocked phone is an authenticated user |
| Tampering with a request body | Pydantic models on every route; `InputSanitizationMiddleware` | Free-text fields are screened, not certified |
| Repudiation of a destructive action | `app/core/audit.py` records export, erasure, report, block | Audit retention is 400 days, then gone |
| Information disclosure over the wire | HTTPS only (Render), HSTS in `SecurityHeadersMiddleware` | A user on a corporate MITM proxy can be intercepted |
| Denial of service | Token buckets per caller class (`app/core/rate_limiter.py`), 20 POST/min for community writes | Distributed attacks from many addresses are not stopped locally |
| Elevation of privilege | Ownership checks in each endpoint (a `user_id` in a URL is checked against the token) | A missed check is a bug class, not a design gap; see `tests/test_erasure_coverage.py` and the two-account tests |

## 2. API ↔ storage

| Threat | Control | Residual |
|---|---|---|
| Disclosure of a database dump | Column-level encryption for sensitive health values (`app/core/encryption.py`), Neon at-rest encryption | A key held in the same environment as the database |
| Tampering with history | Append-only audit ledger; erasure ledger replay tested in `docs/RUNBOOK-RESTORE.md` | An operator with DB credentials can still edit rows |
| Repudiation of a delete | Erasure ledger records the request before the data is removed (`app/core/privacy.py`) | Ledger holds a digest of the user id, not the id itself |
| Data kept longer than needed | Per-table retention with one enforcing job (`app/core/retention.py`), audit purge in `app/core/audit.py` | **Not covered**: rows in tables no service owns, e.g. ad-hoc SQL |

## 3. API ↔ model providers

| Threat | Control | Residual |
|---|---|---|
| Health data leaking to a provider | Reply guard and prompt composition send scores and counts, not raw records (`app/services/reply_guard.py`); consent gate in `tests/test_llm_consent_gate.py` | A provider still sees whatever the prompt contains |
| Provider key theft from the app | No key in the bundle: the direct-to-provider path was deleted (`mobile/src/services/api.ts`); a session-only BYOK key lives in memory (`devSettings`) | A rooted phone can read process memory during a session |
| Model output used as medical advice | Safety screening before send (`app/services/safety_policy.py`), fixed safety answer, adversarial corpus in `tests/test_feature_adversarial.py` | Screening is pattern-based; novel phrasing can pass |
| Cost/abuse amplification | Per-account daily quota (`app/core/llm_quota.py`), per-caller buckets, circuit breaker (`app/core/circuit_breaker.py`) | Quota is per account, so many accounts are many quotas |

## 4. API ↔ other users

| Threat | Control | Residual |
|---|---|---|
| A blocked person still reaching the user | One block list read by feed, comments and circles (`app/api/v1/endpoints/community.py`, `app/services/peer_support.py`) | Direct messages do not exist yet; when they do, they must read the same list |
| Harassment in a circle | Report with a mandatory reason, deduplicated per (reporter, reported, circle) | A moderator must act; the app only records |
| Family member seeing more than granted | Per-category permissions, default deny (`app/api/v1/endpoints/family_network_api.py`) | A second account is needed to exercise the matrix; see `docs/DEVICE-WALKS.md` §6 |
| De-anonymising a circle post | Anonymous name only, `author_id` stripped from every response, member ids never listed | Post timing and style can still identify a person |

## 5. Operator ↔ production

| Threat | Control | Residual |
|---|---|---|
| A secret in git | `gitleaks` pre-commit + CI job, `.gitleaks.toml` allowlist limited to fixtures | A secret pasted into an issue is not scanned |
| A dependency with a known exploit | Dependabot (5 ecosystems), `audit-gate.mjs`, Trivy image scan | A zero-day in a transitive package between scans |
| A container escaping its file system | Read-only root, `no-new-privileges`, non-root user (`Dockerfile`, `docker-compose.yml`) | Docker itself is the isolation boundary |
| Supply-chain substitution | Digest-pinned base images, SBOM published per release, cosign signature | The signing identity is the CI workflow, not a person |

## 6. The bundle

| Threat | Control | Residual |
|---|---|---|
| Reading a secret out of the APK | Build-time grep gate (`mobile/package.json` step in CI: `EXPO_PUBLIC_.*KEY\|SECRET`) | An obfuscated value could still be found by hand |
| Modifying the app | Release keystore, Play App Signing | Sideloaded builds are out of scope |

## Out of scope, stated plainly

- Physical access to an unlocked phone.
- A malicious OS or root certificate on the device.
- The provider's own handling of prompts after they are sent.
- Email deliverability and the mail provider's security.
- Anything requiring a second account or hardware: those rows are checked by hand
  with `docs/DEVICE-WALKS.md` and are marked BLOCKED in `plan.md` until done.

## Review log

| Date | Reviewer | Changes |
|---|---|---|
| 2026-10-05 | engineering | Created with the hardening plan; added the single block list and the retention job |
