# Pricing

**Status: nothing is sold.** Every feature in `PRODUCT_SCOPE.md` is free, the
entitlement model ships with an empty `PLUS` set, and `/billing/restore` says so
rather than pretending a purchase happened. This page exists so that the first
paid feature is a decision, not an accident in an endpoint.

## Decision record

| Question | Answer | Owner | Date |
|---|---|---|---|
| Is the app paid today? | No. Free until this table is filled in by the owner. | — | — |
| Which tier unlocks anything? | `plus` is modelled and empty. | — | — |
| Play payments profile | The Play Console account owner must create the payments profile before any product id exists. | — | — |
| Refund policy | Must match Google Play's policy; India DPIIT/Consumer Protection (E-Commerce) Rules also apply. | — | — |
| Trial | Not decided. | — | — |

## Constraints the decision has to respect

- **Health data is never a pricing input.** DPDP 2023 consent for health data does
  not cover marketing or pricing use; the entitlement check reads the plan only.
- **Safety features are free forever.** Crisis lines, emergency triage, data
  export and account erasure are in `FREE` in `app/core/entitlements.py` and a test
  keeps them there.
- **No dark patterns.** No countdown timers, no pre-ticked consent, no paywall in
  front of a screening that has already shown a red flag.
- **One product id per tier**, verified server-side. A client-side "purchased"
  flag is a claim, not a receipt.

## Proposed tiers (not approved, not implemented)

| | Free | Plus (proposed) |
|---|---|---|
| Today, workouts, check-ins | Yes | Yes |
| Trends and export | Yes | Yes |
| Safety, crisis, erasure | Yes | Yes |
| Advanced plans, coach depth | Basic | Deeper |
| Price | ₹0 | Undecided; record INR tiers here before shipping |

## When this changes

1. Fill the decision record above with the owner and date.
2. Add the product id to the Play Console and to server config, never to the app bundle.
3. Move exactly the approved features from `FREE` to `PLUS`; the test in
   `backend/tests/test_entitlements.py` fails if safety, export or erasure move.
4. Raise the client `versionCode`, ship the paywall behind a feature flag with a
   removal release (see `app/core/feature_flags.py`).
