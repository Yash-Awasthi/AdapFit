#!/usr/bin/env node
/**
 * Fails when the Android JS bundle grows past its budget (plan m2.3.3).
 *
 * The number is deliberately generous: the point is to catch a 3 MB library
 * arriving unnoticed, not to police kilobytes. Raising it is a decision that
 * belongs in the PR description, with the startup cost measured on a phone.
 *
 * usage: npx expo export --platform android --output-dir /tmp/bundle
 *        node scripts/bundle-budget.mjs /tmp/bundle
 */
import { readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

// Measured 6.71 MB on 2026-11-24 after the Expo 58.0.26 / RN 0.88.1 hop;
// 7 MB leaves ~4% headroom, enough for one small library and not two.
const BUDGET_BYTES = Number(process.env.BUNDLE_BUDGET_BYTES ?? 7 * 1024 * 1024);
const dir = process.argv[2] ?? 'dist';

function jsFiles(root) {
  const out = [];
  for (const entry of readdirSync(root, { withFileTypes: true })) {
    const full = join(root, entry.name);
    if (entry.isDirectory()) out.push(...jsFiles(full));
    else if (entry.name.endsWith('.js') || entry.name.endsWith('.hbc')) out.push(full);
  }
  return out;
}

let files;
try {
  files = jsFiles(dir);
} catch {
  console.error(`bundle-budget: ${dir} not found — run expo export first`);
  process.exit(2);
}
if (files.length === 0) {
  console.error(`bundle-budget: no bundle under ${dir}`);
  process.exit(2);
}

const total = files.reduce((sum, f) => sum + statSync(f).size, 0);
const mb = (total / 1024 / 1024).toFixed(2);
const budget = (BUDGET_BYTES / 1024 / 1024).toFixed(2);
console.log(`bundle-budget: ${mb} MB (budget ${budget} MB) across ${files.length} files`);
if (total > BUDGET_BYTES) {
  console.error('bundle-budget: over budget — drop a dependency, split a screen, or justify the rise');
  process.exit(1);
}
