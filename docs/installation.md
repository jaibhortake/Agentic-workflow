# Installation reference

The [README](../README.md) has the short version. This page covers per-tool targets, both installers, the Claude Code plugin, the full skill inventory and what's vendored.
## Full setup: `setup_ai_sdlc.py`

```bash
python Agentic-workflow/setup_ai_sdlc.py path/to/project --one-click
```

Installs the workflow and also the check runner, CI, git hooks, project docs, rules and, for a new Python or Node project, the folder skeleton. `--help` lists every flag. What it does with what you already have:

- `package.json` scripts, `CLAUDE.md`, `ci.yml`, `lefthook.yml` and other project files of yours are kept. A script whose name is taken is added as `harness:<name>`.
- `.claude/settings.json` and `.claude/workflow.json` are merged: yours stays, missing hooks and keys are added.
- Skills, agents and hooks of this workflow are refreshed, keeping the models you chose. Change them here, not in the project.
- An older `/sdlc-*` setup stops it, until you pass `--replace-old`.

| Stack | What you get |
|---|---|
| Python, React or another Node frontend | Folder skeleton for a new project, environment, linting, tests, CI |
| Node backend | Folder skeleton, tests from its `package.json`, CI |
| Java or Kotlin (Maven, Gradle), .NET, Go, Rust | Your build, lint and test commands in the checks and in CI. No skeleton: use the stack's own generator |
| Anything else | The commands you give with `--test-cmd`, `--quick-cmd`, `--lint-cmd`, `--format-cmd`, `--build-cmd` |

## Skills only: `install.sh` and `install.ps1`

```bash
./Agentic-workflow/install.sh path/to/project --tool claude          # macOS / Linux / Git Bash
.\Agentic-workflow\install.ps1 -Project path\to\project -Tool claude  # Windows PowerShell
```

The same script with `--skills-only`: no checks, CI or project files. `--tool` / `-Tool` takes `claude` (the default), `cursor`, `codex`, `agy`, `gemini`, `all`, or a comma-separated list.

| Tool | Skills | Rules | Also installed |
|---|---|---|---|
| Claude Code | `.claude/skills/` | `CLAUDE.md`, which imports `AGENTS.md` | agents (`builder`, `reviewer`, `explorer`, `outside-reviewer`), hooks, `.claude/settings.json` |
| Cursor | `.agents/skills/` | `AGENTS.md` (read natively) | |
| Codex | `.agents/skills/` | `AGENTS.md` (read natively) | |
| Gemini / Antigravity (`agy`) | `.agents/skills/` (Gemini's alias for `.gemini/skills/`) | `GEMINI.md`, which imports `AGENTS.md` | |
| every tool | | `AGENTS.md` (a marked block) | `.claude/workflow.json` (config, read by the skills whatever the tool), `.claude/presets/`, `docs/plans/{new,active,done}/`, `docs/decisions/`, `.gitignore` entries |

Cursor, Codex and Gemini share one `.agents/skills/` copy, so `--tool cursor,codex,gemini` writes it once. Hooks run only in Claude Code; the other tools rely on the written rules, so `plan-gate` and `amendment-guard` don't apply there.

Claude Code models per role (Claude only): `--plan opus --build sonnet --review opus --explore haiku` (`-Plan`, `-Build`, `-Review`, `-Explore`), or later `/models`.

### Claude Code plugin
```
/plugin marketplace add jaibhortake/Agentic-workflow
/plugin install agentic-workflow@agentic-workflow
```
The plugin ships skills (vendored superpowers included), agents and hooks, and updates with `/plugin update`. It doesn't create `docs/plans/` or `.claude/workflow.json`; run `/setup-project` once, or the installer with `--tool claude`. Hooks that read config (`plan-gate`, `verify-on-stop`, `format-on-edit`) do nothing until `.claude/workflow.json` exists.

### Existing projects
Missing keys and hooks are added to `.claude/workflow.json` and `.claude/settings.json`; what you set stays. `planGate` is on when it is added: set it to `false` to allow source edits without an approved plan.

## The skills

Every skill, with what it does, is listed in the [README](../README.md#what-each-skill-does). Each skill folder travels whole, so its `references/` and supporting files always come along.

### Vendored, and retired
- `test-driven-development` and `systematic-debugging` come from obra/superpowers through `pull-superpowers.sh` / `pull-superpowers.ps1`. They're committed under `skills/` (each with its `LICENSE` and a `SOURCE.md` naming the commit), so the plugin ships them. Don't edit them by hand; re-run the script.
- `verification-before-completion` (superpowers) is never installed: `/verify` replaces it with the same Iron Law plus the requirements tick-off and the drift audit. Two skills claiming one gate would leave the agent picking whichever it read first. If you have it installed from elsewhere, remove it yourself.

## Manual install (no installer)
Copy `skills/*` into your tool's skills directory from the table above, copy `AGENTS.md` into your project, and create `docs/plans/{new,active,done}/`, `docs/decisions/` and `.claude/workflow.json` (from `templates/`). For Claude Code, also copy `agents/` to `.claude/agents/`, `hooks/*.sh` to `.claude/hooks/`, and `templates/settings.json` to `.claude/settings.json`.

## Machine setup for headless runs
To drive Cursor, Codex, Gemini CLI or Claude CLI headless as a build model or reviewer, see [extras/agent-cli-setup.md](extras/agent-cli-setup.md).
