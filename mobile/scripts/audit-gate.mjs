// Fails on any high or critical advisory in dependencies that ship in the APK.
//
// Two exemptions, both narrow and justified:
//  * BUILD_ONLY packages are used by the Expo CLI (code signing, bundling) on the
//    build machine and are never bundled into the app.
//  * ACCEPTED ids have no patched release and docs/SECURITY.md records why.
import { execSync } from 'node:child_process';

// Build-time only: present in node_modules because `expo` depends on its CLI.
// Justification per package lives in docs/SECURITY.md.
const BUILD_ONLY = new Set([
  'node-forge', // Expo CLI code signing
]);

const ACCEPTED = new Set([
  'GHSA-vfj7-8cjw-p6xm', // braces <=3.0.3, Metro's file watcher at build time
]);

let raw;
try {
  raw = execSync('npm audit --omit=dev --json', { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
} catch (err) {
  raw = err.stdout; // npm audit exits non-zero whenever it finds anything
}
const vulns = JSON.parse(raw).vulnerabilities ?? {};
const blocking = [];
for (const [name, v] of Object.entries(vulns)) {
  if (BUILD_ONLY.has(name)) continue;
  // Anything nested under the Expo CLI is build tooling too.
  if ((v.nodes ?? []).every((n) => n.includes('@expo/cli'))) continue;
  for (const via of v.via) {
    if (typeof via !== 'object' || !['high', 'critical'].includes(via.severity)) continue;
    const id = via.url.split('/').pop();
    if (!ACCEPTED.has(id)) blocking.push(`${name} ${via.severity} ${id} ${via.title}`);
  }
}
if (blocking.length) {
  console.error(blocking.join('\n'));
  process.exit(1);
}
console.log('npm audit: no unaccepted high or critical advisories in shipped dependencies');
