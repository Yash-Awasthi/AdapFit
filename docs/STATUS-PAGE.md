# Status page and public changelog

**Status:** the SLO rules and health endpoints exist; a hosted status page is a
decision about where it lives, not a code problem. Until it is hosted, the
operator-facing answer is `/health/ready`, the burn-rate alerts in
`ops/prometheus/adapfit-slo-rules.yml`, and this page.

## What a status page must show

| Signal | Source | Threshold to show "degraded" |
|---|---|---|
| API availability | `/health/ready` probe from an external checker | 2 failures in 3 minutes |
| Decision latency p95 | `adapfit_http_request_duration_seconds` | above 800 ms for 10 minutes |
| AI fallback rate | `adapfit_ai_llm_fallbacks_total` | above 10% for 15 minutes |
| Database | readiness probe includes a query | any 503 |

## Public changelog

`CHANGELOG.md` is the source. The public page is generated from tags, never
edited by hand, so a release note that exists internally exists publicly:

```sh
node scripts/changelog.mjs            # preview from the last tag
node mobile/scripts/bump.mjs --help   # the release that writes the tag
```

## What not to publish

- customer counts, revenue or incident details that identify a person;
- any health information, even aggregated from demo accounts;
- a promise of uptime the SLO document does not make.
