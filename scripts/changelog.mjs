// Generates CHANGELOG.md from Conventional Commits since the last tag (plan m6.6).
// Usage: node scripts/changelog.mjs [--write]
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const SECTIONS = {
  feat: 'Added',
  fix: 'Fixed',
  perf: 'Performance',
  refactor: 'Changed',
  docs: 'Docs',
  test: 'Tests',
  build: 'Build',
  ci: 'CI',
  chore: 'Chores',
  revert: 'Reverts',
  milestone: 'Milestones',
};

function git(args) {
  return execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
}

function lastTag() {
  try {
    return git(['describe', '--tags', '--abbrev=0']);
  } catch {
    return '';
  }
}

export function render(commits, range) {
  const buckets = new Map(Object.keys(SECTIONS).map((type) => [type, []]));
  const skipped = [];
  for (const line of commits.split('\n').filter(Boolean)) {
    const [hash, ...rest] = line.split(' ');
    const subject = rest.join(' ');
    const isMilestone = /^m\d+(\.\d+)*: /.test(subject);
    const match = subject.match(/^([a-z]+)(\([^)]+\))?!?: (.+)$/);
    if (isMilestone) buckets.get('milestone').push(`- ${subject} (${hash.slice(0, 7)})`);
    else if (match && buckets.has(match[1])) buckets.get(match[1]).push(`- ${match[3]} (${hash.slice(0, 7)})`);
    else skipped.push(subject);
  }
  const lines = [`## Unreleased (${range})`, ''];
  for (const type of Object.keys(SECTIONS)) {
    const entries = buckets.get(type);
    if (entries.length) lines.push(`### ${SECTIONS[type]}`, '', ...entries, '');
  }
  if (skipped.length) {
    lines.push('### Other', '', ...skipped.map((s) => `- ${s}`), '');
  }
  return lines.join('\n');
}

const range = `${lastTag()}..HEAD`.replace(/^\.\./, '');
const commits = git(['log', '--no-merges', '--pretty=format:%h %s', range]);
const block = render(commits, range || 'all history');


if (process.argv.includes('--write')) {
  const path = `${root}/CHANGELOG.md`;
  const existing = readFileSync(path, 'utf8');
  // Insert above the first release heading, keep every hand-written section, and
  // replace only a previously generated block so running twice is harmless.
  const generated = /^## Unreleased \([^)]*\)\n[\s\S]*?(?=\n## )/m;
  const withoutGenerated = existing.replace(generated, '');
  const at = withoutGenerated.indexOf('\n## ');
  const head = at === -1 ? withoutGenerated : withoutGenerated.slice(0, at + 1);
  const rest = at === -1 ? '' : withoutGenerated.slice(at + 1);
  writeFileSync(path, `${head}${block}\n${rest}`, 'utf8');
  console.log('CHANGELOG.md: Unreleased section regenerated');
} else {
  console.log(block);
}
