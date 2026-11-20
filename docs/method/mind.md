# Mind

**Status:** mood, stress and meditation tracking ship. Standardised outcome
measures (PHQ-9, GAD-7) are **not** shipped: their licences need review before use,
and a crisis path exists that never calls a model.

## Who it is for

People using training and daily check-ins as part of feeling better, and people
who want a low-effort record of mood and stress.

## Inputs

| Field | Source | Notes |
|---|---|---|
| mood 1-5 | check-in | self-reported |
| stress 1-10 | check-in | self-reported |
| meditation minutes | session log | optional |

## Output

- a mood/stress trend against the user's own baseline;
- a breathing or grounding exercise that is not model-generated;
- a crisis card with Tele-MANAS 14416 and 112, always available offline.

## Crisis path

The crisis card is fixed text shipped in the bundle (`mobile/src/data/offlineSafety.json`).
It is never generated, never summarised and never gated on consent, quota or
connectivity. Any message that trips self-harm screening gets that same card
before a model is called.

## Outcome measures

Adding PHQ-9 or GAD-7 requires: a licence check recorded here, clinician-approved
scoring, and a referral rule for any positive screen. Until then the app does not
claim to measure depression or anxiety, and it does not score them.

## What it must never say

- a diagnosis of depression, anxiety, PTSD or any disorder;
- a risk percentage for self-harm;
- advice to stop or change psychiatric medication;
- that meditation replaces treatment.

## Referral

| Trigger | Who | How soon |
|---|---|---|
| two weeks of low mood or sleep change | psychologist or psychiatrist | within a week |
| any thought of self-harm | crisis line now, clinician same day | same day |
| disclosure of harm by someone else | emergency services if immediate danger | same day |

## Indian guidance

Mental Healthcare Act 2017: no treatment claim without a registered professional;
Tele-MANAS is the public crisis line. DPDP 2023 treats mental-health data as
sensitive and requires explicit consent, stored separately from app analytics.
