# 0002 — Render for the API

## Context

The service is a FastAPI container with a Postgres add-on. The alternatives were
a PaaS, a Kubernetes cluster, or a single VM. The team is small, and the release
afternoon is better spent on the app than on a control plane.

## Decision

Render hosts the API with a health check on `/health/ready`, a single region, and
deploys from the image digest recorded in the GitHub release.

## Consequences

- No autoscaling knobs to tune; capacity is the instance size.
- Request IDs, health checks and log streaming come from the platform.
- **Known limitation**: a Render instance restarts on deploy, so in-process caches
  and durable dicts must survive (`app/core/durable.py`) or be disposable.

## Revisit if

- Latency to Indian users becomes the top complaint and a closer region is needed.
- A second service (worker, scheduler) needs private networking the platform cannot give.
