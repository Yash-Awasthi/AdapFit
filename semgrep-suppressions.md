# Semgrep suppressions

Every suppression names the rule, the file, why the hit is not reachable, and who
accepted it. A rule is never disabled for a whole directory.

| Rule | File | Why it is safe | Accepted by | Date |
|---|---|---|---|---|
| _(none yet)_ | — | — | — | — |

The rules run in CI with `semgrep --config semgrep.yml backend/app`. A new hit
fails the build until it is fixed or added to this table.
