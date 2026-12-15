# Changelog

## 2.2.2 — 2026-12-15

- Release image name lowercased so the backend image publishes
- Android versionCode: 4

## 2.2.1 — 2026-12-15

- Health Connect sync survives a corrupt stored changes token by resyncing in full
- Mobile dependencies aligned with Expo SDK 58; expo-modules-core patch carried to 58.2.2
- Admin users table escapes user-chosen fields
- Windows release builds use short CMake paths and CMake 4.1.2 for the app module
- Android versionCode: 3

One entry per release, newest first. `node mobile/scripts/bump.mjs` writes the
heading, the date, the message and the Android versionCode; do not edit a
published entry — a release is immutable once its tag exists.


## Unreleased (v2.2.0..HEAD)

### Milestones

- m3.2.3: group the 132 services into five domains behind shims (71acffc)
- m2.1.3: staged mypy --strict gate with a manifest that cannot shrink (71b221a)
- m2.1.2: make the mobile dead-code rules blocking and put CI behind one command (2a47b48)
- m2.1.1: raise the backend lint gate from 4 rules to a defect-catching set (71c1ffc)
- m1.8: write the device walks down, since they cannot be walked here (bb8fe30)
- m1.7: refuse a duplicate route, freeze the contract (62fbefd)
- m1.6.3: rotation recorded as blocked, with what the code supports (50f5c4e)
- m1.6.2: a release page that matches the build (1c732fa)
- m1.6.1: one version, one changelog, one tag check (c15df29)
- m1.5.2: generate the API reference from the schema (ac89766)
- m1.5.1: one generated source for every number the README quotes (f4664a6)
- m1.4: screen generated text in every language the app ships (794a41a)
- m1.3.3: fix two assertions that only held in isolation (709e0f3)
- m1.3: report a confidence only when something measured one (2da84c9)
- m1.2: make the SOS path auditable and closable (7644d6e)
- m1.1.3: make process-only user state impossible to merge (46654c7)
- m1.1.2.3: document the one durable path for service state (c94e047)
- m1.1.2.1: keep rate-limit tiers and request logs across processes (09c54cc)
- m1.1.1.3: gate new process-only state in CI (9d51b5e)
- m1.1.1.2: classify every stateful attribute, record the judgement calls (be9dd0e)
- m1.1.1.1: state audit scanner and generated doc — 70 stateful modules, 10 must-persist (2e1061b)

### Other

- docs and CI: write down what the hardening now enforces
- mobile: stable stack, three missing screens, and checks that hold them
- w2/w3: close the hardening gates and the safety gaps they exposed
- phase 1: close the gates and correct the screen count
- m1.5.3/m1.5.4: architecture doc from the tree, one plan file

## Unreleased — hardening (plan W2/W3)

- Coverage ratchet in CI with 100% branch floors on the four safety modules;
  mutation scores published in `docs/TESTING.md`.
- API↔mobile contract: generated fixtures and types, and a path check that fails
  on a call to a route the API does not serve.
- Android e2e job (emulator, release APK, live backend) with testID-targeted
  Maestro flows, screenshot artifacts and a cold-start budget.
- Supply chain: digests pinned, Dependabot with gated patch auto-merge, gitleaks,
  licence policy, SBOM + keyless cosign on release, distroless-style read-only
  container with a vision smoke test.
- Observability: `/health/live`, `/health/ready`, request ids end to end, hot-route
  histograms, SLO document and burn-rate rules.
- Privacy: erasure cascade for every `user_id` table, consent/guardian/deletion
  refusal proofs, sharing gate prefix fix, LLM quota proof.
- Stack: React Native 0.88.1 (stable) and Expo 58.0.26, `expo-doctor` clean;
  Gemini model ids moved into config; `src/` installed as a package and the
  `sys.path` hack removed; routing made declarative.
- Performance: per-check-in decision cache, page-size caps on 27 endpoints, gzip
  assertions, bundle budget.
- Safety: reply screening now catches report-shaped diagnoses in English, emergency
  claims, and a 4×20 adversarial corpus per clinical-adjacent feature.
- Docs: `docs/STACK.md`, `docs/ONBOARDING.md`, `docs/TESTING.md`, four
  `docs/method/*.md` files; Makefile for the common commands.

## 2.2.0 — 2026-11-24

- Current shipped version: versionCode 2. Recorded here retroactively so the
  release workflow has an entry to quote; see `git log` for what it contains.
