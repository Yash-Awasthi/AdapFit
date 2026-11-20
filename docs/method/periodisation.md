# Periodisation and progression rules

What the plan does over weeks, and the exact rule behind each change. The code
that implements it is `app/services/periodization.py` and
`app/services/adaptive_workouts.py`; when this page and the code disagree, the
code is wrong.

## Weekly structure

| Week type | When | Volume | Intensity |
|---|---|---|---|
| Build | 3 weeks of a block | +5–10% sets vs the previous week | RPE 7–8 |
| Deload | Every 4th week | −40% sets | RPE ≤ 6 |
| Taper | Final week before a dated event | −50% volume, keep one hard set | RPE 6–7 |

Deload detection: three consecutive weeks where the completed set count exceeds
the planned count **and** the average reported RPE is at or above 8 triggers a
deload week. That is the rule the test pins
(`backend/tests/test_deload_and_periodisation.py`); it is deliberately simple, and
it is based on what the user reported, not on a model.

## Progression inside a block

1. **Reps before load.** Add one rep per set until the top of the rep range is
   reached on every set of the exercise.
2. **Load after reps.** Add 2.5 kg (upper body) or 5 kg (lower body) and drop back
   to the bottom of the rep range.
3. **Sets last.** Add a set only when the top of the rep range is reached at the
   current load for two sessions in a row.

A set with a reported RPE of 10 does not progress, even if the reps were hit: the
effort says the rep range is currently too wide.

## Block length and mesocycles

- Four-week blocks: three build weeks and one deload.
- Two blocks form a mesocycle with a slight volume increase in the second block
  (cap: 20% above the first block's week 1).
- After six blocks the plan returns to the first block's volume; a year-round
  linear increase is not a plan, it is a plateau with soreness.

## What the plan will not do

- Program a 1-rep-max attempt from an algorithm. A maximum attempt needs a person
  and a spotter.
- Increase volume for a user whose last two check-ins report pain (the safety
  override in `app/services/daily_decision.py` takes precedence).
- Change the plan because of a missed session alone; two consecutive missed
  sessions reduce the next week's volume by 10%.

## Evidence behind the numbers

| Rule | Source |
|---|---|
| 40–50% volume reduction in a deload | General strength-training practice; used as a conservative default |
| +5–10% weekly volume | The range most commonly recommended for injury-free progression |
| RPE 8 ceiling in a build week | Leaves 2 reps in reserve, which keeps form intact |
| Reps before load | Standard double-progression |

These are coaching heuristics, not measured in a trial of this app. The plan
labels them as such in the UI (`app/(screens)/periodization.tsx`).
