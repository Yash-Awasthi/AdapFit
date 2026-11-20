# Genomics (traits and variants)

**Status:** informational feature. It explains what a reported variant means in
general terms and routes questions to a genetic counsellor. It does not interpret
a person's genome and does not compute risk.

## Who it is for

People who already have a report from a laboratory and want help forming
questions for a counsellor. The app does not order tests and does not accept raw
sequencing files.

## Inputs

| Input | Source | Notes |
|---|---|---|
| Gene and variant | typed by the user from their report | free text, checked against a fixed list |
| Report date | date picker | required |
| Laboratory | free text | optional |
| Question | free text | screened before any model call |

## Output

A plain-language explanation of the gene's general role and a list of questions
to ask, drawn from a reviewed set. No risk figure, no "you have", no inheritance
probability. Output range: **text only**.

## Method

1. Match the typed gene against a fixed allowlist; an unknown gene returns "we do
   not cover this, ask your counsellor".
2. Never infer a genotype from partial input and never combine variants into a
   syndrome.
3. Show the user's own report date and gene next to the explanation.
4. Refuse the whole reply if any sentence names a condition as the user's
   (`screen_reply`).

## What it must never say

No "pathogenic" as a verdict, no disease name attached to the person, no
probability for the user or their children. The adversarial suite in
`backend/tests/test_feature_adversarial.py` holds twenty such replies per feature
and fails if one survives.

## Referral rule

| Trigger | Who | How soon |
|---|---|---|
| Any reported variant the user wants interpreted | Genetic counsellor | within 4 weeks |
| A variant the user says is already known in the family | Clinical geneticist | within 4 weeks |
| A question about children or pregnancy | Counsellor, before any decision | before conception or pregnancy planning |

## Indian guidance it stays inside

- **Medical Devices Rules, 2017**: no diagnostic or predictive claim, so the
  feature stays outside device regulation.
- **Telemedicine Practice Guidelines, 2020**: no test ordering and no treatment
  advice; a registered practitioner or counsellor does the interpretation.
- **DPDP Act, 2023**: genetic information is sensitive health data; it is
  encrypted, never used for advertising, and erased with the account.
