# 0004 — Five-section information architecture

## Context

The app had 82 screens behind a flat list of 60 cards. Users asked "where do I
start", and the answer depended on which screen they had landed on. The
navigation also drifted from the data model: a screen could be reachable twice.

## Decision

Five sections — Today, Body, Mind, Care, Community — each with a landing screen
and a fixed item list in `mobile/src/navigation/sections.ts`. The list is data
only, so `scripts/check-sections.mjs` can prove every screen is reachable exactly
once and no link is dead.

## Consequences

- Adding a screen means adding one entry; the check fails if you forget.
- A screen in two sections is a failure, so the choice has to be made once.
- The search field (`searchable` sections) is the escape hatch for long sections.

## Revisit if

- The number of sections grows past five in user testing (more than five items
  in a bottom bar is the ceiling).
