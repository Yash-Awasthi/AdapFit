## What changed

<!-- One paragraph. Link the plan item (m1.2.3) or the issue. -->

## Check run

- [ ] `npm run verify` (mobile) — paste the last line
- [ ] `pytest` (backend) — paste the summary line
- [ ] `python -m scripts.coverage_gate coverage-summary.json` — paste the number

## Risk

- [ ] No user-visible behaviour change
- [ ] User-visible change (describe who sees it and what they see differently)
- [ ] Touches safety, privacy, auth, crypto, rate limits or migrations (CODEOWNERS review required)
- [ ] Touches the release path (image, keystore, CI workflow)

## Rollback

<!-- The exact command or action that returns production to the previous state.
     "Revert the PR" is acceptable only when the change is not a migration. -->

## Evidence

<!-- For a plan item: the `verified-here:` command and its real output.
     For a bug fix: the test that fails on the old code. -->
