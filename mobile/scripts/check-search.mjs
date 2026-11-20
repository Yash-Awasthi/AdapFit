/**
 * Ten query fixtures for the section search. Every one is a query a person could
 * type on a phone — including the typos — and the expected first result.
 */
import assert from 'node:assert/strict';
import { editDistance, searchItems } from '../src/navigation/search.ts';

const ITEMS = [
  { label: 'Diabetes', sub: 'Glucose, meals and insulin log' },
  { label: 'Fertility', sub: 'Tracking toward conception' },
  { label: 'Cardiac rehab', sub: 'Guided return to exercise' },
  { label: 'Medication', sub: 'Doses & reminders' },
  { label: 'Sleep', sub: 'Stages & consistency' },
  { label: 'Family', sub: 'Private sharing with people you trust' },
];

const FIXTURES = [
  { query: 'diabetes', first: 'Diabetes', why: 'exact label' },
  { query: 'diabtes', first: 'Diabetes', why: 'one missing letter' },
  { query: 'fertlity', first: 'Fertility', why: 'missing i' },
  { query: 'cardiac', first: 'Cardiac rehab', why: 'prefix' },
  { query: 'insulin', first: 'Diabetes', why: 'subtitle word' },
  { query: 'medi', first: 'Medication', why: 'prefix of a label word' },
  { query: 'slepp', first: 'Sleep', why: 'transposed letters' },
  { query: 'sharing', first: 'Family', why: 'subtitle word' },
  { query: 'zzz', first: null, why: 'no result is a result' },
  { query: 'rehab', first: 'Cardiac rehab', why: 'second word' },
];

let failures = 0;
for (const fixture of FIXTURES) {
  const hits = searchItems(ITEMS, fixture.query);
  const got = hits.length ? hits[0].label : null;
  if (got !== fixture.first) {
    failures += 1;
    console.error(`FAIL "${fixture.query}" (${fixture.why}): expected ${fixture.first}, got ${got}`);
  }
}

// Distance is the mechanism behind the typo cases; pin it directly too.
assert.equal(editDistance('diabtes', 'diabetes'), 1);
assert.equal(editDistance('sleep', 'sleep'), 0);
assert.equal(editDistance('abc', 'xyz'), 3);

if (failures) {
  console.error(`check-search: ${failures} fixture(s) failed`);
  process.exit(1);
}
console.log(`check-search: ${FIXTURES.length}/${FIXTURES.length} query fixtures match`);
