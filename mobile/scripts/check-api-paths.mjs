#!/usr/bin/env node
/**
 * Fail when the app calls an API path the backend does not serve (plan m2.2.3).
 *
 * The typed client (src/api/types.gen.ts) proves the *shape* of a response; this
 * proves the *address* exists. Both are needed because a renamed route type-checks
 * perfectly and 404s on a phone.
 *
 * Source of truth: backend/tests/snapshots/openapi_contract.json, which the backend
 * test suite already keeps in sync with app.openapi().
 */
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, '..', '..');
const snapshotPath = join(repo, 'backend', 'tests', 'snapshots', 'openapi_contract.json');
const mobileSrc = join(repo, 'mobile', 'src');
const allowlistPath = join(here, 'api-paths.allowlist.json');

const snapshot = JSON.parse(readFileSync(snapshotPath, 'utf8'));
const allowlist = (() => {
  try {
    return new Set(JSON.parse(readFileSync(allowlistPath, 'utf8')));
  } catch {
    return new Set();
  }
})();

/** Turn `/a/{x}` into a regex that matches the client's interpolated form. */
const routeRegexes = Object.keys(snapshot.routes).map((key) => {
  const [, path] = key.split(' ');
  const pattern = path
    .replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    .replace(/\\\{[^}]+\\\}/g, '[^/]+');
  return new RegExp(`^${pattern}$`);
});

const files = [];
const walk = (dir) => {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) walk(full);
    else if (/\.(ts|tsx)$/.test(entry) && !entry.endsWith('.gen.ts')) files.push(full);
  }
};
walk(mobileSrc);
walk(join(repo, 'mobile', 'app'));

/** Extract `/api/v1/...` string literals from source, with template holes removed. */
const API_LITERAL = /['"`](\/api\/v1\/[^'"`\n]*)['"`]/g;
const calls = [];
for (const file of files) {
  const text = readFileSync(file, 'utf8');
  for (const match of text.matchAll(API_LITERAL)) {
    let raw = match[1];
    raw = raw.split('?')[0]; // query strings are not part of the route
    raw = raw.replace(/\$\{[^}]*\}/g, 'X'); // one interpolated segment
    raw = raw.replace(/\/X(?=\/|$)/g, '/X');
    if (!raw.startsWith('/api/v1/')) continue;
    calls.push({ path: raw, file: relative(repo, file) });
  }
}

const unknown = calls.filter(({ path }) => !routeRegexes.some((re) => re.test(path)));
const accepted = unknown.filter(({ path }) => allowlist.has(path));
const failures = unknown.filter(({ path }) => !allowlist.has(path));

const unique = new Map();
for (const call of calls) unique.set(call.path, call);

console.log(
  `check-api-paths: ${unique.size} distinct paths in ${files.length} source files, ` +
    `${snapshot.routes ? Object.keys(snapshot.routes).length : 0} routes in the contract`,
);

if (accepted.length) {
  console.log(`  allowlisted: ${accepted.length} (see mobile/scripts/api-paths.allowlist.json)`);
}

if (failures.length) {
  console.error('check-api-paths: the app calls paths the backend does not serve:');
  for (const { path, file } of failures) console.error(`  ${path}  (${file})`);
  process.exit(1);
}

const stale = [...allowlist].filter((path) => !unknown.some((call) => call.path === path));
if (stale.length) {
  console.error('check-api-paths: allowlist entries that no longer match any call:');
  for (const path of stale) console.error(`  ${path}`);
  process.exit(1);
}

console.log('check-api-paths: every called path exists in the contract');
