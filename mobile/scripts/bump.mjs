#!/usr/bin/env node
// Bump the release version in one place and start its changelog entry.
//
//   node scripts/bump.mjs patch|minor|major [--message "one line"]
//
// `app.json` is the single source: `expo.version` is the release version and
// `expo.android.versionCode` is the Play upload counter, which must increase by
// exactly one on every release. The script refuses to run on a dirty tree so a
// version bump is always its own commit, never mixed into a feature.
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const mobileRoot = dirname(dirname(fileURLToPath(import.meta.url)));
const repoRoot = dirname(mobileRoot);
const appJsonPath = join(mobileRoot, 'app.json');
const changelogPath = join(repoRoot, 'CHANGELOG.md');

const bump = process.argv[2];
if (!['patch', 'minor', 'major'].includes(bump)) {
  console.error('usage: node scripts/bump.mjs patch|minor|major [--message "..."]');
  process.exit(2);
}

function gitClean() {
  const status = execFileSync('git', ['status', '--porcelain'], { cwd: repoRoot, encoding: 'utf8' });
  return status.trim() === '';
}

if (!gitClean()) {
  console.error('refusing to bump: the working tree has uncommitted changes.');
  console.error('commit or stash them first — a version bump must be its own commit.');
  process.exit(1);
}

const manifest = JSON.parse(readFileSync(appJsonPath, 'utf8'));
const previous = manifest.expo.version;
const [major, minor, patch] = previous.split('.').map(Number);
const next =
  bump === 'major' ? `${major + 1}.0.0`
  : bump === 'minor' ? `${major}.${minor + 1}.0`
  : `${major}.${minor}.${patch + 1}`;

const versionCode = (manifest.expo.android?.versionCode ?? 0) + 1;
manifest.expo.version = next;
manifest.expo.android = { ...(manifest.expo.android ?? {}), versionCode };
writeFileSync(appJsonPath, `${JSON.stringify(manifest, null, 2)}\n`);

const messageIndex = process.argv.indexOf('--message');
const message = messageIndex === -1 ? 'TODO: describe this release' : process.argv[messageIndex + 1];
const today = new Date().toISOString().slice(0, 10);
const entry = `## ${next} — ${today}\n\n- ${message}\n- Android versionCode: ${versionCode}\n\n`;

const existing = existsSync(changelogPath) ? readFileSync(changelogPath, 'utf8') : '# Changelog\n\n';
// Windows checkouts carry CRLF; an LF-only match would stack a second heading.
const body = existing.replace(/^\uFEFF?# Changelog\r?\n(\r?\n)?/, '');
writeFileSync(changelogPath, `# Changelog\n\n${entry}${body}`);

console.log(`version ${previous} -> ${next}, versionCode ${versionCode}`);
console.log('updated: mobile/app.json, CHANGELOG.md');
console.log('next: commit, then tag v' + next + ' (the release workflow refuses a tag that disagrees).');
