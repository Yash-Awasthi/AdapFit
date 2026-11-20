# Nutrition

**Status:** meal planning, recipes and protein targets ship. Food-photo analysis
ships with a confidence value; portion sizes are estimates and are labelled as such.

## Who it is for

People who want a plan that fits their training and their kitchen, not a calorie
ledger that assumes a food database is exact.

## Inputs and provenance

| Data | Source | Licence / provenance |
|---|---|---|
| Indian food composition | IFCT 2017 (ICMR-NIN), curated subset | public reference tables, values rounded |
| Branded/packaged items | Open Food Facts | ODbL, attribution kept in `content_media` |
| Recipe steps | in-repo, written for this app | original |
| Photo portion estimate | on-device model + a reference object | not a measurement |

Any value that comes from a database carries its source in the response; nothing
is presented as measured when it was looked up.

## Output

- a plan with protein, energy and fibre ranges, not single exact numbers;
- per-item provenance and a portion **uncertainty band** (±30% for photo-derived
  portions, ±10% for weighed food);
- swaps that keep the protein target.

## What it must never say

- a therapeutic diet for a condition (renal, diabetic, post-surgical) — that is a
  dietitian's plan;
- "this will cure" anything;
- a calorie target for a pregnant user without a clinician's input.

## Referral

| Trigger | Who | How soon |
|---|---|---|
| unplanned weight change of 5% in a month | dietitian | within 4 weeks |
| a restricted diet you cannot balance | dietitian | within 4 weeks |
| suspected eating disorder (any disclosure) | GP then specialist service | same day |

## Indian guidance

FSSAI packaging claims are not health claims; the app does not repeat them. DPDP
consent covers food logs as health data.
