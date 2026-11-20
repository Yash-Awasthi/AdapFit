# Stack

The versions the app is built and shipped with, recorded so an upgrade is a
decision with a diff, not a surprise (plan m3.1.1/m3.1.2).

Last recorded: 2026-11-24 (HEAD `71b221a` + this branch).

## Matrix

| Piece | Version | Set by |
|---|---|---|
| Expo SDK | `58.0.26` | `mobile/package.json` |
| React Native | `0.88.1` (stable) | `mobile/package.json` |
| React | `19.3.0` | `mobile/package.json` |
| TypeScript | `7.0.2` (excluded from SDK validation) | `mobile/package.json` |
| Node (CI and EAS) | `24` | `.github/workflows/ci.yml`, `.github/workflows/release.yml` |
| Node (this machine) | `26.8.1` | — |
| Python | `3.14` (`uv python pin`) | `.python-version`, `backend/pyproject.toml` |
| FastAPI | `0.143.0` | `backend/pyproject.toml` |
| Pydantic | `2.14.1` | `backend/pyproject.toml` |
| numpy / OpenCV / MediaPipe | `2.5.4` / `5.0.0.93` / `1.1.0` | `backend/pyproject.toml`, move as a set |
| Android `minSdk` / `compileSdk` / `targetSdk` | `26` / `37` / `35` | `mobile/app.json` → `expo-build-properties` |
| Android Gradle Plugin | supplied by Expo SDK 58 at `expo prebuild` | not checked in; `mobile/android` is generated |
| Base images | `python:3.14-slim`, `uv:0.13.0`, `pgvector/pg17` | `Dockerfile`, `docker-compose.yml`, pinned by digest |

`expo-doctor` and the two dependency gates (`npm audit` through
`mobile/scripts/audit-gate.mjs`, `pip-audit`) are the authority; this table is
the human-readable summary.

## Upgrade order

One hop per PR, in this order, because each later hop assumes the earlier one is
green:

1. **React Native stable.** Replace the `-rc` line when 0.88.0 ships, or move to
   the stable line Expo SDK 58 documents. Gate: `npm run verify`, then Maestro
   `mobile-e2e` on the emulator (the label `e2e` on the PR) plus one physical
   Android 16 device.
2. **Expo SDK.** `npx expo install expo@^59 --fix`, then `npx expo-doctor` and
   `npx expo prebuild --clean`. Gate: same as above; the prebuild diff is
   reviewed for manifest and permission changes.
3. **React.** Whatever the upgraded SDK pairs with; never bump React alone.
4. **TypeScript.** One major at a time; the mobile `tsc --noEmit` already runs in
   CI and is the gate.
5. **Node LTS.** Update both workflows together; `npm ci` proves the lock.

Backend hops are independent of the mobile chain: web (`fastapi`, `uvicorn`),
data (`asyncpg`, `pgvector`), ML (`numpy`/`opencv`/`mediapipe` as one hop, gated
by `tests/test_stack_pins.py`), tooling (`ruff`, `mypy`, `pytest`).

## Known deltas from stable

- The RN/Expo patch hop happened on this branch: `expo install --fix` could not
  run under npm 11 (`--allow-scripts` is rejected in project installs), so the
  versions it listed were installed explicitly, then `expo-doctor` reported
  `20/20 checks passed` and `npm run verify` was green. A device walk is still
  owed for the native jumps (reanimated 4.7.1, gesture-handler 3.3, screens
  4.30) — the `e2e` label on a PR runs it.
- `targetSdk 35` while `compileSdk 37`: Play requires the target to be at most one
  year behind; revisit at the December 2026 deadline.
- `enableMinifyInReleaseBuilds: false`: R8 is off so a stack trace from the field
  is readable. Revisit once the crash reporter is wired to a mapping upload.
