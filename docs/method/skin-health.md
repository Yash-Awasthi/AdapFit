# Skin health and lesion photographs

**Status:** wellness feature. It helps a person track a lesion over time and
decide whether to see a dermatologist. It does not diagnose skin cancer and does
not produce a probability of disease.

## Who it is for

Anyone who wants a dated record of a mole, rash or wound, with the ABCD rule as a
prompt for what to mention to a clinician.

## Inputs

| Input | Source | Notes |
|---|---|---|
| Photograph | camera or library | lit, in focus, same distance as the previous photo |
| Body site | picker | free text is not accepted |
| Size reference | optional coin-sized marker | without it, diameter is reported as "not measured" |
| Symptoms | itching, bleeding, growth | yes/no, no severity score |

## Output

A per-lesion card with four observations (asymmetry, border, colour variation,
diameter when a reference exists), the date, and the change since the previous
photo. The card labels each observation **"what to mention"**, never "score", and
carries no percentage.

## Method

1. Reject a photo without a body site or with a resolution below 640×480.
2. Compute the ABCD observations per lesion with the reference frame captured in
   the first photo; a change of lighting is flagged, not silently accepted.
3. Compare with the oldest and newest photo of the same lesion and show the two
   side by side.
4. Never rank lesions against each other and never hide a lesion behind a
   summary count.

## What it must never say

No "this is melanoma", no "benign", no "low risk", no probability. The screen adds
the fixed referral sentence when a model reply drifts into diagnosis
(`screen_reply`, `backend/tests/test_feature_adversarial.py`).

## Referral rule

| Trigger | Who | How soon |
|---|---|---|
| A lesion that is new, changing, bleeding or not healing after 4 weeks | Dermatologist | within 2 weeks |
| Dark streak under a nail, or a lesion on a palm/sole | Dermatologist | within 2 weeks |
| Any lesion the person is worried about | Their GP | next available |

## Indian guidance it stays inside

- **Medical Devices Rules, 2017**: no diagnosis, no staging, no software as a
  medical device claim.
- **Telemedicine Practice Guidelines, 2020**: photographs support a conversation
  with a registered practitioner; the app does not replace it.
- **DPDP Act, 2023**: photographs are sensitive health data and stay in the
  encrypted store; export and erase follow the account-level rules.
