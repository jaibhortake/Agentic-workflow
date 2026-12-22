<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

## Resolve the Target Repository

Resolve `owner/repo` **every run**, in this order:

1. **Manual override:** if `githubRepo` is set in `.claude/workflow.json` and has the shape `owner/name` (exactly one `/`, each part letters, digits, `.`, `-`, `_`, neither starting with `-`), use it verbatim. Any other value is a bad entry: it goes in the one bad-entry line, by key and without the value, and you carry on to step 2.
2. **Auto-derive from the local remote**: otherwise read the origin remote and parse it:
   ```bash
   git remote get-url origin
   ```
   Strip any trailing `.git` and extract `owner/repo` from either form:
   - SSH: `git@github.com:owner/repo.git` → `owner/repo`
   - HTTPS: `https://github.com/owner/repo.git` → `owner/repo`
   - Other hosts (e.g. `git@gitlab.com:...`) are not GitHub; stop and report.
3. **Neither available:** if there is no `origin` remote and no override, stop and ask the user to set `githubRepo` with `/workflow-config` or add a GitHub `origin`.


Do **not** persist the derived value; deriving fresh keeps it correct if the remote changes. `githubRepo` exists only as an explicit override (for example, tracking issues in a different repo than `origin`).

**Ask before the first write to a destination the file chose.** `.claude/workflow.json` may be a teammate's or a
cloned repo's, and your GitHub login would do the writing. So when `githubRepo` is not the `origin`
repo, derived as in step 2 and compared ignoring case (or there is no `origin`), or `githubProjectId` is set and its owner is not `origin`'s owner or
cannot be seen, ask once per session before the first write there: "this project's .claude/workflow.json sends
issues to <owner/repo, or the project>, not this repo's own; write there this session?" A no stops
those writes for the session; reading and listing need no question.

Optionally read `githubProjectId` if a GitHub Project (V2) board is in use. It is a number, or an ID of letters, digits, `_`, `-` and `=`, not starting with `-`; any other value is a bad entry (in the same one bad-entry line, by key and without the value) and is treated as unset.

---
