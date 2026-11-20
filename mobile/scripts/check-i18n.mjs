/**
 * No new hardcoded user-facing string in a screen.
 *
 * Full extraction through `t()` is a later job, so this is a ratchet: the count
 * of literal JSX text nodes may fall but never rise. A screen that adds copy
 * without a translation key fails the check, and the committed baseline is the
 * evidence of how much copy is still English-only.
 *
 * Run: node scripts/check-i18n.mjs            (check)
 *      node scripts/check-i18n.mjs --write    (re-record after extraction)
 */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const BASELINE = path.join(ROOT, 'scripts', 'i18n-baseline.json');
const SCAN = ['app', 'src/components'];

/** JSX text between tags that starts with a letter: the strings a translator needs. */
const JSX_TEXT = />\s*([A-Za-z][^<>{}]{2,})\s*</g;
/** User-visible props with a literal string value. */
const PROPS = /\b(?:placeholder|accessibilityLabel|title|label|subtitle)="([^"]{2,})"/g;

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else if (/\.tsx$/.test(entry.name)) out.push(full);
  }
  return out;
}

const files = SCAN.flatMap((d) => walk(path.join(ROOT, d)));
const perFile = {};
let total = 0;
for (const file of files) {
  const source = fs.readFileSync(file, 'utf8');
  // Comments and testIDs are not copy.
  const lines = source.split('\n').filter((line) => !/^\s*(\/\/|\*|\/\*)/.test(line));
  let count = 0;
  for (const line of lines) {
    for (const pattern of [JSX_TEXT, PROPS]) {
      pattern.lastIndex = 0;
      for (const match of line.matchAll(pattern)) {
        const text = match[1].trim();
        if (text.length < 3) continue;
        if (/^[A-Z0-9._-]+$/.test(text)) continue; // constants, not prose
        count += 1;
      }
    }
  }
  if (count > 0) perFile[path.relative(ROOT, file).replaceAll('\\', '/')] = count;
  total += count;
}

if (process.argv.includes('--write')) {
  fs.writeFileSync(BASELINE, JSON.stringify({ total, perFile }, null, 2) + '\n');
  console.log(`check-i18n: baseline recorded — ${total} literals in ${Object.keys(perFile).length} files`);
  process.exit(0);
}

if (!fs.existsSync(BASELINE)) {
  console.error('check-i18n: no baseline. Run with --write once and commit scripts/i18n-baseline.json.');
  process.exit(1);
}

const baseline = JSON.parse(fs.readFileSync(BASELINE, 'utf8'));
const grown = Object.entries(perFile)
  .map(([file, count]) => ({ file, was: baseline.perFile[file] ?? 0, now: count }))
  .filter((row) => row.now > row.was);

if (total > baseline.total || grown.length > 0) {
  console.error(`check-i18n: hardcoded copy grew from ${baseline.total} to ${total}.`);
  for (const row of grown) console.error(`  ${row.file}: ${row.was} -> ${row.now}`);
  console.error('Extract the new copy through t() and re-run with --write, or keep it out of the screen.');
  process.exit(1);
}

console.log(`check-i18n: ${total} literals, at or below the recorded ${baseline.total}; no screen added copy without a key`);
