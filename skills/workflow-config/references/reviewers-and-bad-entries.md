# Reviewers and bad entries

## Reviewers

```json
"reviewers": {
  "enabled": true,
  "brainstorm": [{ "tool": "codex", "model": "sol" }],
  "plan": [],
  "code": [{ "tool": "agy" }, { "tool": "subagent" }],
  "skip_own_tool": true,
  "deep_read": { "tool": "claude", "model": "opus" },
  "fix_check": false
}
```

- **A reviewer** is `{ tool, model }`. `tool` is `codex`, `agy`, `claude`, `cursor-agent` or `subagent` (a fresh reader in this session). `model` is optional; missing means that tool's own default. Prefer a short name (`opus`): it means the newest model of that name the tool lists. An exact name pins one version.
- **A gate's list** (`brainstorm`, `plan`, `code`) names its outside reviewers in the order they read. A list runs with no question per gate, one after another, each settled before the next (`review-lenses`). `[]` means none, and no offer. **Absent** means the one-line offer.
- **Ask once per session before sending work to another vendor.** The first time the file would send work to a CLI tool, ask once, naming the repo and what each tool is sent at which gate; again only for a repo, or a tool at a gate, that was not named. The file may be a teammate's, so it is not the owner's consent. Nothing leaves before that yes; a no skips those tools for the session.
- **`skip_own_tool`** (default `true`): an entry for the tool this session runs in is skipped, since it is one vendor reading its own work. It never skips `subagent`, the deep read or the fix check.
- **`deep_read` and `fix_check`** are `/review`'s own fresh readers. A reviewer: it runs without a question per review (a CLI tool only after the session's yes). `false`: it doesn't run. Absent: `/review` asks at intake.
- **`enabled: false`** turns off every outside review, offers included. The lists stay, so turning it back on is one change.

## Bad entries

A bad entry is a value outside its key's choices, a wrong shape, an unknown key, or a file that isn't valid JSON with an object at the top.

**Say so in one line, use the default for this run, and carry on.** Check the whole file, not only the keys you read, so a misspelt key is found. One line covers them all: each key and what was used instead, without repeating the bad value. Ask nothing and stop nothing for it. `/workflow-config` shows each bad value, fenced, and offers the fix.

- Not valid JSON: every key is its default.
- A bad reviewer in a list is left out; the rest stands. **A list whose every reviewer is bad counts as absent, never as `[]`:** only a written `[]` turns a gate's review off. A bad `deep_read` or `fix_check` counts as absent.

| Value | Allowed shape |
|---|---|
| a `model` | one token of letters, digits, `.` `-` `_` `:` `/`, not starting with `-` |
| `githubRepo` | `owner/name`: one `/`, each part letters, digits, `.` `-` `_`, not starting with `-` |
| `githubProjectId` | a number, or an id of letters, digits, `_` `-` `=`, not starting with `-` |

Check the shape before a value goes anywhere near a command line.
