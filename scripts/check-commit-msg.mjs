// Conventional Commits, checked locally and in CI (plan m6.6).
// Usage: node scripts/check-commit-msg.mjs <file>   |   --self-test
import { readFileSync } from 'node:fs';

// `m2.3.1:` is this repo's milestone form; both are accepted so the gate can be
// switched on without rewriting history.
const TYPES = ['feat', 'fix', 'docs', 'chore', 'refactor', 'perf', 'test', 'build', 'ci', 'revert', 'milestone'];
const SCOPE = String.raw`(\([a-z0-9_./-]+\))?`;
const TYPE = `(${TYPES.filter((t) => t !== 'milestone').join('|')})`;
const PATTERN = new RegExp(String.raw`^(${TYPE}${SCOPE}!?|m\d+(\.\d+)*): .+$`);

export function check(subject) {
  const errors = [];
  const line = subject.trim();
  if (!PATTERN.test(line)) errors.push(`not a conventional commit: ${JSON.stringify(line)}`);
  if (line.length > 72) errors.push(`subject is ${line.length} chars, limit 72`);
  if (line.endsWith('.')) errors.push('subject ends with a full stop');
  if (line !== line.trimStart()) errors.push('subject starts with whitespace');
  return errors;
}

if (process.argv[2] === '--self-test') {
  const good = [
    'feat(mobile): add peer support screen',
    'fix: stop the decision cache returning another user result',
    'docs(adr): record the key-ring decision',
    'revert: "feat: paywall"',
    'm2.3.1: tighten the reply guard',
  ];
  const bad = [
    'updated stuff',
    'Feat: capitalised type',
    'fix: ends with a full stop.',
    'fix: ' + 'x'.repeat(80),
    'fix(scope with space): bad scope',
  ];
  for (const line of good) if (check(line).length) throw new Error(`should pass: ${line}`);
  for (const line of bad) if (!check(line).length) throw new Error(`should fail: ${line}`);
  console.log(`check-commit-msg: ${good.length} valid, ${bad.length} rejected`);
  process.exit(0);
}

const file = process.argv[2];
if (!file) {
  console.error('usage: check-commit-msg.mjs <commit-msg-file> | --self-test');
  process.exit(2);
}
const subject = readFileSync(file, 'utf8').split('\n')[0];
const errors = check(subject);
if (errors.length) {
  console.error(errors.join('\n'));
  process.exit(1);
}
