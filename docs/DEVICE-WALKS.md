# Device walks: the six checks that need a phone and a person

`docs/FEATURE_STATUS.md` marks these "needs hardware". They stay unchecked until
someone does them; this page is the procedure and the pass mark, so the result is
comparable and can be recorded in the same words twice.

Everything below is done against the **signed release build**, not Expo Go —
debug builds answer differently for Health Connect, permissions and the camera.

```bash
cd mobile
EXPO_PUBLIC_API_URL=https://<api host> npm run release:apk   # arm64
adb install -r android/app/build/outputs/apk/release/app-release.apk
```

Record each result in `docs/FEATURE_STATUS.md` with the three things that make it
evidence: **date**, **build** (`expo.version` + `versionCode` from `app.json`), and
**result**. "Works" alone is not a result; write what you saw.

---

## 1. Camera heart rate (finger on the lens)

1. Open **Body → Camera heart rate**. Cover the rear lens and flash with a
   fingertip, press gently (moving the finger ruins the signal).
2. Read a manual count at the same time: feel your pulse for 30 s and double it.
3. Record the app's reading once it settles, then repeat once.

Pass mark: both readings within **±10 bpm** of the manual count. Also note the
frame-rate drop the screen reports, if it shows one.

Known failure to look for: a reading that appears instantly instead of after a
few seconds of measuring (that is the fallback, not a measurement).

## 2. Form checker

1. Open **Body → Form checker**, allow the camera, film a set of 5 squats.
2. Do one rep deliberately bent forward (a false negative if it passes) and one
   rep with clean form (a false positive if it fails).
3. Note the rep count the screen shows against the count you actually did.

Pass mark: the rep count matches, and the bad rep is flagged. Two out of three is
a defect worth a Maestro step or a backend test in the same PR.

## 3. GPS distance

1. Measure a known 1 km route (a map measurement is enough; record it).
2. Open **Body → Record a route**, start, walk the route, finish.

Pass mark: saved distance within **10%** of the map distance. A route under 50 m
is not saved at all (a deliberate rule, not a bug).

## 4. Voice log

1. Open **Body → Train → voice log** (or the microphone entry on the workout
   screen), allow the microphone.
2. Say a plan twice, e.g. "three sets of eight squats at forty kilos".
3. Compare the parsed sets, reps and weight with what you said, and check the
   saved workout on **Workouts**.

Pass mark: every number you said appears with the same value; nothing invented.

## 5. Health Connect deletion

1. On the phone, add **two** records of one type in Health Connect (steps is
   easiest): 1,000 and 1,100 steps.
2. **Settings → Health Connect** in AdapFit, sync, confirm both arrive (`GET
   /api/v1/health-connect/status` on the server shows the count).
3. Delete **one** of the two records in Health Connect itself, sync again.

Pass mark: exactly one record remains server-side afterwards. If the second
record survives, the deletion path is broken: record the count before and after.

## 6. Family / Community / Forums with a second account

You need two accounts and one phone (or two).

1. Account A invites account B from **Community → Friends**; accept on B.
2. From A, open the friend's sharing settings and grant **one** permission
   (e.g. recovery). Check on B that the others are still denied: B opens A's
   profile and the un-granted panels must say "not shared", not show data.
3. Revoke the granted permission and confirm the panel on B falls back to
   "not shared".
4. Report a post as B, then block A, and confirm neither account can see the
   other's content.

Pass mark: only the granted permission shows data, and revocation takes effect
without a reinstall.

---

## After the walk

For each defect found:

- a Maestro step in `mobile/e2e/` when the defect is a flow (see `e2e/run.sh`),
  or a backend test when it is a computation;
- the `FEATURE_STATUS.md` row updated to link that test, in the same PR as the fix.
