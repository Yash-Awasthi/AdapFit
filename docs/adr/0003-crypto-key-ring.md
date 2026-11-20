# 0003 — Versioned key ring for encryption and JWT

## Context

Rotating a key without breaking existing rows or sessions is the part of key
management that usually gets skipped until it hurts. Two things depend on it:
encrypted health columns and access tokens.

## Decision

`app/core/crypto.py` holds a ring: a current key plus previous keys, selected by
version. New writes use the current key and record the version; reads try the
version in the record. `JWT_SECRET_KEY_PREVIOUS` lets tokens signed by the old key
verify while new ones use the new key. The readiness probe fails when the ring is
unusable.

## Consequences

- Rotation is: add the previous value, set the new value, deploy, wait, remove.
- Old ciphertext stays readable until it is re-encrypted or the key is dropped.
- Losing the ring loses the data: the keys are in the password manager and in
  Render's env, not in git.

## Revisit if

- A managed KMS can be used from the deployment region at acceptable latency.
