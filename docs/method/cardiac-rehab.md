# Cardiac rehabilitation

**Status:** wellness feature. It reports training tolerance and effort; it does
not diagnose, stage or rule out any cardiac condition.

## Who it is for

People who have finished a supervised cardiac rehabilitation programme, or who
have been cleared by their cardiologist for exercise, and want the app's plan to
respect a low ceiling. The app asks for that clearance before the module is
enabled.

## Inputs

| Input | Source | Range | Missing |
|---|---|---|---|
| Resting heart rate | check-in or Health Connect | 30–200 bpm | module stays off |
| Heart-rate reserve | max HR (age-estimated, ±10 bpm) minus resting | 20–150 bpm | shown as an estimate |
| Session RPE | end-of-set prompt | 1–10 | session excluded from ACWR |
| Symptoms | check-in (`chest pain`, `breathless at rest`, `dizzy`) | present / absent | treated as present |

## Output

A ceiling on intensity as a percentage of heart-rate reserve: **40–70%**, never
above 70%. It is a target range for the session, not a medical clearance, and the
screen states that next to the number.

## Method

1. Refuse to plan when a red-flag symptom is reported; show the emergency card.
2. Start at 40% for the first two weeks after clearance.
3. Raise by 5 points per week while session RPE stays ≤ 5 and no symptom is
   reported; hold otherwise.
4. Cap at 70%; there is no path to interval work in this module.

## What it must never say

No probabilities, no "your heart is…", no ejection fraction, no diagnosis of
angina, arrhythmia or failure. `app/services/safety_policy.screen_reply` removes
those sentences and appends a referral (see `backend/tests/test_feature_adversarial.py`).

## Referral rule

| Trigger | Who | How soon |
|---|---|---|
| Chest pain, breathlessness at rest, fainting | Emergency (108 / 112) | now |
| New palpitations or a resting HR above 100 on three days | Cardiologist | within 48 hours |
| Two weeks without progressing at 40% | Rehabilitation team | next scheduled visit |

## Indian guidance it stays inside

- **Medical Devices Rules, 2017**: the module makes no diagnostic claim, so it is
  not a regulated device; the wording above is what keeps it outside that scope.
- **Telemedicine Practice Guidelines, 2020**: no prescription, no medicine
  change, and any consultation happens with a registered practitioner.
- **DPDP Act, 2023**: cardiac data is health data; it is stored under the same
  consent, retention and erasure rules as the rest of the record.
