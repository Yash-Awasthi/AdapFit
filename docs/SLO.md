# SLOs and the error budget (plan m2.5.2)

One page, because an SLO nobody can find is a slogan. Every number here is
measured from `/metrics`; the route histograms are the four names listed in
`backend/app/core/metrics.py` (`checkin`, `decision`, `generate`, `complete`).

## Service level objectives

| SLO | Target (30 days) | Measured by |
|---|---|---|
| Availability — a request that is not a 5xx | **99.5%** | `http_requests_by_status_total` vs `http_requests_total` |
| Read p95 — check-in read, decision `GET /api/v1/decision/today` | **≤ 400 ms** | `route_decision_duration_seconds` |
| Check-in p95 — `POST /api/v1/recovery` | **≤ 600 ms** | `route_checkin_duration_seconds` |
| Workout generation p95 — `POST /api/v1/workouts` | **≤ 4 s** | `route_generate_duration_seconds` |
| Workout completion p95 — `PATCH /api/v1/workouts/{id}` | **≤ 2 s** | `route_complete_duration_seconds` |
| AI error rate — model call failed and the fallback taken | **< 2%** | `ai_llm_calls_total` vs `errors_total{label="llm_…"}` |

The two AI-path budgets that are *not* availability SLOs — a chat answer in 2 s
and a photo answer in 8 s — are enforced per call site (m3.3.3) and recorded in
`docs/PERF.md`, not here.

## Error budget

99.5% monthly = **3h 36m** of allowed unavailability in a 30-day month
(0.5% of 43,200 minutes). The budget is computed on requests, not minutes, so a
partial outage of a hot route burns it faster than the clock does.

| Budget consumed | What happens |
|---|---|
| < 50% | normal: ship features, no review needed |
| 50–75% | the next deploy needs a rollback plan in the PR (the template already asks) |
| 75–100% | feature work pauses; only reliability fixes and the postmortem actions merge |
| exhausted | freeze deploys except fixes to the burn; an incident review is due within 5 working days |

Burn rate is measured over **1h** (fast burn, 14.4× = 2% budget) and **6h**
(slow burn, 6× = 5% budget). Both alert to the on-call email.

## Where the alerts live

`ops/prometheus/adapfit-slo-rules.yml` holds the recording and alerting rules.
Point Prometheus at `/metrics` with the bearer token from `METRICS_TOKEN`
(production answers 404 without it — see `app/core/config.py`), and Alertmanager
at the email receiver named in the plan (`Alertmanager` config lives with the
deployment, not in the repo, because it carries the address).

## What breaks this page

- A metric renamed without this file changing. `tests/test_metrics_hot_routes.py`
  fails when a histogram name or a hot route mapping changes.
- A bucket boundary that cannot measure the budget. The same test asserts a
  decision bucket at or below 600 ms.
- The `SLO` table and the rules drifting apart: every alert expression below
  names the SLO it guards in its comment.
