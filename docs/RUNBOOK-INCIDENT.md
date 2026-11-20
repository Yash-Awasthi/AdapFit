# Incident response runbook

Five phases. Every phase names who does it and where the evidence goes. The
obligation clock under the DPDP Act 2023 starts at *detection*, not at the fix.

## Roles

| Role | Held by | Decides |
|---|---|---|
| Incident lead | engineering owner (one named person per rotation) | severity, whether to notify, when to close |
| Operator | whoever is on call | deploys the fix, rotates keys, restores backups |
| Communications | product owner | user-facing wording, status page, regulator notice |
| Scribe | any engineer | timeline file, decisions, timestamps (UTC) |

Only the incident lead declares an incident over. The scribe keeps
`docs/incidents/YYYY-MM-DD-<slug>.md` from the first minute.

## 1. Detect

Sources, in the order they normally fire:

- `/health/ready` non-200 for two minutes → alert (`ops/prometheus/adapfit-slo-rules.yml`).
- `adapfit_slo_*` rule firing: error ratio, latency, LLM fallback rate.
- A user report with a `request_id`.
- Dependabot or Trivy advisory for a shipped package.

Record the first signal, its timestamp and the exact text in the timeline.

## 2. Contain

| Situation | Action |
|---|---|
| Credential or key exposed | Rotate it: `JWT_SECRET_KEY` → move the value to `JWT_SECRET_KEY_PREVIOUS` and set a new current key; provider keys → rotate in the console and update Render env. Do not wait for the fix. |
| Bad deploy | Roll back in Render to the previous image digest (release notes carry the digest). |
| Data leak through one endpoint | Disable the route (`API_DISABLED_ROUTES`) or gate it behind `AUTH_DISABLED=false` plus a maintenance deploy. |
| Abuse / spam wave | Lower the community-write bucket (`app/core/rate_limiter.py`) and deploy; block the account through `/api/v1/community/block/{id}` policy. |
| Database corruption | Stop writes, restore into a scratch branch, verify with `docs/RUNBOOK-RESTORE.md`, then switch the connection string. |

Containment may lose data; say so in the timeline before doing it.

## 3. Notify

- **Users affected**: within 72 hours of detection, as DPDP requires. The
  communications owner writes it; the incident lead approves. Include: what
  happened, what data was involved, what the user should do, what we changed.
- **Regulator**: the Data Protection Board of India, through the same 72-hour
  window, when the incident is likely to cause harm. Legal review before sending.
- **Processors**: if a model provider or host is implicated, notify the account
  contact in writing.

The notification text is stored with the incident file. Do not paraphrase what
happened in a way that shrinks the scope.

## 4. Fix

- Fix forward with a test that fails on the old behaviour (a regression test is
  part of the fix, not a follow-up).
- Deploy during the incident window, not a change freeze; the incident lead
  approves.
- Verify with the same signal that detected the incident, and with
  `npm run verify` plus `pytest` on the backend.

## 5. Postmortem

Within 5 working days:

- Timeline (detected, contained, notified, fixed, closed — UTC).
- Blast radius: how many accounts, which fields, for how long.
- Root cause stated as a mechanism, not "human error".
- Three actions with owners and dates; at least one is a test or an alert, not a
  document.
- Link the incident file from `docs/SECURITY.md`.

## Severity

| Severity | Definition | Response |
|---|---|---|
| SEV-1 | Data of more than one account exposed, or the service is down | Page immediately, notify within 72h |
| SEV-2 | One account affected, or a feature is wrong but safe | Same day |
| SEV-3 | Degraded performance, no data risk | Next working day |
| SEV-4 | Cosmetic or single-user inconvenience | Normal backlog |

## Rehearsal

Once per quarter, run a table-top exercise using a real recent alert: the lead
reads the signal, the operator performs containment in a scratch environment, and
the scribe writes the timeline. The exercise date goes in the review log of
`docs/THREAT-MODEL.md`.
