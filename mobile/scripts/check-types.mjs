/**
 * Ratchet on `noExplicitAny` and `noNonNullAssertion`: both are biome warnings,
 * so `npm run lint` stays green while the count grows. May fall, never rise.
 *
 * Run: node scripts/check-types.mjs            (check)
 *      node scripts/check-types.mjs --write    (re-record after a removal)
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const BASELINE = path.join(ROOT, 'scripts', 'types-baseline.json');
const RULES = ['noExplicitAny', 'noNonNullAssertion'];
const BIOME = path.join(ROOT, 'node_modules', '@biomejs', 'biome', 'bin', 'biome');

if (!fs.existsSync(BIOME)) {
  console.error('check-types: @biomejs/biome is not installed. Run npm ci.');
  process.exit(1);
}

const args = [
  'lint',
  ...RULES.map((rule) => `--only=${rule}`),
  '--reporter=json',
  '--max-diagnostics=10000',
  '.',
];

let raw = '';
try {
  raw = execFileSync(process.execPath, [BIOME, ...args], {
    cwd: ROOT,
    encoding: 'utf8',
    maxBuffer: 64 * 1024 * 1024,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
} catch (error) {
  // A non-zero exit still prints the report on stdout; only a missing report is fatal.
  raw = error.stdout ?? '';
  if (!raw.trim()) {
    console.error(`check-types: biome failed — ${error.stderr ?? error.message}`);
    process.exit(1);
  }
}

const report = JSON.parse(raw);
if (report.summary.diagnosticsNotPrinted > 0) {
  console.error(`check-types: ${report.summary.diagnosticsNotPrinted} diagnostics truncated; raise --max-diagnostics.`);
  process.exit(1);
}

const counts = Object.fromEntries(RULES.map((rule) => [rule, { total: 0, perFile: {} }]));
for (const diagnostic of report.diagnostics) {
  const rule = RULES.find((name) => diagnostic.category.endsWith(`/${name}`));
  if (!rule) continue;
  const file = diagnostic.location.path.replaceAll('\\', '/');
  counts[rule].total += 1;
  counts[rule].perFile[file] = (counts[rule].perFile[file] ?? 0) + 1;
}
for (const bucket of Object.values(counts)) {
  bucket.perFile = Object.fromEntries(Object.entries(bucket.perFile).sort(([a], [b]) => a.localeCompare(b)));
}

if (process.argv.includes('--write')) {
  fs.writeFileSync(BASELINE, `${JSON.stringify(counts, null, 2)}\n`);
  console.log(
    `check-types: baseline recorded — ${counts.noExplicitAny.total} any, ${counts.noNonNullAssertion.total} non-null assertions`,
  );
  process.exit(0);
}

if (!fs.existsSync(BASELINE)) {
  console.error('check-types: no baseline. Run with --write once and commit scripts/types-baseline.json.');
  process.exit(1);
}

const baseline = JSON.parse(fs.readFileSync(BASELINE, 'utf8'));
let grew = false;
for (const rule of RULES) {
  const was = baseline[rule] ?? { total: 0, perFile: {} };
  const now = counts[rule];
  const grown = Object.entries(now.perFile).filter(([file, count]) => count > (was.perFile[file] ?? 0));
  if (now.total > was.total || grown.length > 0) {
    grew = true;
    console.error(`check-types: ${rule} grew from ${was.total} to ${now.total}.`);
    for (const [file, count] of grown) console.error(`  ${file}: ${was.perFile[file] ?? 0} -> ${count}`);
  }
}
if (grew) {
  console.error('Give the value a type or remove the assertion; re-run with --write only for an intended change.');
  process.exit(1);
}

console.log(
  `check-types: ${counts.noExplicitAny.total} any, ${counts.noNonNullAssertion.total} non-null assertions, at or below the recorded baseline`,
);
