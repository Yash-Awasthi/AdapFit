# Release

One page: how a build is made, what signs it, and what to do when the key is lost.
Every command here was read from the tree (`mobile/package.json`,
`mobile/plugins/with-android-release.js`, `.github/workflows/release.yml`) — not
remembered.

## What a release consists of

| Thing | Where it comes from | Checked by |
|---|---|---|
| Version | `expo.version` in `mobile/app.json` | `uv run python -m scripts.render_docs --expect-version <tag>` (release workflow) |
| Android `versionCode` | `expo.android.versionCode` in `mobile/app.json` | must increase by one per upload; `mobile/scripts/bump.mjs` does it |
| Changelog entry | `CHANGELOG.md`, heading `## <version>` | quoted into the release notes by `render_docs.py --release-notes` |
| APK / AAB | `npm run release:apk` / `npm run release:aab` (`expo prebuild` + Gradle) | signed, see below |
| API schema | `uv run python -m scripts.render_docs --openapi openapi.json` | attached to the GitHub release for a `v*` tag |

`git tag` **must** be `v<expo.version>`, e.g. version `2.2.0` → tag `v2.2.0`. The
release workflow refuses anything else, so a tag can never disagree with what was
built.

## Build it

```bash
# 1. Start the version, changelog and versionCode together. Refuses on a dirty tree.
node mobile/scripts/bump.mjs patch|minor|major --message "what changed"
git commit -am "release: <version>"
git tag "v<version>"

# 2. Build the signed artifacts (mobile/ must hold the keystore and its properties, below).
cd mobile
EXPO_PUBLIC_API_URL=https://<api host> npm run release:apk   # arm64 APK for a phone
EXPO_PUBLIC_API_URL=https://<api host> npm run release:aab   # bundle for Play

# 3. Publish; the workflow writes the notes from CHANGELOG.md and attaches openapi.json.
git push origin master --follow-tags
```

`release:apk` builds `arm64-v8a` only. A build for other ABIs, or a build with no
`keystore.properties`, is **unsigned** — `with-android-release.js` writes `release { … }`
only when the properties file exists, and never falls back to the debug key.

On Windows the native build needs `LongPathsEnabled=1`, CMake 4.1+ (its ninja
handles long paths; set `cmake.dir` in `android/local.properties` after prebuild)
and a short checkout path such as `C:\b\m` — a copy, not a `subst` drive. Build
output runs to several GB under `mobile/node_modules/*/android/build`; delete
those folders afterwards.

## Signing inputs

| File | Purpose | In git? |
|---|---|---|
| `mobile/adapfit-release.keystore` | the release key | no (`*.keystore` is ignored, `debug.keystore` excepted) |
| `mobile/keystore.properties` | `storeFile=adapfit-release.keystore`, `keyAlias`, `storePassword`, `keyPassword` | no |

Both live outside the generated `android/` folder, so `expo prebuild` cannot
delete them. Their passwords belong in the company password manager, never in the
repository, a PR or a chat message.

Record here, once, without any password:

- Key alias: `needs-verify:` (the keystore is not on the development machine this
  was written on; `mobile/adapfit-release.keystore` is absent, so no alias or
  fingerprint could be measured)
- SHA-256 fingerprint: `needs-verify:` (same reason)

Measure them with the keystore in hand:

```bash
keytool -list -v -keystore mobile/adapfit-release.keystore -alias <alias>
```

## Push credentials

| File | Purpose | In git? |
|---|---|---|
| `google-services.json` | Expo/FCM app config for project `adapfit-push`, package `com.yash.adapfit` | no (`google-services.json` is ignored) |
| `adapfit-push-firebase-adminsdk-*.json` | service account the server sends FCM v1 with | no (`*-firebase-adminsdk-*.json` is ignored) |

The app file reaches a build as an EAS file secret, never as a commit:

```bash
eas env:create --name GOOGLE_SERVICES_JSON --type file --value ./google-services.json --environment production
```

The server key stays on the host that runs the API. Its path goes in
`FIREBASE_SERVICE_ACCOUNT_JSON` (see `.env.example`); on Render that variable
holds the path of the file mounted from a secret, and the JSON itself is never
pasted into a variable that would be echoed by a dashboard. Both files are
ignored by `.gitignore`; `git status --porcelain --ignored` lists them as `!!`
and `git ls-files` returns neither. The repository has no `.easignore`, so EAS
applies `.gitignore` and uploads neither file.

## If the key is lost

Google Play ties an app to its signing key. Lose it before the first upload and
nothing breaks: generate a new key and upload. Lose it **after** a release on Play
and you cannot ship an update to the existing listing under that key — Play only
lets you request a key reset (App integrity → app signing → request an upload key
reset), and a reset lost key means a new listing, a new package name, and every
existing install cannot update.

Re-issue steps, in order:

1. Confirm the loss: `ls mobile/adapfit-release.keystore mobile/keystore.properties`.
2. Check the password manager's attachment store and the release archive for a copy
   **before** generating anything — a working old key is always better than a new one.
3. If publishing has not happened yet: generate a new key, write
   `mobile/keystore.properties`, build, and record the alias and fingerprint above.
4. If publishing has happened: use Play Console's upload-key reset with the new key;
   the app-signing key Google holds keeps existing installs updating.
5. Only if Play cannot reset: new package name, new listing, and a migration
   notice for existing users. Record the date and reason in this file.

## After the release

- Confirm the GitHub release carries `openapi.json` for the tag.
- `curl https://<api host>/health` returns `{"status": "ok"}`.
- The first launch after a free Render instance has slept is slow (15 idle minutes);
  that is the plan, not an outage.
