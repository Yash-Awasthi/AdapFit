/**
 * Search over a section's programs, tolerant of the typos people actually make.
 *
 * A plain `includes` misses "diabtes" and "fertlity", which is the whole reason
 * someone types into a search box on a phone. The ranking is deliberately simple
 * and explainable: exact > prefix > one edit away > subsequence.
 *
 * Node strips the types when scripts/check-search.mjs imports this file, so the
 * fixtures exercise this source rather than a copy.
 */
import type { SectionItem } from './sections';

/** Levenshtein distance, capped: a caller only cares whether it is ≤ 1 or 2. */
export function editDistance(a: string, b: string, cap = 2): number {
  if (a === b) return 0;
  if (Math.abs(a.length - b.length) > cap) return cap + 1;
  let previous = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i += 1) {
    const current = [i];
    let rowMin = i;
    for (let j = 1; j <= b.length; j += 1) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      const value = Math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost);
      current.push(value);
      rowMin = Math.min(rowMin, value);
    }
    if (rowMin > cap) return cap + 1;
    previous = current;
  }
  return previous[b.length];
}

type Searchable = Pick<SectionItem, 'label' | 'sub'>;

export function score(item: Searchable, query: string): number {
  const q = query.trim().toLowerCase();
  if (!q) return 0;
  const label = item.label.toLowerCase();
  const sub = item.sub.toLowerCase();
  const haystack = `${label} ${sub}`;
  if (label === q) return 100;
  if (label.startsWith(q)) return 90;
  if (haystack.includes(q)) return 70;
  for (const word of haystack.split(/[^a-z0-9]+/)) {
    if (word.length >= 3 && word.startsWith(q)) return 60;
  }
  if (q.length >= 4) {
    for (const word of haystack.split(/[^a-z0-9]+/)) {
      if (word.length >= 4 && editDistance(q, word, 1) <= 1) return 50;
    }
  }
  // Subsequence: "frtl" finds "Fertility".
  let at = 0;
  for (const char of haystack) {
    if (char === q[at]) at += 1;
    if (at === q.length) return 30;
  }
  return 0;
}

export function searchItems<T extends Searchable>(items: T[], query: string): T[] {
  if (!query.trim()) return items;
  return items
    .map((item) => ({ item, rank: score(item, query) }))
    .filter((row) => row.rank > 0)
    .sort((a, b) => b.rank - a.rank)
    .map((row) => row.item);
}
