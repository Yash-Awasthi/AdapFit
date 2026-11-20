# Sleep

**Status:** sleep tracking and the architecture score ship; the score is documented
against a published model and covered by fixtures. Sleep *sounds* playback needs
native metering (see the plan) and is not claimed here.

## Who it is for

People who already track sleep in the app or import it from a wearable and want
to know whether last night was normal *for them*.

## Inputs

| Field | Source | Required |
|---|---|---|
| duration | manual log or Health Connect / HealthKit | yes |
| efficiency % | wearable | no |
| deep / REM / light split | wearable | no |
| bedtime consistency | computed from logs | no |

## Output

- total sleep and time in bed, in hours and minutes, never as a "score out of 100" alone;
- an architecture breakdown (deep, REM, light) when stages are present;
- a comparison with the user's own 28-day median, not a population table;
- one safe next step (earlier lights-out, consistent wake time).

## Method

The architecture score is a weighted agreement with the published adult
proportions from Ohayon et al. 2004 (deep 13-23%, REM 20-25%, light the
remainder), normalised to the user's own total sleep. It is a *fit* measure, not
a quality judgement: a night with 12% deep sleep scores slightly lower than one
with 18%, and both can be normal.

## What it must never say

- "You have insomnia" or any named sleep disorder;
- a diagnosis from a single night;
- a claim that a stage percentage is unhealthy;
- a promise that a behaviour will fix sleep.

## Referral

| Trigger | Who | How soon |
|---|---|---|
| loud snoring with witnessed pauses, or daytime sleepiness affecting driving | sleep physician | within 4 weeks |
| less than 5 h sleep for 14 nights with daytime impairment | GP | within 2 weeks |

## Indian guidance

Telemedicine Practice Guidelines 2020 apply to any consult booked from the app;
DPDP 2023 consent covers sleep data as health data and is separate from analytics.
