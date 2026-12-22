# Checks: what runs, where and when

| Command | What it runs |
|---|---|
| `npm run check` | Everything CI runs: format, lint, types or build, secrets, feature records, all tests |
| `npm run check:quick` | The same checks with the fast tests only |
| `npm run test` / `npm run test:quick` | All tests / the fast ones |
| `npm run check:backend` / `check:frontend` | One side only |
| `npm run format` | Fix formatting |
| `npm run harness:plan` | A dry run: which steps would run or be skipped, and why |

If `package.json` already had a script by one of these names, yours was kept and this one is `harness:<name>`.

**To change a command, edit `.ai-sdlc/harness.json`.** Each step has a name, a group (`format`, `lint`, `types`, `secrets`, `docs`, `test`), a command and an optional `quickCmd`. `scripts/harness.mjs` only runs them, so any language works.

- **Fast tests** leave out what is marked `slow` or `e2e` (pytest markers), or whatever a `test:quick` script or `quickCmd` leaves out.
- **A step that ran no tests says NOTESTS**, never passed. Once the first tests exist, set `"requireTests": true` in `.ai-sdlc/harness.json` so that fails.
- **The secrets check needs [gitleaks](https://github.com/gitleaks/gitleaks#installing).** Without it `check` fails and says so.

| When | What runs |
|---|---|
| The agent wants to finish after changing code | `testCommand` in `.claude/workflow.json` |
| Each commit (`lefthook.yml`) | format, lint and types on staged files, feature records, staged secrets |
| Each push (`lefthook.yml`) | the fast tests |
| Each push and pull request (`.github/workflows/ci.yml`) | secrets over the whole history, then everything |

Make the CI jobs required status checks in the repository settings; until you do, a red run does not block a merge. Install the git hooks once per clone: `npm install && npx lefthook install`.

`/test-scope` decides which of these proves which claim.
