# 0005 — The wellness line

## Context

Several features sit near medicine: cardiac rehab, skin photos, genomics,
symptom checks. The regulatory position differs between "wellness" and "medical
device" (India: Medical Devices Rules 2017; telemedicine: 2020 guidelines), and a
single sentence of over-claiming moves the product across the line.

## Decision

The app is wellness software. It may report what the user's data shows, offer
general guidance, and tell the user when to see a professional. It does not
diagnose, does not output a probability of disease, and every clinical-adjacent
feature has a `docs/method/*.md` page stating what it must never say and the
referral rule (professional kind, timeframe, trigger threshold).

The screening that enforces this at runtime is `app/services/safety_policy.py`,
with an adversarial corpus in `backend/tests/test_feature_adversarial.py`.

## Consequences

- A feature that needs a diagnosis is not built, no matter how easy it is.
- Every reply that mentions a condition carries a referral or a refusal.
- Marketing copy is constrained by the same line; see `docs/PRODUCT_SCOPE.md`.

## Revisit if

- A feature is registered as a medical device on purpose, with the quality system
  that implies. That is a different product decision, not a copy change.
