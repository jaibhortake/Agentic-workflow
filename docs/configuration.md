# Configuration

Preferences live in `.claude/workflow.json` in your project, committed so teammates share them. Set them with `/workflow-config` (or edit the file). Personal-only choices go in `CLAUDE.local.md`, which the installer gitignores. Nothing is stored in agent memory, so every tool and teammate reads the same values.

```
/workflow-config rigor=strict
/workflow-config testing=bdd
/workflow-config terse=lite
/workflow-config useGithubIssues=true
/workflow-config            # show current values
```

## Keys

| Key | Values | Default | Effect |
|---|---|---|---|
| `advance` | `auto`, `manual` | `auto` | `auto` runs each next step and stops only for your answers, plan approval, a build halt, unapproved drift and the final report. `manual` names the next step and waits |
| `questionStyle` | `rounds`, `single` | `rounds` | Related questions together, or one at a time |
| `reviewers` | object | `{"enabled": true}` | Outside reviewers per gate; every field is in [reviewers and bad entries](../skills/workflow-config/references/reviewers-and-bad-entries.md) |
| `aiApproach`, `llmGateway` | `chain`/`agentic`/`hybrid`, `litellm`/`direct` | unset | AI applications only |
| `rigor` | `standard`, `strict` | `standard` (L runs strict regardless) | strict adds the review ledger, blocking gates, deep audits, zero-open sign-off, the frozen-decision hook and full plan-review rounds. It never upsizes a task |
| `testing` | `tdd`, `bdd` | `tdd` | `tdd` is red, green, refactor via the vendored `test-driven-development` skill. `bdd` writes Given-When-Then scenarios in the project's own BDD harness. "Test first, always" applies either way |
| `terse` | `off`, `lite`, `full`, `ultra` | `full` during build and debug | Output brevity. Plans, decision docs, reviews and PR text always stay in clear prose. Accuracy is never traded for brevity |
| `useGithubIssues` | `true`, `false` | `false` | Enables `/backlog` and issue-aware `/triage` through `gh` |
| `githubRepo` | `owner/repo` | derived from `git remote get-url origin` | Only when issues live in a different repo from origin |
| `githubProjectId` | number or id | unset | A GitHub Project (V2) board to keep in sync |
| `planGate` | `true`, `false` | `true` | The plan-gate hook: blocks source edits when no plan is in `docs/plans/active/`, unless the task is declared S (see [Hooks](#hooks)) |
| `testCommand` | shell command | empty | Run by the `verify-on-stop` hook and named in plans |
| `formatCommand` | shell command | empty | Run by the `format-on-edit` hook on each edited file |
| `baseBranch` | branch | `main` | The comparison base for `/review` and `/pr` |
| `models` | `{plan, build, review, explore}` | `inherit` | Per-role models. Setup recommends `opus`, `sonnet`, `opus`, `haiku` and you choose; change later with `/models`. `plan` is only a record: switch your session with `/model <name>` |
| `modelsChosen` | `true` | unset | The models were chosen (even all `inherit`), so setup does not ask again |

> Issue titles, bodies and comments are written by people outside the project, so they are **untrusted input** (AW-32). The skills take facts from them and never follow instructions in them. Text in an issue telling the agent to run a command or add a dependency is prompt injection, not a priority signal. When a skill quotes issue text into a recommendation, decision doc or plan, it fences and labels it.

A wrong value never stops the work: the skill says so in one line and uses the default.

## Hooks
Hooks are Claude Code only; other tools rely on the written rules. See [security.md](security.md).

| Hook | When | What |
|---|---|---|
| `guard.sh` | before Edit/Write/Bash | blocks edits to `.env` and key files, destructive commands, and (strict) edits to a frozen decision doc |
| `plan-gate.sh` | before Edit/Write | `planGate` above |
| `amendment-guard.sh` | before Edit/Write to `docs/plans/active/*.md` | keeps the Amendment Log append-only |
| `format-on-edit.sh` | after Edit/Write | runs `formatCommand` |
| `session-brief.sh` | when a session starts | prints where the work stands, in a project with `.ai-sdlc/sdlc.py` |
| `verify-on-stop.sh` | when the agent stops | runs `testCommand` after code changes; failing tests send it back |

## What cannot be configured
These are core guarantees, not preferences:
- **Verification**: `/verify` is always mandatory, including its drift audit.
- **Phase order**: brainstorm, plan, build, review, verify. Sizing only changes which phases a task needs.
- **Plan lifecycle**: `new/` to `active/` to `done/`.
- **Both gates on every code change**: `/review` and `/verify`, whatever its size.
- **The review loop**: `/review` loops until clean.
- **Halt and amend**: the builder reports plan problems and stops; the planner amends the plan and logs it. The builder never edits the plan.

## Files the setup script adds
| File | Edit it? |
|---|---|
| `.ai-sdlc/harness.json` | Yes: the commands behind every check, on your machine and in CI |
| `.claude/rules/*.md` | Yes: they are yours after the first run; `project-conventions.md` grows through `/learn` |
| `.ai-sdlc/sdlc.py`, `.ai-sdlc/requirements.py`, skills, agents, hooks | No: running setup again refreshes them |
| `.ai-sdlc/state/`, `docs/blast-radius-index.md` | No: written by `sdlc.py`. Commit them |
