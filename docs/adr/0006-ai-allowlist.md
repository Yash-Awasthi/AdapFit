# 0006 — Allowlisted model providers, server-side only

## Context

The app talked to a model provider directly from the phone, with the key compiled
into the bundle. Anyone who unzips an APK can read it. Providers also differ in
retention and in whether they accept datacenter IPs.

## Decision

- One allowlist of providers (`app/core/config.py`), one client (`app/services/gemini.py`
  with an ordered fallback list), and every call goes through the server.
- The direct-from-phone path is deleted, not hidden: `mobile/src/services/directLlm.ts`
  no longer exists, and a CI grep fails a build containing an `EXPO_PUBLIC_*` key.
- A per-account daily quota (`app/core/llm_quota.py`) bounds cost, and the quota
  value is logged at startup.
- A session-only BYOK key in the developer settings lets an engineer try a key
  without a server deploy; it lives in memory and never ships.

## Consequences

- The app needs the server to use AI; the offline path is a deterministic fallback.
- Adding a provider means a config entry and a fallback order, plus a consent and
  retention review in `docs/LLM_CALLS.md`.
- Prompt contents are our responsibility; see `docs/THREAT-MODEL.md` §3.

## Revisit if

- A provider accepts datacenter IPs (the original reason for the on-device path)
  **and** there is a way to issue per-user keys.
