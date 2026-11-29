# AdapFit API reference

**Generated — do not edit.** Every line below comes from `app.openapi()`.
Regenerate with:

```bash
cd backend && uv run python -m scripts.render_docs
```

`make`/CI check it with `uv run python -m scripts.render_docs --check` (job
`docs-drift`), so a route cannot exist without appearing here.

The live schema is served at `/openapi.json` and the interactive docs at `/docs`;
a pinned `openapi.json` is attached to every GitHub release.

## Overview

- **813** operations on **778** paths, in **131** groups
- **347** request/response schemas
- Format: JSON. Base URL: `http://localhost:8000` (paths below include `/api/v1` where the router does).

## Authentication

Every endpoint that names a user takes the user from a JWT access token, made by
`app/core/auth.py` (`create_access_token`, HS256-style signing with `JWT_SECRET_KEY`)
and verified by `decode_token`. Log in at `POST /api/v1/auth/login`, then send:

```bash
Authorization: Bearer <access_token>
```

Access tokens are short-lived; `POST /api/v1/auth/refresh` trades a refresh token
for a new pair, and a re-used refresh token ends every session of that account.

**There is no API-key authentication.** The schema declares no security scheme and
no endpoint reads an `X-API-Key` header (`grep -rn "X-API-Key" backend/app` → no
matches), so a client cannot authenticate that way.

**Development bypass.** With `AUTH_DISABLED=1` (see `app/core/config.py`) an
unauthenticated request is served as `DEV_USER_ID` (default `default`); the auth
middleware ignores the flag whenever `ENVIRONMENT=production`. This must never be
used on a deployment that holds real data.

## Rate limits

Per user, from `app/services/health_api_rate_limiter.py::APIRateLimiter.RATE_LIMITS`:

| Tier | Per minute | Per hour | Per day | Concurrent |
|---|---|---|---|---|
| free | 30 | 500 | 5,000 | 5 |
| premium | 120 | 5,000 | 50,000 | 20 |
| enterprise | 600 | 30,000 | 300,000 | 100 |

A user with no assigned tier is `free`. Separately, `LLM_DAILY_CALLS` (default 60)
caps model calls per account per day; past it every AI path uses its fallback.

**The tiers are free / premium / enterprise.** Older docs listed "Free 100 /
Pro 1,000 / Enterprise 10,000" — those numbers do not exist in the code.

## Errors

| Status | Body | Raised by |
|---|---|---|
| 400 | `{"detail": "<reason>"}` | a request that is well-formed but not allowed |
| 401 | `{"detail": "<reason>"}` | missing, expired or revoked token |
| 403 | `{"detail": "<reason>"}` | the account may not do this |
| 404 | `{"detail": "<reason>"}` | no such resource |
| 422 | `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` | FastAPI request validation |
| 429 | `{"detail": "<reason>"}` | rate limit (`app/services/health_api_rate_limiter.py`) |
| 500 | `{"detail": "Internal Server Error"}` | unhandled error |
| 502 | `{"detail": "<reason>"}` | an upstream AI or data provider failed |
| 503 | `{"detail": "<reason>"}` | a required provider is not configured |

## Measurement fields: `confidence` and friends

Every field that reports how sure the system is obeys one rule: **measured or
missing** (`docs/PRODUCT_SCOPE.md` rule 3).

| Rule | Meaning |
|---|---|
| `null` means not measured | The provider reported nothing, so the field is `null`. It is never filled with a default such as `0.85`. |
| A number is the provider's own | `POST /diet/photo-log` passes each item's confidence through unchanged when the model returns one in `[0, 1]`. A value outside that range, a string, or a percentage is dropped to `null` rather than converted. |
| The source travels with it | `confidence_source` is one of `model_estimate` (a model reported it), `database` (a lookup table, which reports no confidence), `none` (nothing was analysed). |
| A meal-level number is an average of reported values only | Items without a confidence do not contribute a zero to the meal's `confidence`. |

Example (`POST /diet/photo-log`):

```json
{
  "logged": true,
  "foods": [{"name": "Poha", "portion_grams": 150, "calories": 250, "confidence": 0.42}],
  "confidence": 0.42,
  "confidence_source": "model_estimate",
  "suggestions": ["Good balanced meal!"]
}
```

No service may write a literal into `confidence`, `probability`, `score`,
`risk_score`, `quality_score` or `severity`;
`backend/tests/test_no_random_measurements.py` fails the build on any such
constant that is not on its reasoned allowlist.

## Endpoints by group

Each group lists its operations and one example call.

## Groups

| Group | Operations |
|---|---|
| [(untagged)](#untagged) | 6 |
| [AI Coach](#ai-coach) | 4 |
| [AI Habit Coach](#ai-habit-coach) | 12 |
| [AI Health Coach](#ai-health-coach) | 3 |
| [AI Meal Planning](#ai-meal-planning) | 8 |
| [AI Recipes](#ai-recipes) | 7 |
| [Accessibility](#accessibility) | 6 |
| [Achievements](#achievements) | 3 |
| [Adaptive Workouts](#adaptive-workouts) | 4 |
| [Admin Dashboard](#admin-dashboard) | 8 |
| [Allergy Tracking](#allergy-tracking) | 6 |
| [Ambient Health](#ambient-health) | 8 |
| [Auth](#auth) | 15 |
| [Auto-Scaling](#auto-scaling) | 2 |
| [BLE Sensor Integration](#ble-sensor-integration) | 3 |
| [Background Tasks](#background-tasks) | 1 |
| [Billing](#billing) | 2 |
| [Biomarker Tracking](#biomarker-tracking) | 4 |
| [Blood Pressure](#blood-pressure) | 2 |
| [Body Composition](#body-composition) | 4 |
| [Camera Vitals](#camera-vitals) | 7 |
| [Cardiac Rehab](#cardiac-rehab) | 7 |
| [Chronic Disease](#chronic-disease) | 7 |
| [Chronic Pain](#chronic-pain) | 9 |
| [Circadian Rhythm](#circadian-rhythm) | 9 |
| [Client Errors](#client-errors) | 1 |
| [Cognitive Training](#cognitive-training) | 6 |
| [Community](#community) | 12 |
| [Content Hub](#content-hub) | 12 |
| [Continuous Learning](#continuous-learning) | 9 |
| [Conversational Memory](#conversational-memory) | 9 |
| [Cycle Tracking](#cycle-tracking) | 4 |
| [Daily Decision](#daily-decision) | 3 |
| [Data Export](#data-export) | 3 |
| [Diabetes Management](#diabetes-management) | 12 |
| [Diet Logging](#diet-logging) | 9 |
| [Digital Detox](#digital-detox) | 6 |
| [Digital Wellbeing](#digital-wellbeing) | 7 |
| [Drug Interactions](#drug-interactions) | 2 |
| [E2E Encryption](#e2e-encryption) | 12 |
| [ECG & HRV Signal Processing](#ecg--hrv-signal-processing) | 1 |
| [Emergency SOS](#emergency-sos) | 15 |
| [Environmental Health](#environmental-health) | 6 |
| [Exercises](#exercises) | 4 |
| [Family Network](#family-network) | 14 |
| [Fatigue Pacing](#fatigue-pacing) | 4 |
| [Fertility Tracking](#fertility-tracking) | 4 |
| [First Aid](#first-aid) | 7 |
| [Fitness Assessment](#fitness-assessment) | 3 |
| [Fitness Challenges](#fitness-challenges) | 9 |
| [Form Check](#form-check) | 3 |
| [GPS Tracking](#gps-tracking) | 5 |
| [Genomics](#genomics) | 5 |
| [Goals](#goals) | 6 |
| [Government Schemes](#government-schemes) | 5 |
| [HRV](#hrv) | 5 |
| [Health Calendar](#health-calendar) | 11 |
| [Health Conditions](#health-conditions) | 11 |
| [Health Connect Sync](#health-connect-sync) | 5 |
| [Health Data](#health-data) | 7 |
| [Health Equity](#health-equity) | 9 |
| [Health Notepad](#health-notepad) | 6 |
| [Health Passport](#health-passport) | 11 |
| [Health Risk](#health-risk) | 1 |
| [Health Savings](#health-savings) | 8 |
| [HealthKit Bridge](#healthkit-bridge) | 6 |
| [Hospital Finder](#hospital-finder) | 1 |
| [Hospital at Home](#hospital-at-home) | 8 |
| [Hydration](#hydration) | 9 |
| [Injury Risk Prediction](#injury-risk-prediction) | 5 |
| [Internationalization](#internationalization) | 5 |
| [Location Tracking](#location-tracking) | 9 |
| [Longevity](#longevity) | 4 |
| [Medical Imaging](#medical-imaging) | 3 |
| [Medication Reminders](#medication-reminders) | 8 |
| [Meditation](#meditation) | 3 |
| [Mental Health](#mental-health) | 9 |
| [Misinformation Detection](#misinformation-detection) | 1 |
| [Moderation](#moderation) | 4 |
| [Modules Health](#modules-health) | 1 |
| [Music Playlists](#music-playlists) | 3 |
| [NL Workout Logging](#nl-workout-logging) | 3 |
| [Notifications](#notifications) | 9 |
| [Nutrition](#nutrition) | 5 |
| [Observability](#observability) | 2 |
| [Peer Support](#peer-support) | 11 |
| [Periodization](#periodization) | 3 |
| [Physical Therapy](#physical-therapy) | 10 |
| [Posture Analysis](#posture-analysis) | 7 |
| [Precision Nutrition](#precision-nutrition) | 10 |
| [Pregnancy Tracking](#pregnancy-tracking) | 7 |
| [Preventive Screening](#preventive-screening) | 3 |
| [Privacy Dashboard](#privacy-dashboard) | 14 |
| [Progress Photos](#progress-photos) | 4 |
| [Rate Limiting](#rate-limiting) | 5 |
| [Real-Time Monitoring](#real-time-monitoring) | 8 |
| [Recovery Logs](#recovery-logs) | 3 |
| [Remote Monitoring](#remote-monitoring) | 5 |
| [Remote Photoplethysmography](#remote-photoplethysmography) | 3 |
| [Respiratory Training](#respiratory-training) | 9 |
| [Security](#security) | 7 |
| [Senior Health](#senior-health) | 4 |
| [Sensor Hub](#sensor-hub) | 2 |
| [Simulator](#simulator) | 2 |
| [Skin Health](#skin-health) | 11 |
| [Sleep](#sleep) | 12 |
| [Sleep Audio](#sleep-audio) | 3 |
| [Stress Management](#stress-management) | 7 |
| [Stroke Rehab](#stroke-rehab) | 10 |
| [Substance Use](#substance-use) | 10 |
| [Symptom Checker](#symptom-checker) | 3 |
| [Telemedicine](#telemedicine) | 4 |
| [Training Analytics](#training-analytics) | 3 |
| [Travel Health](#travel-health) | 4 |
| [Trends, ML & Agent](#trends-ml--agent) | 15 |
| [Users](#users) | 6 |
| [Vision Health](#vision-health) | 9 |
| [Vital Signs](#vital-signs) | 12 |
| [Voice Biomarker](#voice-biomarker) | 4 |
| [Voice Engine](#voice-engine) | 5 |
| [Voice Workout Logging](#voice-workout-logging) | 6 |
| [Warmup/Cooldown](#warmupcooldown) | 4 |
| [Wearable Import](#wearable-import) | 5 |
| [Wearable Real-Time](#wearable-real-time) | 6 |
| [Wearable Sync](#wearable-sync) | 4 |
| [Workout Engine](#workout-engine) | 10 |
| [Workout Music](#workout-music) | 8 |
| [Workout Stats](#workout-stats) | 2 |
| [Workouts](#workouts) | 3 |
| [Workplace Ergonomics](#workplace-ergonomics) | 8 |
| [Wound Care](#wound-care) | 5 |

### (untagged)

```bash
curl -X GET http://localhost:8000/
```

| Method | Path | Summary |
|---|---|---|
| GET | `/` | Root |
| GET | `/health` | Health |
| GET | `/health/live` | Health Live |
| GET | `/health/ready` | Health Ready |
| GET | `/ready` | Ready |
| POST | `/seed-demo` | Seed Demo |

### AI Coach

```bash
curl -X POST http://localhost:8000/api/v1/chat
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/chat` | Chat |
| POST | `/api/v1/chat/classify` | Classify Message |
| POST | `/api/v1/chat/extract-entities` | Extract Entities |
| GET | `/api/v1/chat/intents` | List Intents |

### AI Habit Coach

```bash
curl -X GET http://localhost:8000/api/v1/habits/
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/habits/` | Get Habits |
| POST | `/api/v1/habits/add` | Add Habit |
| POST | `/api/v1/habits/com-b` | Assess Com B |
| POST | `/api/v1/habits/complete/{habit_id}` | Complete Habit |
| POST | `/api/v1/habits/custom` | Add Custom Habit |
| GET | `/api/v1/habits/nudge/{user_id}` | Get Nudge |
| GET | `/api/v1/habits/relapse-prevention` | Get Relapse Prevention |
| GET | `/api/v1/habits/stats/{user_id}` | Get Stats |
| GET | `/api/v1/habits/suggest` | Suggest Habits Get |
| POST | `/api/v1/habits/suggest` | Suggest Habits |
| GET | `/api/v1/habits/user/{user_id}` | Get User Habits |
| DELETE | `/api/v1/habits/{habit_id}` | Remove Habit |

### AI Health Coach

```bash
curl -X GET http://localhost:8000/api/v1/ai-coach/briefing
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/ai-coach/briefing` | Get Briefing |
| POST | `/api/v1/ai-coach/feedback` | Log Feedback |
| GET | `/api/v1/ai-coach/weekly-report` | Get Weekly Report |

### AI Meal Planning

```bash
curl -X POST http://localhost:8000/api/v1/meal-plan/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/meal-plan/analyze` | Analyze Meal |
| GET | `/api/v1/meal-plan/current` | Get Current Plan |
| GET | `/api/v1/meal-plan/foods` | List Foods |
| POST | `/api/v1/meal-plan/generate` | Generate Meal Plan |
| POST | `/api/v1/meal-plan/post-workout` | Post Workout Suggestion |
| GET | `/api/v1/meal-plan/status` | Get Meal Plan Status |
| POST | `/api/v1/meal-plan/swap` | Swap Food |
| POST | `/api/v1/meal-plan/targets` | Calculate Targets |

### AI Recipes

```bash
curl -X POST http://localhost:8000/api/v1/recipes/adjust-portions
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/recipes/adjust-portions` | Adjust Portions |
| GET | `/api/v1/recipes/all` | Get All Recipes |
| GET | `/api/v1/recipes/diets/options` | Get Diet Options |
| POST | `/api/v1/recipes/grocery-list` | Generate Grocery List |
| POST | `/api/v1/recipes/meal-plan` | Generate Meal Plan |
| GET | `/api/v1/recipes/search` | Search Recipes |
| GET | `/api/v1/recipes/{recipe_id}` | Get Recipe |

### Accessibility

```bash
curl -X GET http://localhost:8000/api/v1/accessibility/audit/{screen}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/accessibility/audit/{screen}` | Run Audit |
| GET | `/api/v1/accessibility/color-blind-palettes` | Get Color Blind Palettes |
| GET | `/api/v1/accessibility/features` | Get Features |
| POST | `/api/v1/accessibility/preferences` | Set Preferences |
| GET | `/api/v1/accessibility/preferences/{user_id}` | Get Preferences |
| GET | `/api/v1/accessibility/voice-commands` | Get Voice Commands |

### Achievements

```bash
curl -X GET http://localhost:8000/api/v1/achievements
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/achievements` | Get Achievements |
| GET | `/api/v1/achievements/leaderboard` | Get Leaderboard |
| GET | `/api/v1/achievements/summary` | Get Summary |

### Adaptive Workouts

```bash
curl -X POST http://localhost:8000/api/v1/workouts/adaptive/accessibility/score
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/workouts/adaptive/accessibility/score` | Accessibility Score |
| POST | `/api/v1/workouts/adaptive/accessible-alternatives` | Accessible Alternatives |
| POST | `/api/v1/workouts/adaptive/generate` | Adaptive Workout |
| POST | `/api/v1/workouts/adaptive/progression` | Progression Suggestion |

### Admin Dashboard

```bash
curl -X GET http://localhost:8000/api/v1/admin/analytics
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/admin/analytics` | Get Analytics |
| POST | `/api/v1/admin/demo/{user_id}` | Mark Demo Account |
| GET | `/api/v1/admin/health` | Admin Health |
| GET | `/api/v1/admin/stats` | Get System Stats |
| GET | `/api/v1/admin/users` | List Users |
| GET | `/api/v1/admin/users/{user_id}` | Get User Detail |
| DELETE | `/api/v1/admin/users/{user_id}` | Delete User |
| POST | `/api/v1/admin/users/{user_id}/suspend` | Suspend User |

### Allergy Tracking

```bash
curl -X GET http://localhost:8000/api/v1/allergies/forecast/{location}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/allergies/forecast/{location}` | Get Pollen Forecast |
| GET | `/api/v1/allergies/immunotherapy/{user_id}` | Get Immunotherapy |
| GET | `/api/v1/allergies/medications/{user_id}` | Get Reminders |
| POST | `/api/v1/allergies/profile` | Create Profile |
| POST | `/api/v1/allergies/symptoms` | Log Symptoms |
| GET | `/api/v1/allergies/triggers/{user_id}` | Analyze Triggers |

### Ambient Health

```bash
curl -X GET http://localhost:8000/api/v1/ambient/activity/{home_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/ambient/activity/{home_id}` | Get Activity Patterns |
| POST | `/api/v1/ambient/device` | Register Device |
| GET | `/api/v1/ambient/devices` | List Supported Devices |
| GET | `/api/v1/ambient/health/{home_id}` | Get Environment Health |
| POST | `/api/v1/ambient/home` | Register Home |
| GET | `/api/v1/ambient/homes` | List Homes |
| POST | `/api/v1/ambient/reading` | Process Reading |
| GET | `/api/v1/ambient/sleep/{home_id}` | Get Sleep Environment |

### Auth

```bash
curl -X GET http://localhost:8000/api/v1/auth/activity
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/auth/activity` | My Security Activity |
| GET | `/api/v1/auth/audit-log` | Audit Log |
| POST | `/api/v1/auth/change-password` | Change Password |
| POST | `/api/v1/auth/delete-account` | Delete Account |
| POST | `/api/v1/auth/delete-account/cancel` | Cancel Delete Account |
| POST | `/api/v1/auth/forgot-password` | Forgot Password |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/logout` | Logout |
| GET | `/api/v1/auth/me` | Get Current User |
| PUT | `/api/v1/auth/me` | Update Profile |
| POST | `/api/v1/auth/refresh` | Refresh Token |
| POST | `/api/v1/auth/register` | Register |
| GET | `/api/v1/auth/reset-password/{token}` | Reset Password Form |
| POST | `/api/v1/auth/reset-password/{token}` | Reset Password Submit |
| GET | `/api/v1/auth/validate` | Validate Token |

### Auto-Scaling

```bash
curl -X POST http://localhost:8000/api/v1/workouts/auto-scale
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/workouts/auto-scale` | Evaluate Auto Scale |
| POST | `/api/v1/workouts/substitutions` | Get Substitutions |

### BLE Sensor Integration

```bash
curl -X GET http://localhost:8000/api/v1/ble-sensors/ble-uuids
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/ble-sensors/ble-uuids` | Get BLE service/characteristic UUIDs |
| POST | `/api/v1/ble-sensors/parse-hr` | Parse a BLE Heart Rate measurement frame |
| GET | `/api/v1/ble-sensors/supported-sensors` | List supported BLE sensor types |

### Background Tasks

```bash
curl -X POST http://localhost:8000/api/v1/tasks/sync/batch
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/tasks/sync/batch` | Batch Sync |

### Billing

```bash
curl -X GET http://localhost:8000/api/v1/billing/entitlements
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/billing/entitlements` | Get Entitlements |
| POST | `/api/v1/billing/restore` | Restore Purchases |

### Biomarker Tracking

```bash
curl -X POST http://localhost:8000/api/v1/biomarkers/readings
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/biomarkers/readings` | Add Reading |
| DELETE | `/api/v1/biomarkers/readings/{reading_id}` | Delete Reading |
| GET | `/api/v1/biomarkers/summary` | Summary |
| GET | `/api/v1/biomarkers/tests` | Tests Catalog |

### Blood Pressure

```bash
curl -X POST http://localhost:8000/api/v1/blood-pressure/log
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/blood-pressure/log` | Log Bp |
| GET | `/api/v1/blood-pressure/log` | List Bp |

### Body Composition

```bash
curl -X GET http://localhost:8000/api/v1/body/measurements
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/body/measurements` | List Measurements |
| POST | `/api/v1/body/measurements` | Log Measurement |
| DELETE | `/api/v1/body/measurements/{measurement_id}` | Delete Measurement |
| GET | `/api/v1/body/trends` | Get Trends |

### Camera Vitals

```bash
curl -X POST http://localhost:8000/api/v1/camera/bpm/frame
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/camera/bpm/frame` | Process Frame |
| GET | `/api/v1/camera/bpm/result` | Get Bpm Result |
| POST | `/api/v1/camera/bpm/start` | Start Bpm Measurement |
| POST | `/api/v1/camera/fatigue/detect` | Detect Fatigue |
| GET | `/api/v1/camera/fatigue/trend` | Get Fatigue Trend |
| GET | `/api/v1/camera/history` | Get Measurement History |
| GET | `/api/v1/camera/stress/indication` | Get Stress From Camera |

### Cardiac Rehab

```bash
curl -X GET http://localhost:8000/api/v1/cardiac-rehab/diet
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/cardiac-rehab/diet` | Get Diet |
| GET | `/api/v1/cardiac-rehab/exercise/{user_id}` | Get Exercise |
| POST | `/api/v1/cardiac-rehab/log` | Log Daily |
| GET | `/api/v1/cardiac-rehab/phases` | Get Phases |
| GET | `/api/v1/cardiac-rehab/program/{user_id}` | Get Program |
| GET | `/api/v1/cardiac-rehab/progress/{user_id}` | Get Progress |
| POST | `/api/v1/cardiac-rehab/setup` | Setup Program |

### Chronic Disease

```bash
curl -X GET http://localhost:8000/api/v1/chronic-disease/adherence/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/chronic-disease/adherence/{user_id}` | Get Adherence |
| GET | `/api/v1/chronic-disease/conditions` | Get Supported Conditions |
| POST | `/api/v1/chronic-disease/medication/log` | Log Medication |
| POST | `/api/v1/chronic-disease/register` | Register Condition |
| GET | `/api/v1/chronic-disease/summary/{user_id}/{condition}` | Get Condition Summary |
| POST | `/api/v1/chronic-disease/symptoms/log` | Log Symptoms |
| POST | `/api/v1/chronic-disease/vitals/log` | Log Vitals |

### Chronic Pain

```bash
curl -X GET http://localhost:8000/api/v1/chronic-pain/cbt-techniques
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/chronic-pain/cbt-techniques` | Get Cbt Techniques |
| GET | `/api/v1/chronic-pain/conditions` | List Conditions |
| GET | `/api/v1/chronic-pain/flare-management` | Get Flare Management |
| GET | `/api/v1/chronic-pain/history/{user_id}` | Get Pain History |
| POST | `/api/v1/chronic-pain/log` | Log Pain |
| GET | `/api/v1/chronic-pain/pain-scale` | Get Pain Scale |
| POST | `/api/v1/chronic-pain/profile` | Create Profile |
| GET | `/api/v1/chronic-pain/treatments/{user_id}` | Get Treatment Effectiveness |
| GET | `/api/v1/chronic-pain/triggers/{user_id}` | Analyze Triggers |

### Circadian Rhythm

```bash
curl -X POST http://localhost:8000/api/v1/circadian/chronotype
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/circadian/chronotype` | Assess Chronotype |
| GET | `/api/v1/circadian/chronotype/{type}` | Get Chronotype Info |
| POST | `/api/v1/circadian/energy/log` | Log Energy |
| GET | `/api/v1/circadian/energy/{chronotype}` | Predict Energy |
| POST | `/api/v1/circadian/jet-lag` | Get Jet Lag Plan |
| POST | `/api/v1/circadian/light-exposure` | Log Light |
| GET | `/api/v1/circadian/rhythm-score` | Get Rhythm Score |
| GET | `/api/v1/circadian/schedule/{chronotype}` | Get Daily Schedule |
| GET | `/api/v1/circadian/shift-work` | Get Shift Work Tips |

### Client Errors

```bash
curl -X POST http://localhost:8000/api/v1/client-errors
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/client-errors` | Report Client Error |

### Cognitive Training

```bash
curl -X GET http://localhost:8000/api/v1/cognitive/adhd-tools
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/cognitive/adhd-tools` | Get Adhd Tools |
| GET | `/api/v1/cognitive/brain-health/{user_id}` | Get Brain Health |
| POST | `/api/v1/cognitive/exercise/complete` | Complete Exercise |
| POST | `/api/v1/cognitive/exercise/start` | Start Exercise |
| GET | `/api/v1/cognitive/exercises` | List Exercises |
| POST | `/api/v1/cognitive/profile` | Create Profile |

### Community

```bash
curl -X POST http://localhost:8000/api/v1/community/block/{blocked_id}
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/community/block/{blocked_id}` | Block User |
| DELETE | `/api/v1/community/block/{blocked_id}` | Unblock User |
| GET | `/api/v1/community/feed` | Get Community Feed |
| POST | `/api/v1/community/mute/{muted_id}` | Mute User |
| DELETE | `/api/v1/community/mute/{muted_id}` | Unmute User |
| GET | `/api/v1/community/my-shares` | My Shares |
| POST | `/api/v1/community/share` | Share Workout |
| DELETE | `/api/v1/community/{share_id}` | Delete Share |
| GET | `/api/v1/community/{share_id}/comments` | Get Comments |
| POST | `/api/v1/community/{share_id}/comments` | Add Comment |
| POST | `/api/v1/community/{share_id}/like` | Like Workout |
| POST | `/api/v1/community/{share_id}/report` | Report Share |

### Content Hub

```bash
curl -X POST http://localhost:8000/api/v1/content/bookmark
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/content/bookmark` | Bookmark Content |
| GET | `/api/v1/content/bookmarks` | Get Bookmarks |
| POST | `/api/v1/content/engage` | Track Engagement |
| GET | `/api/v1/content/feed` | Get Content Feed |
| GET | `/api/v1/content/item/{content_id}` | Get Content Item |
| GET | `/api/v1/content/knowledge` | Get Health Knowledge |
| GET | `/api/v1/content/playlist/{workout_type}` | Get Workout Playlist |
| POST | `/api/v1/content/recommendations` | Get Recommendations |
| GET | `/api/v1/content/search` | Search Content |
| GET | `/api/v1/content/trending` | Get Trending |
| GET | `/api/v1/content/youtube/category/{category}` | Youtube Category |
| GET | `/api/v1/content/youtube/search` | Youtube Search |

### Continuous Learning

```bash
curl -X GET http://localhost:8000/api/v1/learning/accuracy
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/learning/accuracy` | Get Accuracy |
| GET | `/api/v1/learning/calibration/{prediction_type}` | Get Calibration |
| POST | `/api/v1/learning/feedback` | Record Feedback |
| POST | `/api/v1/learning/prediction` | Record Prediction |
| POST | `/api/v1/learning/recommendation-feedback` | Record Rec Feedback |
| GET | `/api/v1/learning/retrain-data` | Get Retrain Data |
| GET | `/api/v1/learning/status` | Get Learning Status |
| POST | `/api/v1/learning/trigger-retrain` | Trigger Retrain |
| GET | `/api/v1/learning/user/{user_id}` | Get User Feedback Summary |

### Conversational Memory

```bash
curl -X GET http://localhost:8000/api/v1/memory/context/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/memory/context/{user_id}` | Get Memory Context |
| GET | `/api/v1/memory/preferences/{user_id}` | Get Preferences |
| GET | `/api/v1/memory/retention` | Memory Retention |
| POST | `/api/v1/memory/session/end` | End Session |
| POST | `/api/v1/memory/session/start` | Start Session |
| POST | `/api/v1/memory/session/turn` | Add Turn |
| GET | `/api/v1/memory/status` | Get Memory Status |
| GET | `/api/v1/memory/topics/{user_id}` | Get Recent Topics |
| DELETE | `/api/v1/memory/{user_id}` | Forget User |

### Cycle Tracking

```bash
curl -X GET http://localhost:8000/api/v1/cycle/calendar
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/cycle/calendar` | Get Cycle Calendar |
| GET | `/api/v1/cycle/current` | Get Current Phase |
| POST | `/api/v1/cycle/log` | Log Cycle |
| DELETE | `/api/v1/cycle/log/{record_id}` | Delete Cycle Log |

### Daily Decision

```bash
curl -X POST http://localhost:8000/api/v1/decision/simulate
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/decision/simulate` | Decision Simulate |
| GET | `/api/v1/decision/today` | Decision Today |
| GET | `/api/v1/decision/{day}` | Decision On Day |

### Data Export

```bash
curl -X GET http://localhost:8000/api/v1/export/all
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/export/all` | Export All |
| GET | `/api/v1/export/formats` | Available Formats |
| GET | `/api/v1/export/{data_type}` | Export One |

### Diabetes Management

```bash
curl -X POST http://localhost:8000/api/v1/diabetes/carbs
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/diabetes/carbs` | Log Carbs |
| GET | `/api/v1/diabetes/carbs/database` | Get Carb Database |
| GET | `/api/v1/diabetes/carbs/search` | Search Carbs |
| GET | `/api/v1/diabetes/carbs/summary` | Get Carb Summary |
| POST | `/api/v1/diabetes/glucose` | Log Glucose |
| POST | `/api/v1/diabetes/glucose/import` | Import Glucose |
| GET | `/api/v1/diabetes/glucose/patterns` | Get Patterns |
| GET | `/api/v1/diabetes/glucose/readings` | Get Readings |
| GET | `/api/v1/diabetes/glucose/summary` | Get Summary |
| POST | `/api/v1/diabetes/insulin` | Log Insulin |
| GET | `/api/v1/diabetes/insulin/history` | Get Insulin History |
| GET | `/api/v1/diabetes/insulin/types` | Get Insulin Types |

### Diet Logging

```bash
curl -X GET http://localhost:8000/api/v1/diet/chart
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/diet/chart` | Get Daily Chart |
| GET | `/api/v1/diet/daily` | Get Daily Log |
| POST | `/api/v1/diet/log` | Log Meal |
| DELETE | `/api/v1/diet/meal/{meal_id}` | Delete Meal |
| POST | `/api/v1/diet/photo-log` | Photo Log Meal |
| GET | `/api/v1/diet/quick-add` | Get Quick Foods |
| POST | `/api/v1/diet/quick-add/{food_name}` | Quick Add Food |
| GET | `/api/v1/diet/suggestions` | Get Meal Suggestions |
| GET | `/api/v1/diet/targets` | Get Default Targets |

### Digital Detox

```bash
curl -X GET http://localhost:8000/api/v1/digital-detox/dopamine-fasting
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/digital-detox/dopamine-fasting` | Get Dopamine Fasting |
| GET | `/api/v1/digital-detox/focus-presets` | Get Focus Presets |
| POST | `/api/v1/digital-detox/log-usage` | Log Usage |
| POST | `/api/v1/digital-detox/profile` | Setup Profile |
| GET | `/api/v1/digital-detox/program/{level}` | Get Detox Program |
| GET | `/api/v1/digital-detox/wellness-score/{user_id}` | Get Wellness Score |

### Digital Wellbeing

```bash
curl -X POST http://localhost:8000/api/v1/wellbeing/detox-plan
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/wellbeing/detox-plan` | Generate Detox Plan |
| GET | `/api/v1/wellbeing/focus-mode` | Get Focus Mode |
| GET | `/api/v1/wellbeing/health-correlations` | Get Health Correlations |
| GET | `/api/v1/wellbeing/insights` | Get Usage Insights |
| POST | `/api/v1/wellbeing/log` | Log App Usage |
| GET | `/api/v1/wellbeing/notifications` | Get Notification Analysis |
| GET | `/api/v1/wellbeing/report` | Get Screen Time Report |

### Drug Interactions

```bash
curl -X POST http://localhost:8000/api/v1/drug-interactions/check
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/drug-interactions/check` | Check Interactions |
| POST | `/api/v1/drug-interactions/food-interactions` | Check Food Interactions |

### E2E Encryption

```bash
curl -X GET http://localhost:8000/api/v1/encryption/algorithms
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/encryption/algorithms` | Get Algorithms |
| GET | `/api/v1/encryption/audit/{user_id}` | Get Audit Trail |
| GET | `/api/v1/encryption/compliance` | Get Compliance Status |
| POST | `/api/v1/encryption/decrypt` | Decrypt Data |
| POST | `/api/v1/encryption/encrypt` | Encrypt Data |
| POST | `/api/v1/encryption/key/rotate` | Rotate Key |
| POST | `/api/v1/encryption/master-key/generate` | Generate Master Key |
| GET | `/api/v1/encryption/records` | List Records |
| DELETE | `/api/v1/encryption/records/{record_id}` | Delete Record |
| POST | `/api/v1/encryption/share` | Create Secure Share |
| POST | `/api/v1/encryption/share/revoke` | Revoke Share |
| GET | `/api/v1/encryption/shares` | List Shares |

### ECG & HRV Signal Processing

```bash
curl -X POST http://localhost:8000/api/v1/biometrics/ecg/process
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/biometrics/ecg/process` | Process ECG signal and detect R-peaks |

### Emergency SOS

```bash
curl -X POST http://localhost:8000/api/v1/emergency/activate
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/emergency/activate` | Activate Sos |
| POST | `/api/v1/emergency/cancel/{alert_id}` | Cancel Sos |
| POST | `/api/v1/emergency/confirm/{alert_id}` | Confirm Sos |
| POST | `/api/v1/emergency/contact` | Add Contact |
| DELETE | `/api/v1/emergency/contact/{contact_id}` | Remove Contact |
| GET | `/api/v1/emergency/contacts` | Get Contacts |
| GET | `/api/v1/emergency/emergency-card` | Get Emergency Card |
| POST | `/api/v1/emergency/fall-detection` | Check Fall |
| GET | `/api/v1/emergency/history` | Get Alert History |
| POST | `/api/v1/emergency/medical-info` | Set Medical Info |
| GET | `/api/v1/emergency/medical-info` | Get Medical Info |
| GET | `/api/v1/emergency/safety-check/active` | Get Active Safety Checks |
| GET | `/api/v1/emergency/safety-check/history` | Get Safety Check History |
| POST | `/api/v1/emergency/safety-check/respond` | Respond Safety Check |
| POST | `/api/v1/emergency/safety-check/start` | Start Safety Check |

### Environmental Health

```bash
curl -X POST http://localhost:8000/api/v1/environmental/air-quality
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/environmental/air-quality` | Record Air Quality |
| GET | `/api/v1/environmental/air-quality/{location}` | Get Air Quality |
| GET | `/api/v1/environmental/indoor-air-tips` | Get Indoor Tips |
| GET | `/api/v1/environmental/outdoor-safety/{location}` | Get Outdoor Safety |
| POST | `/api/v1/environmental/uv-index` | Record Uv Index |
| GET | `/api/v1/environmental/uv-index/{location}` | Get Uv Index |

### Exercises

```bash
curl -X GET http://localhost:8000/api/v1/exercises
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/exercises` | List Exercises |
| POST | `/api/v1/exercises/search` | Search Exercises |
| GET | `/api/v1/exercises/{exercise_id}` | Get Exercise |
| POST | `/api/v1/exercises/{exercise_id}/alternatives` | Find Alternatives |

### Family Network

```bash
curl -X GET http://localhost:8000/api/v1/family-network/audit
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/family-network/audit` | Get Audit History |
| POST | `/api/v1/family-network/connection/pause` | Pause Connection |
| POST | `/api/v1/family-network/connection/resume` | Resume Connection |
| POST | `/api/v1/family-network/connection/revoke` | Revoke Connection |
| GET | `/api/v1/family-network/connections` | Get Connections |
| POST | `/api/v1/family-network/invite` | Send Invite |
| POST | `/api/v1/family-network/invite/accept` | Accept Invite |
| POST | `/api/v1/family-network/invite/decline` | Decline Invite |
| GET | `/api/v1/family-network/invites` | Get Invites |
| GET | `/api/v1/family-network/member/{connection_id}` | Member Summary |
| POST | `/api/v1/family-network/permissions` | Set Permissions |
| POST | `/api/v1/family-network/permissions/check` | Check Permission |
| POST | `/api/v1/family-network/permissions/revoke` | Revoke Permission |
| GET | `/api/v1/family-network/permissions/{connection_id}` | Get Permissions |

### Fatigue Pacing

```bash
curl -X POST http://localhost:8000/api/v1/fatigue-pacing/crash
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/fatigue-pacing/crash` | Log Crash |
| POST | `/api/v1/fatigue-pacing/day` | Log Day |
| PUT | `/api/v1/fatigue-pacing/resting-hr` | Set Resting Hr |
| GET | `/api/v1/fatigue-pacing/summary` | Summary |

### Fertility Tracking

```bash
curl -X GET http://localhost:8000/api/v1/fertility/insights/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/fertility/insights/{user_id}` | Get Insights |
| POST | `/api/v1/fertility/log` | Log Daily |
| GET | `/api/v1/fertility/predict/{user_id}` | Predict Cycle |
| POST | `/api/v1/fertility/profile` | Setup Profile |

### First Aid

```bash
curl -X POST http://localhost:8000/api/v1/first-aid/assess
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/first-aid/assess` | Assess Emergency |
| GET | `/api/v1/first-aid/cpr` | Get Cpr Training |
| GET | `/api/v1/first-aid/cpr/all` | Get All Cpr Training |
| GET | `/api/v1/first-aid/first-aid-kit` | Get First Aid Kit Guide |
| GET | `/api/v1/first-aid/preparedness` | Get Disaster Preparedness |
| GET | `/api/v1/first-aid/protocols` | Get All Protocols |
| GET | `/api/v1/first-aid/protocols/{emergency_type}` | Get Protocol |

### Fitness Assessment

```bash
curl -X POST http://localhost:8000/api/v1/fitness/one-rm
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/fitness/one-rm` | Calculate One Rm |
| POST | `/api/v1/fitness/test` | Run Fitness Test |
| GET | `/api/v1/fitness/tests` | List Tests |

### Fitness Challenges

```bash
curl -X GET http://localhost:8000/api/v1/challenges
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/challenges` | List Challenges |
| POST | `/api/v1/challenges` | Create Challenge |
| GET | `/api/v1/challenges/builtin` | Get Builtin Challenges |
| GET | `/api/v1/challenges/categories` | List Categories |
| POST | `/api/v1/challenges/join/{challenge_id}` | Join Challenge |
| DELETE | `/api/v1/challenges/{challenge_id}` | Leave Challenge |
| GET | `/api/v1/challenges/{challenge_id}/leaderboard` | Get Leaderboard |
| POST | `/api/v1/challenges/{challenge_id}/log` | Log Daily Progress |
| GET | `/api/v1/challenges/{challenge_id}/my-progress` | My Progress |

### Form Check

```bash
curl -X POST http://localhost:8000/api/v1/form-check/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/form-check/analyze` | Analyze Form |
| POST | `/api/v1/form-check/analyze-batch` | Analyze Form Batch |
| GET | `/api/v1/form-check/exercises` | Supported Exercises |

### GPS Tracking

```bash
curl -X GET http://localhost:8000/api/v1/gps
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/gps` | List Routes |
| POST | `/api/v1/gps/start` | Start Route |
| GET | `/api/v1/gps/{route_id}` | Get Route |
| POST | `/api/v1/gps/{route_id}/finish` | Finish Route |
| POST | `/api/v1/gps/{route_id}/points` | Add Route Points |

### Genomics

```bash
curl -X POST http://localhost:8000/api/v1/genomics/apoe
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/genomics/apoe` | Show Apoe |
| POST | `/api/v1/genomics/drug-check` | Drug Check |
| GET | `/api/v1/genomics/report` | Report |
| DELETE | `/api/v1/genomics/report` | Delete Report |
| POST | `/api/v1/genomics/upload` | Upload |

### Goals

```bash
curl -X GET http://localhost:8000/api/v1/goals
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/goals` | List Goals |
| POST | `/api/v1/goals` | Create Goal |
| GET | `/api/v1/goals/stats` | Goal Stats |
| DELETE | `/api/v1/goals/{goal_id}` | Delete Goal |
| GET | `/api/v1/goals/{goal_id}/milestones` | Get Milestones |
| POST | `/api/v1/goals/{goal_id}/update` | Update Goal Progress |

### Government Schemes

```bash
curl -X GET http://localhost:8000/api/v1/government-schemes/categories
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/government-schemes/categories` | Get Categories |
| POST | `/api/v1/government-schemes/eligibility` | Check Eligibility |
| GET | `/api/v1/government-schemes/list` | List Schemes |
| POST | `/api/v1/government-schemes/search` | Search Schemes |
| GET | `/api/v1/government-schemes/{scheme_id}` | Get Scheme |

### HRV

```bash
curl -X POST http://localhost:8000/api/v1/hrv/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/hrv/analyze` | Analyze Recording |
| POST | `/api/v1/hrv/biofeedback` | Biofeedback Session |
| GET | `/api/v1/hrv/breathing-pattern` | Breathing Pattern |
| GET | `/api/v1/hrv/trend` | Hrv Trend |
| GET | `/api/v1/hrv/zones` | Hrv Zones |

### Health Calendar

```bash
curl -X POST http://localhost:8000/api/v1/health-calendar/appointment
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/health-calendar/appointment` | Add Appointment |
| GET | `/api/v1/health-calendar/appointments` | Get Appointments |
| GET | `/api/v1/health-calendar/appointments/upcoming` | Get Upcoming |
| POST | `/api/v1/health-calendar/cycle/log` | Log Period |
| GET | `/api/v1/health-calendar/cycle/predictions` | Get Predictions |
| GET | `/api/v1/health-calendar/cycle/summary` | Get Cycle Summary |
| POST | `/api/v1/health-calendar/medication` | Add Medication |
| GET | `/api/v1/health-calendar/medications` | Get Medications |
| GET | `/api/v1/health-calendar/medications/adherence` | Get Adherence |
| POST | `/api/v1/health-calendar/symptoms` | Log Symptoms |
| GET | `/api/v1/health-calendar/symptoms` | Get Symptoms |

### Health Conditions

```bash
curl -X POST http://localhost:8000/api/v1/health/conditions
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/health/conditions` | Log Condition |
| GET | `/api/v1/health/conditions` | Get Conditions |
| POST | `/api/v1/health/episodes` | Log Episode |
| GET | `/api/v1/health/episodes` | Get Episodes |
| GET | `/api/v1/health/exercise-restrictions` | Get Exercise Restrictions |
| POST | `/api/v1/health/medications` | Log Medication |
| GET | `/api/v1/health/medications` | Get Medications |
| GET | `/api/v1/health/medications/schedule` | Get Medication Schedule |
| POST | `/api/v1/health/physio` | Log Physio Plan |
| GET | `/api/v1/health/physio` | Get Physio Plans |
| GET | `/api/v1/health/profile-summary` | Get Health Profile Summary |

### Health Connect Sync

```bash
curl -X GET http://localhost:8000/api/v1/device-data/daily
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/device-data/daily` | Daily |
| POST | `/api/v1/device-data/delete` | Delete Records |
| POST | `/api/v1/device-data/import` | Import Records |
| GET | `/api/v1/device-data/rest-activity` | Rest Activity |
| GET | `/api/v1/device-data/status` | Status |

### Health Data

```bash
curl -X POST http://localhost:8000/api/v1/health-data/batch
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/health-data/batch` | Add Batch Records |
| GET | `/api/v1/health-data/categories` | Get Data Categories |
| GET | `/api/v1/health-data/latest/{measurement_type}` | Get Latest Record |
| GET | `/api/v1/health-data/measurement-types` | Get Measurement Types |
| POST | `/api/v1/health-data/record` | Add Health Record |
| GET | `/api/v1/health-data/records` | Get Health Records |
| GET | `/api/v1/health-data/summary` | Get Health Summary |

### Health Equity

```bash
curl -X GET http://localhost:8000/api/v1/health-equity/communities
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/health-equity/communities` | List Communities |
| POST | `/api/v1/health-equity/community/create` | Create Community |
| GET | `/api/v1/health-equity/interventions` | Get Interventions |
| POST | `/api/v1/health-equity/outcome/log` | Log Outcome |
| GET | `/api/v1/health-equity/recommendations/{community_id}` | Get Recommendations |
| POST | `/api/v1/health-equity/resource/add` | Add Resource |
| GET | `/api/v1/health-equity/resources/{community_id}` | Get Resources |
| GET | `/api/v1/health-equity/sdoh-categories` | Get Sdoh Categories |
| POST | `/api/v1/health-equity/sdoh/score` | Calculate Sdoh |

### Health Notepad

```bash
curl -X POST http://localhost:8000/api/v1/notepad/add
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/notepad/add` | Add Note |
| GET | `/api/v1/notepad/categories` | Get Categories |
| DELETE | `/api/v1/notepad/note/{user_id}/{note_id}` | Delete Note |
| GET | `/api/v1/notepad/notes/{user_id}` | Get Notes |
| POST | `/api/v1/notepad/pin/{user_id}/{note_id}` | Pin Note |
| GET | `/api/v1/notepad/summary/{user_id}` | Get Summary |

### Health Passport

```bash
curl -X POST http://localhost:8000/api/v1/passport/certificate/generate
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/passport/certificate/generate` | Generate Certificate |
| POST | `/api/v1/passport/create` | Create Passport |
| POST | `/api/v1/passport/lab/add` | Add Lab Result |
| GET | `/api/v1/passport/regions` | Get Regions |
| GET | `/api/v1/passport/travel/{user_id}/{region}` | Check Travel |
| POST | `/api/v1/passport/vaccination/add` | Add Vaccination |
| GET | `/api/v1/passport/vaccinations/{user_id}` | Get Vaccination Status |
| GET | `/api/v1/passport/vaccinations/{user_id}/records` | List Vaccinations |
| DELETE | `/api/v1/passport/vaccinations/{user_id}/{record_id}` | Delete Vaccination |
| GET | `/api/v1/passport/vaccines` | Get Vaccines |
| GET | `/api/v1/passport/{user_id}` | Get Passport |

### Health Risk

```bash
curl -X POST http://localhost:8000/api/v1/health-risk/idrs
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/health-risk/idrs` | Indian Diabetes Risk Score |

### Health Savings

```bash
curl -X GET http://localhost:8000/api/v1/health-savings/account-types
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/health-savings/account-types` | Get Account Types |
| POST | `/api/v1/health-savings/account/create` | Create Account |
| GET | `/api/v1/health-savings/categories` | Get Categories |
| POST | `/api/v1/health-savings/contribute` | Contribute |
| GET | `/api/v1/health-savings/eligibility/{category}` | Check Eligibility |
| POST | `/api/v1/health-savings/expense` | Record Expense |
| GET | `/api/v1/health-savings/summary/{user_id}` | Get Summary |
| GET | `/api/v1/health-savings/transactions/{user_id}` | Get Transactions |

### HealthKit Bridge

```bash
curl -X POST http://localhost:8000/api/v1/healthkit/compatibility
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/healthkit/compatibility` | Compatibility |
| POST | `/api/v1/healthkit/heart-rate` | Heart Rate Analysis |
| POST | `/api/v1/healthkit/import` | Import Healthkit |
| POST | `/api/v1/healthkit/sleep` | Sleep Analysis |
| POST | `/api/v1/healthkit/summary` | Healthkit Summary |
| POST | `/api/v1/healthkit/workouts` | Workout Summary |

### Hospital Finder

```bash
curl -X GET http://localhost:8000/api/v1/hospitals/nearby
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/hospitals/nearby` | Find Nearby |

### Hospital at Home

```bash
curl -X POST http://localhost:8000/api/v1/hospital-at-home/admit
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/hospital-at-home/admit` | Admit Patient |
| GET | `/api/v1/hospital-at-home/conditions` | Get Conditions |
| POST | `/api/v1/hospital-at-home/discharge` | Create Discharge |
| GET | `/api/v1/hospital-at-home/discharge-criteria` | Get Discharge Criteria |
| GET | `/api/v1/hospital-at-home/escalation-levels` | Get Escalation Levels |
| GET | `/api/v1/hospital-at-home/escalations/{user_id}` | Get Escalations |
| GET | `/api/v1/hospital-at-home/status/{user_id}` | Get Status |
| POST | `/api/v1/hospital-at-home/vital/log` | Log Vital |

### Hydration

```bash
curl -X GET http://localhost:8000/api/v1/hydration/daily/{date}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/hydration/daily/{date}` | Get Daily |
| GET | `/api/v1/hydration/goal` | Get Goal |
| PUT | `/api/v1/hydration/goal` | Update Goal |
| POST | `/api/v1/hydration/log` | Log Hydration |
| DELETE | `/api/v1/hydration/log/{log_id}` | Delete Log |
| GET | `/api/v1/hydration/logs` | List Logs |
| GET | `/api/v1/hydration/quick-add` | Quick Add Options |
| GET | `/api/v1/hydration/stats` | Get Stats |
| GET | `/api/v1/hydration/today` | Get Today |

### Injury Risk Prediction

```bash
curl -X POST http://localhost:8000/api/v1/injury-risk/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/injury-risk/analyze` | Analyze Injury Risk |
| GET | `/api/v1/injury-risk/region/{user_id}/{region}` | Get Region Risk |
| GET | `/api/v1/injury-risk/regions` | List Monitored Regions |
| GET | `/api/v1/injury-risk/status` | Get Injury Risk Status |
| GET | `/api/v1/injury-risk/trend/{user_id}` | Get Risk Trend |

### Internationalization

```bash
curl -X GET http://localhost:8000/api/v1/i18n/format/number
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/i18n/format/number` | Format Num |
| GET | `/api/v1/i18n/locale/{locale}` | Locale Config |
| GET | `/api/v1/i18n/locales` | Locales |
| GET | `/api/v1/i18n/strings/{locale}` | Get Strings |
| GET | `/api/v1/i18n/translate` | Translate |

### Location Tracking

```bash
curl -X GET http://localhost:8000/api/v1/location/daily-summary
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/location/daily-summary` | Get Daily Summary |
| GET | `/api/v1/location/history` | Get Route History |
| POST | `/api/v1/location/pause` | Pause Tracking |
| POST | `/api/v1/location/point` | Add Location Point |
| POST | `/api/v1/location/profile` | Set Profile |
| POST | `/api/v1/location/resume` | Resume Tracking |
| POST | `/api/v1/location/start` | Start Tracking |
| GET | `/api/v1/location/status` | Get Tracking Status |
| POST | `/api/v1/location/stop` | Stop Tracking |

### Longevity

```bash
curl -X POST http://localhost:8000/api/v1/longevity/assess
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/longevity/assess` | Assess Longevity |
| GET | `/api/v1/longevity/comparison/{user_id}` | Get Comparison |
| POST | `/api/v1/longevity/intervention` | Track Intervention |
| GET | `/api/v1/longevity/recommendations/{user_id}` | Get Recommendations |

### Medical Imaging

```bash
curl -X POST http://localhost:8000/api/v1/medical-imaging/analyze-lesion
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/medical-imaging/analyze-lesion` | Analyze Skin Lesion |
| POST | `/api/v1/medical-imaging/detect-rash` | Detect Rash |
| POST | `/api/v1/medical-imaging/measure-photo` | Measure Photo |

### Medication Reminders

```bash
curl -X POST http://localhost:8000/api/v1/medication/add
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/medication/add` | Add Medication |
| GET | `/api/v1/medication/adherence` | Get Adherence |
| POST | `/api/v1/medication/dose` | Log Dose |
| GET | `/api/v1/medication/drug-info` | Drug Info |
| GET | `/api/v1/medication/india-search` | India Search |
| GET | `/api/v1/medication/list` | List Medications |
| GET | `/api/v1/medication/refills` | Get Refill Alerts |
| GET | `/api/v1/medication/today` | Get Today Schedule |

### Meditation

```bash
curl -X GET http://localhost:8000/api/v1/meditation
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/meditation` | List Sessions |
| GET | `/api/v1/meditation/recommend/quick` | Recommend |
| GET | `/api/v1/meditation/{session_id}` | Get Session Detail |

### Mental Health

```bash
curl -X POST http://localhost:8000/api/v1/mental-health
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/mental-health` | Log Mood |
| GET | `/api/v1/mental-health` | Get Mood Trend |
| GET | `/api/v1/mental-health/breathing-exercises` | List Breathing Exercises |
| GET | `/api/v1/mental-health/breathing-exercises/{exercise_id}` | Get Breathing Exercise |
| GET | `/api/v1/mental-health/questionnaires` | Questionnaire History |
| GET | `/api/v1/mental-health/questionnaires/{qid}` | Get Questionnaire |
| POST | `/api/v1/mental-health/questionnaires/{qid}` | Submit Questionnaire |
| POST | `/api/v1/mental-health/thought-records` | Add Thought Record |
| GET | `/api/v1/mental-health/thought-records` | List Thought Records |

### Misinformation Detection

```bash
curl -X POST http://localhost:8000/api/v1/misinformation/check
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/misinformation/check` | Check Forward |

### Moderation

```bash
curl -X POST http://localhost:8000/api/v1/moderation/check
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/moderation/check` | Moderate Content |
| GET | `/api/v1/moderation/flagged` | Get Flagged |
| GET | `/api/v1/moderation/helplines/{country}` | Get Helplines |
| POST | `/api/v1/moderation/report` | Report Content |

### Modules Health

```bash
curl -X GET http://localhost:8000/api/v1/modules-health/health
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/modules-health/health` | Check that all extracted modules are importable |

### Music Playlists

```bash
curl -X POST http://localhost:8000/api/v1/music-playlists/generate
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/music-playlists/generate` | Generate Playlist |
| GET | `/api/v1/music-playlists/genres` | List Genres |
| GET | `/api/v1/music-playlists/phase/{set_number}/{total_sets}` | Get Current Phase |

### NL Workout Logging

```bash
curl -X POST http://localhost:8000/api/v1/nl-workout
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/nl-workout` | Parse Workout Text |
| POST | `/api/v1/nl-workout/batch` | Batch Parse Workouts |
| GET | `/api/v1/nl-workout/context/{user_id}` | Get Coaching Context |

### Notifications

```bash
curl -X GET http://localhost:8000/api/v1/notifications
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/notifications` | List Notifications |
| GET | `/api/v1/notifications/preferences` | Get Preferences |
| PUT | `/api/v1/notifications/preferences` | Set Preferences |
| POST | `/api/v1/notifications/push` | Send Push |
| POST | `/api/v1/notifications/recovery-checkin` | Set Recovery Checkin |
| POST | `/api/v1/notifications/setup-defaults` | Setup Default Notifications |
| POST | `/api/v1/notifications/sleep-reminder` | Set Sleep Reminder |
| POST | `/api/v1/notifications/workout-reminder` | Set Workout Reminder |
| DELETE | `/api/v1/notifications/{notification_id}` | Remove Notification |

### Nutrition

```bash
curl -X GET http://localhost:8000/api/v1/nutrition/daily
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/nutrition/daily` | Get Daily Summary |
| GET | `/api/v1/nutrition/meals` | List Meals |
| POST | `/api/v1/nutrition/meals` | Log Meal |
| DELETE | `/api/v1/nutrition/meals/{meal_id}` | Delete Meal |
| GET | `/api/v1/nutrition/targets` | Get Targets |

### Observability

```bash
curl -X GET http://localhost:8000/metrics
```

| Method | Path | Summary |
|---|---|---|
| GET | `/metrics` | Metrics Endpoint |
| GET | `/metrics/summary` | Metrics Summary |

### Peer Support

```bash
curl -X POST http://localhost:8000/api/v1/peer-support/check-in
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/peer-support/check-in` | Check In |
| POST | `/api/v1/peer-support/circle` | Create Circle |
| POST | `/api/v1/peer-support/circle/{circle_id}/join` | Join Circle |
| GET | `/api/v1/peer-support/circles` | List Circles |
| GET | `/api/v1/peer-support/circles/{circle_id}/messages` | Circle Messages |
| POST | `/api/v1/peer-support/crisis` | Escalate Crisis |
| GET | `/api/v1/peer-support/find-peer/{user_id}` | Find Peer |
| POST | `/api/v1/peer-support/messages` | Send Message |
| GET | `/api/v1/peer-support/messages/{user_id}` | Get Messages |
| POST | `/api/v1/peer-support/profile` | Create Profile |
| POST | `/api/v1/peer-support/report` | Report Member |

### Periodization

```bash
curl -X GET http://localhost:8000/api/v1/periodization
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/periodization` | Get Current Plan |
| POST | `/api/v1/periodization` | Generate Plan |
| GET | `/api/v1/periodization/available` | Available Plans |

### Physical Therapy

```bash
curl -X GET http://localhost:8000/api/v1/rehab/exercise-library
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/rehab/exercise-library` | Get Exercise Library |
| POST | `/api/v1/rehab/exercise/log` | Log Exercise |
| GET | `/api/v1/rehab/milestones/{injury_type}` | Get Milestones |
| GET | `/api/v1/rehab/pain-trend` | Get Pain Trend |
| POST | `/api/v1/rehab/program/start` | Start Program |
| GET | `/api/v1/rehab/programs` | Get Programs |
| GET | `/api/v1/rehab/programs/{injury_type}` | Get Program |
| POST | `/api/v1/rehab/progress` | Log Progress |
| GET | `/api/v1/rehab/progress/{program_id}` | Get Progress |
| GET | `/api/v1/rehab/recovery-estimate/{injury_type}` | Get Recovery Estimate |

### Posture Analysis

```bash
curl -X POST http://localhost:8000/api/v1/posture/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/posture/analyze` | Analyze Posture |
| GET | `/api/v1/posture/ergonomic-tips` | Get Ergonomic Tips |
| GET | `/api/v1/posture/exercises` | Get Corrective Exercises |
| GET | `/api/v1/posture/improvement-plan` | Get Improvement Plan |
| POST | `/api/v1/posture/monitor/check` | Check Posture |
| POST | `/api/v1/posture/monitor/start` | Start Monitoring |
| GET | `/api/v1/posture/score-history` | Get Score History |

### Precision Nutrition

```bash
curl -X GET http://localhost:8000/api/v1/precision-nutrition/daily-summary/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/precision-nutrition/daily-summary/{user_id}` | Get Daily Summary |
| GET | `/api/v1/precision-nutrition/food-database` | Get Food Database |
| GET | `/api/v1/precision-nutrition/food-recommendations/{user_id}` | Get Food Recommendations |
| POST | `/api/v1/precision-nutrition/food/log` | Log Food |
| GET | `/api/v1/precision-nutrition/meal-plan/{user_id}` | Get Meal Plan |
| GET | `/api/v1/precision-nutrition/metabolic-types` | Get Metabolic Types |
| GET | `/api/v1/precision-nutrition/microbiome-types` | Get Microbiome Types |
| POST | `/api/v1/precision-nutrition/profile/create` | Create Profile |
| GET | `/api/v1/precision-nutrition/profile/{user_id}` | Get Profile |
| GET | `/api/v1/precision-nutrition/supplements/{user_id}/{goal}` | Get Supplements |

### Pregnancy Tracking

```bash
curl -X POST http://localhost:8000/api/v1/pregnancy/contractions
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/pregnancy/contractions` | Contraction Timer |
| POST | `/api/v1/pregnancy/kick-counter` | Kick Counter |
| GET | `/api/v1/pregnancy/kick-history/{user_id}` | Get Kick History |
| POST | `/api/v1/pregnancy/log` | Log Daily |
| GET | `/api/v1/pregnancy/postpartum` | Get Postpartum Guide |
| POST | `/api/v1/pregnancy/setup` | Setup Pregnancy |
| GET | `/api/v1/pregnancy/week-info/{user_id}` | Get Week Info |

### Preventive Screening

```bash
curl -X POST http://localhost:8000/api/v1/screening/log
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/screening/log` | Log Check |
| POST | `/api/v1/screening/profile` | Set Profile |
| GET | `/api/v1/screening/schedule` | Schedule |

### Privacy Dashboard

```bash
curl -X GET http://localhost:8000/api/v1/privacy/access-history
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/privacy/access-history` | Get Access History |
| GET | `/api/v1/privacy/consent` | Get Consent |
| PUT | `/api/v1/privacy/consent` | Put Consent |
| GET | `/api/v1/privacy/consent/history` | Consent History |
| GET | `/api/v1/privacy/consent/purposes` | Consent Purposes |
| GET | `/api/v1/privacy/data-categories` | Get Data Categories |
| GET | `/api/v1/privacy/documents` | List Documents |
| GET | `/api/v1/privacy/documents/{doc_id}` | Get Document |
| GET | `/api/v1/privacy/export` | Get Export Options |
| POST | `/api/v1/privacy/guardian/resend` | Resend Guardian |
| GET | `/api/v1/privacy/guardian/{token}` | Guardian Form |
| POST | `/api/v1/privacy/guardian/{token}` | Guardian Submit |
| GET | `/api/v1/privacy/overview` | Get Privacy Overview |
| POST | `/api/v1/privacy/revoke` | Revoke Access |

### Progress Photos

```bash
curl -X GET http://localhost:8000/api/v1/progress-photos
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/progress-photos` | List Photos |
| POST | `/api/v1/progress-photos` | Log Photo |
| GET | `/api/v1/progress-photos/compare` | Compare Photos |
| DELETE | `/api/v1/progress-photos/{photo_id}` | Delete Photo |

### Rate Limiting

```bash
curl -X GET http://localhost:8000/api/v1/rate-limit/check/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/rate-limit/check/{user_id}` | Check Rate Limit |
| POST | `/api/v1/rate-limit/log` | Log Request |
| GET | `/api/v1/rate-limit/stats/{user_id}` | Get Usage Stats |
| POST | `/api/v1/rate-limit/tier` | Set Tier |
| GET | `/api/v1/rate-limit/tiers` | Get Tiers |

### Real-Time Monitoring

```bash
curl -X GET http://localhost:8000/api/v1/realtime/alerts/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/realtime/alerts/{user_id}` | Get Alerts |
| POST | `/api/v1/realtime/device/register` | Register Device |
| GET | `/api/v1/realtime/history/{user_id}` | Get History |
| POST | `/api/v1/realtime/session/start` | Start Session |
| GET | `/api/v1/realtime/session/{session_id}` | Get Session |
| POST | `/api/v1/realtime/session/{session_id}/stop` | Stop Session |
| GET | `/api/v1/realtime/thresholds` | Get Thresholds |
| POST | `/api/v1/realtime/vital` | Process Vital |

### Recovery Logs

```bash
curl -X POST http://localhost:8000/api/v1/recovery-logs
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/recovery-logs` | Create Recovery Log |
| GET | `/api/v1/recovery-logs` | List Recovery Logs |
| GET | `/api/v1/recovery-logs/today` | Recovery Today |

### Remote Monitoring

```bash
curl -X GET http://localhost:8000/api/v1/remote-monitoring/dashboard/{patient_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/remote-monitoring/dashboard/{patient_id}` | Get Monitoring Dashboard |
| GET | `/api/v1/remote-monitoring/devices` | Get Device Types |
| POST | `/api/v1/remote-monitoring/process-reading` | Process Vital Reading |
| POST | `/api/v1/remote-monitoring/register-device` | Register Device |
| GET | `/api/v1/remote-monitoring/trends/{patient_id}` | Get Vital Trends |

### Remote Photoplethysmography

```bash
curl -X POST http://localhost:8000/api/v1/rppg/estimate-hr-chrom
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/rppg/estimate-hr-chrom` | Estimate heart rate using CHROM method |
| POST | `/api/v1/rppg/estimate-hr-green` | Estimate heart rate using Green channel method |
| GET | `/api/v1/rppg/methods` | List available rPPG methods |

### Respiratory Training

```bash
curl -X GET http://localhost:8000/api/v1/respiratory/asthma-program
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/respiratory/asthma-program` | Get Asthma Program |
| POST | `/api/v1/respiratory/breath-hold` | Log Breath Hold |
| GET | `/api/v1/respiratory/copd-program` | Get Copd Program |
| GET | `/api/v1/respiratory/exercises` | Get Exercises |
| GET | `/api/v1/respiratory/exercises/{exercise_id}` | Get Exercise |
| GET | `/api/v1/respiratory/history` | Get History |
| GET | `/api/v1/respiratory/lung-capacity` | Estimate Lung Capacity |
| POST | `/api/v1/respiratory/session/complete/{session_id}` | Complete Session |
| POST | `/api/v1/respiratory/session/start` | Start Session |

### Security

```bash
curl -X GET http://localhost:8000/api/v1/security/access-summary/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/security/access-summary/{user_id}` | Get Access Summary |
| POST | `/api/v1/security/access/log` | Log Data Access |
| POST | `/api/v1/security/audit/log` | Log Audit Event |
| GET | `/api/v1/security/audit/{user_id}` | Get Audit Logs |
| GET | `/api/v1/security/compliance/{standard}` | Check Compliance |
| GET | `/api/v1/security/encryption-methods` | Get Encryption Methods |
| GET | `/api/v1/security/standards` | Get Compliance Standards |

### Senior Health

```bash
curl -X GET http://localhost:8000/api/v1/senior-health/balance-exercises
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/senior-health/balance-exercises` | Balance Exercises |
| GET | `/api/v1/senior-health/fall-check` | Fall Check Questions |
| POST | `/api/v1/senior-health/fall-check` | Fall Check |
| GET | `/api/v1/senior-health/home-safety` | Home Safety |

### Sensor Hub

```bash
curl -X GET http://localhost:8000/api/v1/sensors/buffer/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/sensors/buffer/{user_id}` | Get Sensor Buffer |
| GET | `/api/v1/sensors/status/{user_id}` | Get Sensor Status |

### Simulator

```bash
curl -X POST http://localhost:8000/api/v1/simulator
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/simulator` | Simulate Data |
| GET | `/api/v1/simulator/quick` | Quick Simulate |

### Skin Health

```bash
curl -X GET http://localhost:8000/api/v1/skin/cancer-risk
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/skin/cancer-risk` | Get Cancer Risk |
| GET | `/api/v1/skin/dermatology-report` | Get Report |
| POST | `/api/v1/skin/mole` | Add Mole |
| GET | `/api/v1/skin/mole/{mole_id}` | Get Mole |
| GET | `/api/v1/skin/mole/{mole_id}/history` | Get Mole History |
| POST | `/api/v1/skin/mole/{mole_id}/measure` | Measure Mole |
| POST | `/api/v1/skin/mole/{mole_id}/photo` | Measure Mole Photo |
| GET | `/api/v1/skin/moles` | Get Moles |
| POST | `/api/v1/skin/skin-type` | Assess Skin Type |
| POST | `/api/v1/skin/uv` | Log Uv |
| GET | `/api/v1/skin/uv-history` | Get Uv History |

### Sleep

```bash
curl -X GET http://localhost:8000/api/v1/sleep/alertness
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/sleep/alertness` | Alertness Today |
| GET | `/api/v1/sleep/analysis` | Get Sleep Analysis |
| POST | `/api/v1/sleep/architecture` | Sleep Architecture |
| POST | `/api/v1/sleep/logs` | Log Sleep |
| GET | `/api/v1/sleep/logs` | List Sleep Logs |
| DELETE | `/api/v1/sleep/logs/{log_id}` | Delete Sleep Log |
| POST | `/api/v1/sleep/oximetry` | Overnight Oximetry |
| POST | `/api/v1/sleep/pap` | Pap Therapy |
| GET | `/api/v1/sleep/profile` | Get Profile |
| PUT | `/api/v1/sleep/profile` | Set Profile |
| POST | `/api/v1/sleep/smart-alarm` | Smart Alarm Check |
| POST | `/api/v1/sleep/stages` | Stage From Sensors |

### Sleep Audio

```bash
curl -X POST http://localhost:8000/api/v1/sleep-audio/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/sleep-audio/analyze` | Analyze Night |
| GET | `/api/v1/sleep-audio/remediation` | Get Remediation |
| GET | `/api/v1/sleep-audio/trends/{user_id}` | Get Trends |

### Stress Management

```bash
curl -X GET http://localhost:8000/api/v1/stress/breathing-exercises
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/stress/breathing-exercises` | Get Breathing Exercise |
| POST | `/api/v1/stress/evaluations` | Create Stress Evaluation |
| GET | `/api/v1/stress/interventions` | Get Intervention Effectiveness |
| POST | `/api/v1/stress/log` | Log Stress |
| GET | `/api/v1/stress/micro-breaks` | Get Micro Breaks |
| GET | `/api/v1/stress/pmr` | Get Pmr Script |
| GET | `/api/v1/stress/trends` | Get Stress Trends |

### Stroke Rehab

```bash
curl -X GET http://localhost:8000/api/v1/stroke-rehab/brain-exercises
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/stroke-rehab/brain-exercises` | Get Brain Exercises |
| POST | `/api/v1/stroke-rehab/exercises` | Get Exercises For Deficit |
| GET | `/api/v1/stroke-rehab/exercises/cognitive` | Get Cognitive Exercises |
| GET | `/api/v1/stroke-rehab/exercises/motor` | Get Motor Exercises |
| GET | `/api/v1/stroke-rehab/exercises/speech` | Get Speech Exercises |
| GET | `/api/v1/stroke-rehab/fitness` | Get Fitness Program |
| GET | `/api/v1/stroke-rehab/neuroplasticity-tips` | Get Neuroplasticity Tips |
| GET | `/api/v1/stroke-rehab/phases` | Get Rehab Phases |
| POST | `/api/v1/stroke-rehab/plan` | Get Rehab Plan |
| POST | `/api/v1/stroke-rehab/progress` | Assess Progress |

### Substance Use

```bash
curl -X GET http://localhost:8000/api/v1/substance-use/coping/{intensity}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/substance-use/coping/{intensity}` | Get Coping Strategies |
| GET | `/api/v1/substance-use/craving/analytics/{user_id}` | Get Craving Analytics |
| POST | `/api/v1/substance-use/craving/log` | Log Craving |
| POST | `/api/v1/substance-use/journal` | Add Journal |
| POST | `/api/v1/substance-use/mat/log` | Log Mat Dose |
| POST | `/api/v1/substance-use/profile/create` | Create Recovery Profile |
| GET | `/api/v1/substance-use/profile/{user_id}` | Get Recovery Profile |
| GET | `/api/v1/substance-use/sobriety/{user_id}` | Get Sobriety Status |
| POST | `/api/v1/substance-use/support/add` | Add Support Contact |
| GET | `/api/v1/substance-use/support/{user_id}` | Get Support Contacts |

### Symptom Checker

```bash
curl -X POST http://localhost:8000/api/v1/symptoms/check
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/symptoms/check` | Check Symptom |
| GET | `/api/v1/symptoms/history` | Get History |
| GET | `/api/v1/symptoms/symptoms` | List Symptoms |

### Telemedicine

```bash
curl -X POST http://localhost:8000/api/v1/telemedicine/doctors
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/telemedicine/doctors` | Save Doctor |
| DELETE | `/api/v1/telemedicine/doctors/{registration_no}` | Remove Doctor |
| GET | `/api/v1/telemedicine/overview` | Overview |
| POST | `/api/v1/telemedicine/verify` | Verify |

### Training Analytics

```bash
curl -X GET http://localhost:8000/api/v1/training/form
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/training/form` | Fitness Fatigue Form |
| GET | `/api/v1/training/intensity` | Intensity Distribution |
| POST | `/api/v1/training/ride-fueling` | Ride Fueling |

### Travel Health

```bash
curl -X GET http://localhost:8000/api/v1/travel-health/destinations
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/travel-health/destinations` | List Destinations |
| GET | `/api/v1/travel-health/jet-lag/{destination}` | Get Jet Lag Plan |
| POST | `/api/v1/travel-health/plan` | Plan Trip |
| POST | `/api/v1/travel-health/vaccinations/check` | Check Vaccinations |

### Trends, ML & Agent

```bash
curl -X GET http://localhost:8000/api/v1/trends/acwr
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/trends/acwr` | Get Acwr Status |
| GET | `/api/v1/trends/agent-status` | Get Agent Status |
| GET | `/api/v1/trends/agent/insights/{user_id}` | Get Agent Insights |
| GET | `/api/v1/trends/agent/preferences/{user_id}` | Get Agent Preferences |
| GET | `/api/v1/trends/alerts` | Get Anomaly Alerts |
| GET | `/api/v1/trends/correlations/{user_id}` | Get Metric Correlations |
| GET | `/api/v1/trends/fatigue-forecast/{user_id}` | Get Fatigue Forecast |
| GET | `/api/v1/trends/hrv` | Get Hrv Trend |
| GET | `/api/v1/trends/ml-insights` | Get Ml Insights |
| POST | `/api/v1/trends/nlp/feedback` | Analyze Feedback |
| POST | `/api/v1/trends/nlp/parse-goals` | Parse Goals |
| POST | `/api/v1/trends/nlp/sentiment` | Analyze Sentiment |
| GET | `/api/v1/trends/sleep` | Get Sleep Trend |
| GET | `/api/v1/trends/tasks` | Get Background Tasks |
| GET | `/api/v1/trends/volume-capacity/{user_id}` | Get Volume Capacity |

### Users

```bash
curl -X POST http://localhost:8000/api/v1/users
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/users` | Create User |
| GET | `/api/v1/users/{user_id}` | Get User |
| PATCH | `/api/v1/users/{user_id}` | Update User |
| POST | `/api/v1/users/{user_id}/baselines` | Set Baselines |
| GET | `/api/v1/users/{user_id}/baselines` | Get Baselines |
| POST | `/api/v1/users/{user_id}/baselines/recalibrate` | Recalibrate Baselines |

### Vision Health

```bash
curl -X POST http://localhost:8000/api/v1/vision/exam/log
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/vision/exam/log` | Log Eye Exam |
| POST | `/api/v1/vision/exercise/log` | Log Exercise |
| GET | `/api/v1/vision/exercises/all` | Get All Exercises |
| GET | `/api/v1/vision/exercises/{strain_level}` | Get Exercises |
| GET | `/api/v1/vision/health-score/{user_id}` | Get Vision Health Score |
| POST | `/api/v1/vision/prescription/add` | Add Prescription |
| GET | `/api/v1/vision/prescription/alerts/{user_id}` | Get Expiry Alerts |
| POST | `/api/v1/vision/screen-time/log` | Log Screen Time |
| POST | `/api/v1/vision/strain/log` | Log Strain |

### Vital Signs

```bash
curl -X POST http://localhost:8000/api/v1/vitals/check
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/vitals/check` | When To Seek Care |
| POST | `/api/v1/vitals/ecg/analyze` | Analyze Rhythm |
| POST | `/api/v1/vitals/ecg/frame` | Process Ecg Frame |
| GET | `/api/v1/vitals/ecg/history` | Get Ecg History |
| POST | `/api/v1/vitals/ecg/record` | Record Ecg |
| POST | `/api/v1/vitals/ecg/start` | Start Ecg |
| POST | `/api/v1/vitals/pulse` | Record Pulse |
| POST | `/api/v1/vitals/spo2` | Estimate Spo2 |
| GET | `/api/v1/vitals/spo2/history` | Get Spo2 History |
| GET | `/api/v1/vitals/summary` | Get Vitals Summary |
| POST | `/api/v1/vitals/temperature` | Log Temperature |
| GET | `/api/v1/vitals/temperature/history` | Get Temperature History |

### Voice Biomarker

```bash
curl -X POST http://localhost:8000/api/v1/voice-biomarker/analyze
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/voice-biomarker/analyze` | Analyze Voice |
| GET | `/api/v1/voice-biomarker/exercises` | Get Exercises |
| GET | `/api/v1/voice-biomarker/features` | List Features |
| GET | `/api/v1/voice-biomarker/trend/{user_id}/{feature}` | Get Feature Trend |

### Voice Engine

```bash
curl -X POST http://localhost:8000/api/v1/voice-engine/speak
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/voice-engine/speak` | Speak |
| GET | `/api/v1/voice-engine/status` | Status |
| POST | `/api/v1/voice-engine/transcribe` | Transcribe |
| POST | `/api/v1/voice-engine/transcribe-base64` | Transcribe Base64 |
| GET | `/api/v1/voice-engine/voices` | Voices |

### Voice Workout Logging

```bash
curl -X POST http://localhost:8000/api/v1/voice/confirm
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/voice/confirm` | Format Confirmation |
| POST | `/api/v1/voice/incremental` | Parse Incremental |
| POST | `/api/v1/voice/normalize` | Normalize Transcript |
| POST | `/api/v1/voice/parse` | Parse Voice Transcript |
| POST | `/api/v1/voice/prompts` | Get Voice Prompts |
| GET | `/api/v1/voice/status` | Get Voice Status |

### Warmup/Cooldown

```bash
curl -X GET http://localhost:8000/api/v1/routine/cooldown
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/routine/cooldown` | Get Cooldown |
| GET | `/api/v1/routine/full` | Get Full Routine |
| GET | `/api/v1/routine/muscles` | Available Muscles |
| GET | `/api/v1/routine/warmup` | Get Warmup |

### Wearable Import

```bash
curl -X POST http://localhost:8000/api/v1/wearable/garmin/import
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/wearable/garmin/import` | Garmin Import |
| POST | `/api/v1/wearable/gpx/import` | Gpx Import |
| GET | `/api/v1/wearable/status` | Wearable Status |
| POST | `/api/v1/wearable/strava/import` | Strava Import |
| GET | `/api/v1/wearable/sync-log` | Sync Log |

### Wearable Real-Time

```bash
curl -X POST http://localhost:8000/api/v1/wearable-rt/connect
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/wearable-rt/connect` | Connect |
| POST | `/api/v1/wearable-rt/disconnect` | Disconnect |
| POST | `/api/v1/wearable-rt/hr` | Stream Hr |
| GET | `/api/v1/wearable-rt/hr/realtime` | Get Realtime Hr |
| GET | `/api/v1/wearable-rt/hr/zones` | Get Hr Zones |
| POST | `/api/v1/wearable-rt/steps` | Stream Steps |

### Wearable Sync

```bash
curl -X GET http://localhost:8000/api/v1/wearable/devices
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/wearable/devices` | List Devices |
| GET | `/api/v1/wearable/latest` | Latest Data |
| POST | `/api/v1/wearable/sync` | Sync Wearable Data |
| GET | `/api/v1/wearable/sync-history` | Sync History List |

### Workout Engine

```bash
curl -X GET http://localhost:8000/api/v1/workout-engine/exercises
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/workout-engine/exercises` | Get Exercises |
| GET | `/api/v1/workout-engine/exercises/{exercise_id}` | Get Exercise |
| POST | `/api/v1/workout-engine/generate-plan` | Generate Plan |
| GET | `/api/v1/workout-engine/history` | Get History |
| GET | `/api/v1/workout-engine/plans` | Get Plans |
| GET | `/api/v1/workout-engine/prs` | Get Prs |
| POST | `/api/v1/workout-engine/session/complete/{session_id}` | Complete Session |
| POST | `/api/v1/workout-engine/session/log-set` | Log Set |
| POST | `/api/v1/workout-engine/session/start` | Start Session |
| GET | `/api/v1/workout-engine/stats` | Get Stats |

### Workout Music

```bash
curl -X POST http://localhost:8000/api/v1/music/next
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/music/next` | Next Track |
| POST | `/api/v1/music/pause` | Pause Music |
| POST | `/api/v1/music/play` | Play Playlist |
| GET | `/api/v1/music/preset/{preset_id}` | Get Preset |
| GET | `/api/v1/music/presets` | List Presets |
| POST | `/api/v1/music/resume` | Resume Music |
| GET | `/api/v1/music/state` | Get State |
| POST | `/api/v1/music/volume` | Set Volume |

### Workout Stats

```bash
curl -X GET http://localhost:8000/api/v1/workout-stats/{user_id}
```

| Method | Path | Summary |
|---|---|---|
| GET | `/api/v1/workout-stats/{user_id}` | Get Workout Stats |
| GET | `/api/v1/workout-stats/{user_id}/personal-records` | Get Personal Records |

### Workouts

```bash
curl -X POST http://localhost:8000/api/v1/workouts
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/workouts` | Create Workout |
| GET | `/api/v1/workouts` | List Workouts |
| PATCH | `/api/v1/workouts/{workout_id}` | Complete Workout |

### Workplace Ergonomics

```bash
curl -X POST http://localhost:8000/api/v1/ergonomics/assess
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/ergonomics/assess` | Assess Setup |
| GET | `/api/v1/ergonomics/exercises` | Get Exercises |
| GET | `/api/v1/ergonomics/eye-rule` | Get 20 20 20 |
| POST | `/api/v1/ergonomics/log-break` | Log Break |
| POST | `/api/v1/ergonomics/profile` | Create Profile |
| GET | `/api/v1/ergonomics/rsi-prevention` | Get Rsi Prevention |
| POST | `/api/v1/ergonomics/start-sitting` | Start Sitting |
| GET | `/api/v1/ergonomics/wellness/{user_id}` | Get Wellness |

### Wound Care

```bash
curl -X POST http://localhost:8000/api/v1/wound-care/assess
```

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/wound-care/assess` | Assess Wound |
| GET | `/api/v1/wound-care/progress/{wound_id}` | Get Progress |
| GET | `/api/v1/wound-care/protocols/{wound_type}` | Get Protocols |
| POST | `/api/v1/wound-care/register` | Register Wound |
| GET | `/api/v1/wound-care/types` | List Wound Types |
