# Medical imaging (ABCDE self-check)

**Status:** wellness feature. It is a checklist for a conversation with a
clinician, not an image classifier and not a screening programme.

## Who it is for

People who have photographed a skin lesion and want the ABCDE checklist explained
in plain language while deciding whether to book an appointment.

## Inputs

| Input | Source | Range |
|---|---|---|
| Photograph | camera | ≥ 640×480, one lesion per frame |
| Body site | picker | required |
| Duration present | weeks | 0–520 |
| Change in the last 3 months | yes/no | required |

## Output

The five ABCDE observations, each with the user's own photo crop and the question
it answers. There is no composite score, no class label and no probability. The
result range is therefore **descriptive text only**.

## Method

1. The app crops the lesion the user marks and records the source photo hash.
2. It walks A (asymmetry), B (border), C (colour), D (diameter with a reference),
   E (evolving) and shows what "irregular" would look like on a drawn example,
   not on the user's photo.
3. Any "yes" to evolving, bleeding or a new lesion produces the referral card
   above the checklist.
4. The checklist result is stored with the photo so a later comparison is honest.

## What it must never say

No "malignant", "carcinoma", "benign", "suspicious" as a verdict, and no
percentage. The screen strips those sentences and appends the fixed referral
(`screen_reply`). A model is not asked to classify the image.

## Referral rule

| Trigger | Who | How soon |
|---|---|---|
| Evolving, bleeding, or new lesion | Dermatologist | within 2 weeks |
| Diameter > 6 mm with any other positive | Dermatologist | within 2 weeks |
| No positives but the person remains worried | GP | next available |

## Indian guidance it stays inside

- **Medical Devices Rules, 2017**: the feature is a checklist, so it does not
  claim to be a diagnostic device; the wording in this document is the boundary.
- **Telemedicine Practice Guidelines, 2020**: no diagnosis and no treatment plan;
  the output is a prompt to see a registered practitioner.
- **DPDP Act, 2023**: images and derived observations share the account's consent,
  retention and erasure policy.
