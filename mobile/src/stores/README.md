# Stores

Five Zustand stores, one per owner. The rule: a piece of state lives in exactly
one store, and a store is only created when more than one screen reads it
(plan m3.2.4).

| Store | Owns | Written by | Read by |
|---|---|---|---|
| `userStore` | account id, token, onboarding flags, profile basics | sign-in, register, onboarding, privacy sign-out | the API layer (`userId` for requests), Today, More |
| `recoveryStore` | today's decision, latest check-in, recovery trend cache | check-in submit, Today refresh | Today, Train, Trends |
| `workoutStore` | active workout, current exercise/set, rest timer, completed sets | workout generation, workout-active, finish | workout-active, workout-complete, Today |
| `bookmarkStore` | bookmarked exercises (id set, persisted through `storage.ts`) | the exercise library's bookmark button | the exercise library |
| `index.ts` | re-exports | — | every importer |

Before adding a store, check that the data is not derivable from one of these or
from the query cache.

## What does not belong here

- Server data with a per-screen lifetime (lists, trends) — fetch it in the screen
  and let the existing cache/`useFocusEffect` refresh handle staleness.
- UI-only flags (modals, selected tab) — `useState` in the component.
- Anything persisted: persistence lives in `src/services/storage.ts` so a schema
  change is reviewed once, not in every store.
