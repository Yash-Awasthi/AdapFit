# Onboarding

Fresh clone to a running app, ten steps. Every command shows what success looks
like, so a wrong turn is visible where it happens (plan m3.4).

The reference machines are Windows 11 + Git Bash and Ubuntu 24.04. Android only;
iOS needs a Mac (see `docs/PLATFORM-PARITY.md`).

## 0. Tools

```sh
git --version          # any
node --version         # v24.x (CI pins 24; 26 also works)
npm --version          # 11.x
uv --version           # 0.13+   (winget install astral-sh.uv / curl -LsSf https://astral.sh/uv/install.sh | sh)
```

Docker Desktop is optional and only needed for `make dev` against real Postgres.

## 1. Clone and enter

```sh
git clone https://github.com/yash-awasthi/AdapFit.git
cd AdapFit
```

Expected: `plan.md`, `backend/`, `mobile/`, `src/` at the top level.

Install the commit-message hook once per clone (the plan requires Conventional
Commits, and `m2.3.1:`-style milestone subjects are accepted too):

```sh
git config core.hooksPath .githooks
node scripts/check-commit-msg.mjs --self-test
```

Expected: `check-commit-msg: 5 valid, 5 rejected`.

`make changelog` regenerates the Unreleased section of `CHANGELOG.md` from the
commits since the last tag; hand-written release sections above it are left alone.

## 2. Backend dependencies

```sh
cd backend
uv sync
```

Expected: ends with `Installed 147 packages` (the count moves), including
`adapfit-src==0.1.0 (from file:///.../AdapFit)`. That last line matters: the
repo-root `src/` is installed as a package, which is why the API needs no
`sys.path` tricks.

## 3. Backend tests

```sh
uv run python -m pytest tests -q
```

Expected: `1780 passed, 1 skipped` in about 90 seconds (the numbers move). If a
test fails with `KeyError` inside `safety_policy`, check
`git status backend/app/services/safety_policy.py` — a mutation run can leave a
mutated copy behind.

## 4. Run the API

```sh
uv run uvicorn app.main:app --reload --port 8000
```

Expected log lines:

```
Registered 131 endpoint modules (2 skipped, 0 failed)
LLM daily quota: 60 calls/account (LLM_DAILY_CALLS)
Uvicorn running on http://127.0.0.1:8000
```

Then, in another terminal:

```sh
curl -s localhost:8000/health/ready
```

Expected: `{"status":"ready","checks":{...}}`. `503` means the database is not
reachable or migrations are behind — fine for a local run without Postgres, but
the app then keeps state in memory.

## 5. Mobile dependencies

```sh
cd mobile
npm ci
```

Expected: `added N packages` and no `EBADENGINE` warnings (Node 24).

## 6. Mobile checks

```sh
npm run verify
```

Expected, in order: `tsc` silent, biome `Checked 185 files`, `sections ok`,
`6/6 logic checks passed`, `every called path exists in the contract`,
`npm audit: no unaccepted high or critical advisories`.

## 7. Start the app

```sh
npx expo start --android
```

Expected: Metro starts, the APK installs on the emulator or a USB device, and the
app opens on the Today tab. It talks to `http://10.0.2.2:8000` on an emulator or
`http://localhost:8000` on iOS; a physical phone needs
`EXPO_PUBLIC_API_URL=http://<your-LAN-IP>:8000 npx expo start`.

## 8. Create an account

In the app: **Create Account** → any email → password ≥ 8 characters → consent
switch on → **Create Account** → onboarding (Fitness → sex → Phone Only →
activity → **Start Using AdapFit**).

Expected: the Today tab shows a check-in card. If the API is down the card says
so instead of spinning forever.

## 9. Demo data (optional)

With the backend running:

```sh
cd backend && uv run python scripts/seed_demo.py
```

Expected: `Seeded 28 recovery logs`, `Seeded workouts ...`, `Seeding complete.`
The same data is available in-process at `POST /seed-demo` (user `demo_user`).

## 10. The full gate

```sh
make verify     # or the individual commands in step 6 plus backend lint
```

Expected: exit 0. CI runs the same commands; `.github/workflows/ci.yml` is the
source of truth if these docs and the workflow disagree.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: src` | `uv sync` ran before the root project existed | `cd backend && uv sync --reinstall-package adapfit-src` |
| `address already in use` on 8000 | an old uvicorn | `make dev` publishes the API on 8010 instead |
| Metro cannot reach the API on a phone | loopback is the phone itself | set `EXPO_PUBLIC_API_URL` to the machine's LAN IP |
| `expo-doctor` complains about versions | package.json drifted from the SDK | `npx expo install --check`, then install the listed versions |
| Maestro cannot find a screen | stale build or a copy change | `mobile/e2e/run.sh` reinstalls the APK; targets are testIDs |
