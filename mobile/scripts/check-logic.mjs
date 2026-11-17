#!/usr/bin/env node
/**
 * Runs every src/**.check.ts logic check.
 *
 * The checks are plain node scripts that print failures and exit non-zero; they
 * are not part of the app bundle. Driving them from a shell glob in CI means a
 * rename that empties the glob passes silently, so the list is discovered here
 * and an empty list is a build failure.
 */
import { execFileSync } from 'node:child_process'
import { readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const found = []

function walk(dir) {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry)
    if (statSync(full).isDirectory()) walk(full)
    else if (entry.endsWith('.check.ts')) found.push(full)
  }
}

walk('src')

if (found.length === 0) {
  console.error('check-logic: no *.check.ts files found — did they move?')
  process.exit(1)
}

let failed = 0
for (const file of found.sort()) {
  try {
    execFileSync(process.execPath, ['--no-warnings', file], { stdio: 'pipe' })
    console.log(`ok   ${file}`)
  } catch (error) {
    failed += 1
    console.error(`FAIL ${file}`)
    console.error(String(error.stdout || '') + String(error.stderr || ''))
  }
}

console.log(`${found.length - failed}/${found.length} logic checks passed`)
process.exit(failed === 0 ? 0 : 1)
