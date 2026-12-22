# Agentic-workflow

Clone it, run one command, and an AI coding agent works in your project the way a careful team does: **brainstorm → plan → build → review → verify → close**, with the checks and CI to back it up. For new and existing projects, any stack. Works with Claude Code, Cursor, Codex and Gemini / Antigravity.

The idea is **intent-audited development**. You decide what to build and that decision is written down. Your strongest model plans it and checks the result; a cheaper model (or another tool) can do the building. Nothing counts as done until the finished work has been checked against what you originally meant, with a test run made in this session as proof.

## How it flows

```mermaid
flowchart TD
    A(["You: /workflow your task"]) --> B{"Size the task"}
    B -->|"S: clear spec, 2 files or fewer"| S1["Build, tests first"]
    B -->|"M: gaps to decide, 3+ files"| P
    B -->|"L: new module, schema, API or auth"| BR["/brainstorm<br/>options and a decision doc<br/>no code"]
    BR --> P["/write-plan<br/>phased plan in docs/plans/new/<br/>then ten review passes"]
    P --> AP{"You approve<br/>the plan?"}
    AP -->|"changes wanted"| P
    AP -->|"approved: plan moves to<br/>docs/plans/active/"| BP["/build-phase, one phase at a time<br/>check the plan, tests first,<br/>scoped tests, self-review"]
    BP -->|"the plan is wrong"| H["Builder halts and reports.<br/>Planner amends the plan<br/>and logs it"]
    H --> BP
    BP --> RV["/review<br/>fresh eyes on the whole change<br/>loops until zero findings"]
    RV -->|"too much to fix in place"| RW["Rework brief<br/>back to the builder"]
    RW --> BP
    RV -->|"clean"| V
    S1 --> RV
    V["/verify<br/>fresh test run, plan checklist,<br/>drift audit against your intent"]
    V -->|"drift nobody agreed to"| D{"You decide"}
    D -->|"send it back"| BP
    D -->|"accept: logged as an amendment"| SH
    V -->|"pass"| SH["/close-feature<br/>feature record, docs, roadmap;<br/>plan moves to docs/plans/done/"]
    SH --> PR["/security-check, then /pr"]
```

**Why it works**

- **Intent is written down and locked.** `/brainstorm` records what you chose, what you ruled out and what users will see. After you approve the plan, only you can change it.
- **The plan is a file, not a chat.** It names every decision, so a cheaper model can build it without guessing.
- **The builder stops instead of improvising.** If the plan has a gap, it reports back; the planner fixes the plan and logs the change.
- **Review owns the code.** It looks through seven lenses (impact, removal, logic, behaviour, business sense, proof, coherence), one at a time, and repeats until a round finds nothing.
- **Drift blocks "done".** `/verify` compares your intent to the plan and the plan to the code. A difference nobody agreed to stops the claim.
- **Hooks enforce it.** No source edits without an approved plan, an append-only change log, no secret-file edits.
- **Token-aware.** Small tasks skip the ceremony, tests are scoped per gate, and each skill's long explanations load only when a step needs them.

## 1. Set it up

Needs Python 3.8+ and git. Node.js 18+ for the check runner.

```bash
git clone https://github.com/jaibhortake/Agentic-workflow.git
python Agentic-workflow/setup_ai_sdlc.py path/to/your-project --one-click
```

It looks at what is already there, asks a few questions, and sets up everything in one go. Running it again after `git pull` updates the workflow and keeps your settings, scripts and text.

**In the middle of a project?** Same command. It finds your folders whatever they are called, uses the tools you already use, and does not touch your code. Then `/setup-project` learns your conventions, and `/workflow add <feature>` builds the next feature on top of them.

| You have | Add |
|---|---|
| A requirements document (md, txt, docx, pdf) | `--requirements path/to/file.docx` |
| Cursor, Codex or Gemini / Antigravity instead of Claude Code | `--tool cursor`, `codex`, `agy`, `all`, or several with commas |
| Java, .NET, Go or Rust | nothing: the commands are found from the project. Override with `--test-cmd`, `--lint-cmd`, `--build-cmd` |
| Another stack | `--test-cmd "..." --lint-cmd "..."` |
| An unattended run | `--yes` |
| An older `/sdlc-*` setup | `--replace-old`: moves it to `.ai-sdlc/old/`, deletes nothing |

`python Agentic-workflow/setup_ai_sdlc.py path/to/your-project --verify` checks a setup later. **Only the skills,** without checks, CI or project files: `install.sh`, `install.ps1` or the Claude Code plugin ([installation](docs/installation.md)).

## 2. First run

Open the project in your agent and type **`/workflow`** (other tools: ask the agent to run the `workflow` skill). It is the only command you need to remember: it runs the rest and always ends with the next thing to type.

The first time, it runs `/setup-project`, which reads your code, or settles the open points with you when there is none yet, and fills in the project facts and real commands. With a requirements document, `/roadmap` comes next: it splits the requirements into ordered modules.

What is in your project now:

| Path | What it is |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | The workflow rules (a marked block that updates replace) and your project facts |
| `.claude/skills/` or `.agents/skills/` | The skills, as slash commands |
| `.claude/agents/`, `.claude/hooks/`, `.claude/settings.json` | Sub-agents and safety hooks (Claude Code) |
| `.claude/rules/` | Backend, frontend, AI, security and folder rules, loaded only for matching files |
| `.claude/workflow.json` | The one settings file |
| `docs/plans/{new,active,done}/`, `docs/decisions/` | Plans and decision docs |
| `docs/project/`, `docs/roadmap.md` | Requirements, intent, stack, architecture, and the order of modules |
| `docs/features/`, `docs/blast-radius-index.md` | What each finished feature touched, and an index of it |
| `.ai-sdlc/` | Machine files: the state tool, evidence, check steps |
| `scripts/harness.mjs`, `lefthook.yml`, `.github/workflows/ci.yml` | The same checks on your machine, at commit and in CI ([map](scaffold/files/harness.md)) |

## 3. How to use the skills

The only command to remember is **`/workflow`**. Add what you want in ordinary words, or nothing to carry on where you left off. It sizes the task, tells you the path, runs the phases, and always ends with the next thing to type. Everything below is what happens, and what you can type yourself.

**A small fix (S).** Clear spec, two files or fewer.
```
/workflow fix the off-by-one in the pagination helper
```
It builds with a failing test first, then runs a short `/review` and `/verify`. No plan file. For a bug it runs `/debug` first: find the root cause, fix it, add a regression test.

**A medium feature (M).** Some decisions to make, or three or more files.
```
/workflow add CSV export to the reports page
```
It runs `/write-plan` and saves a phased plan to `docs/plans/new/`. Read it like code. Reply "approved" (or ask for changes) and the plan moves to `docs/plans/active/`. Then `/build-phase` builds it phase by phase, `/review` and `/verify` check it, and `/close-feature` records it.

**A large feature (L).** New module, or a schema, API or auth change.
```
/brainstorm offline support for the sync layer     # options, risks, a decision doc; no code
/decision-summary                                  # any time: what has been decided, in plain words
/write-plan offline-sync                           # the phased plan
                                                   # you approve; the decision doc is now locked
/build-phase docs/plans/active/offline-sync.md 1   # phase 1; repeat per phase (it drives this itself)
/review                                            # loops until clean
/verify                                            # fresh evidence + drift audit
/close-feature                                     # feature record, docs, roadmap, index
/security-check
/pr
```
**`/workflow` drives these steps for you.** It stops for your answers, your approval of the plan, a halted build, unapproved drift and the final report. To start every step yourself: `/workflow-config advance=manual`.

**A whole product.** `/roadmap` once, then `/workflow FEAT-001`, `FEAT-002` and so on. `python .ai-sdlc/sdlc.py next` always says what comes next.

**Hand the build to a cheaper model.** Plan with your strongest model, then in a second session (Sonnet, Cursor, Codex, Gemini, a local model) run:
```
/build-model docs/plans/active/offline-sync.md
```
It checks the plan, builds every phase, reviews its own work, writes a handoff summary and stops. Paste that summary into your main session: it re-reviews with fresh eyes and runs `/verify`. If the builder finds the plan wrong it halts with a report instead of guessing.

```mermaid
flowchart LR
    subgraph PL["Planning model: your strongest"]
        p1["/brainstorm"] --> p2["/write-plan"]
    end
    subgraph BM["Build model: can be cheaper, or another tool"]
        b1["/build-model<br/>runs /build-phase<br/>for every phase"]
    end
    subgraph RM["Review model: fresh eyes"]
        r1["/review"] --> r2["/verify"]
    end
    p2 -->|"the plan file<br/>docs/plans/active/"| b1
    b1 -->|"build handoff: halts,<br/>deviations, test runs"| r1
    b1 -.->|"halt report if the plan is wrong"| p2
```

**Choosing models.** Setup asks which model each phase uses. It recommends `opus` to plan and review, `sonnet` to build and `haiku` to search, since a good plan needs less of the builder, and you can pick anything else, including your session's model. With `--yes` or the install scripts nothing is asked and every role stays on your session's model until `/setup-project` asks. The plan model is always your session's own: switch it with `/model opus`.

**Long sessions and getting back into it.**
- `/compact-brief` writes a one-line compact command plus a resume brief to paste after it, so work survives a context compaction. `/handoff` does the same for a fresh session or a teammate.
- `/triage` recommends what to pick up next from your plans, handoffs and issues.
- `/learn` saves what a finished task taught you to `docs/lessons.md`.

**Everyday settings.**
```
/models build=sonnet review=opus explore=haiku   # a model per role
/workflow-config rigor=strict testing=bdd terse=lite
/terse off                                       # full-prose output
/backlog bug "login fails on empty password"     # GitHub Issues, if enabled
```

## What each skill does

**The lifecycle**

| Skill | What it does |
|---|---|
| `/workflow` | Entry point. Sizes the task (S/M/L), routes it, and holds the rules every other skill follows |
| `/brainstorm` | Explores the problem before any plan: approaches with trade-offs, challenges the obvious one, writes a decision doc. Never writes code |
| `/write-plan` | Writes a phased plan a cheaper model can build without guessing, then runs ten review passes on it |
| `/build-phase` | Builds one phase of an approved plan: reviews the plan, writes tests first, runs scoped tests, self-reviews. Stops and reports if the plan is wrong instead of improvising |
| `/build-model` | For a separate, cheaper build session: builds every phase, reviews, writes the handoff, then stops |
| `/review` | Independent review of the built change against the decision doc and plan. Loops until no findings are left; sends too-large rework back as a brief |
| `/build-handoff` | Writes the fixed-format record of a build: halts, deviations, test runs, unproven criteria, concerns |
| `/verify` | The final gate. Fresh test run, line-by-line check against the plan, and a drift audit from decision doc to plan to code. Nothing is "done" without it |
| `/debug` | Finds the root cause before fixing, then requires a regression test |
| `/close-feature` | Writes the feature record from the real diff, updates the project docs, archives the plan, refreshes the roadmap and index |
| `/security-check` | Pre-PR check for secrets, injection, auth, data exposure and dependencies |
| `/pr` | Writes the PR title and description from the plan and verify evidence |

**Around the lifecycle**

| Skill | What it does |
|---|---|
| `/triage` | Recommends what to work on next from plans, handoffs and issues, without wasting loaded context |
| `/backlog` | GitHub Issues: file bugs and features, link a plan to its issue, close after verify |
| `/decision-summary` | Plain-words recap of what has been decided so far. Changes nothing |
| `/compact-brief` | One-line compact command plus a resume brief, so work survives a context compaction |
| `/handoff` | Resume notes for a fresh session or a teammate |
| `/learn` | Saves lessons from a finished task to `docs/lessons.md` |
| `/terse` | Short output while building and debugging. Plans, reviews and PR text stay in full prose |
| `/models` | Choose the model for each role (plan, build, review, explore) |
| `/workflow-config` | Change settings in `.claude/workflow.json` |
| `/setup-project` | Fills in your project facts (step 2) |
| `/roadmap` | Splits requirements into ordered modules |
| `/ask-owner` | How questions are put to you: only the ones that change the work, each with a recommendation |
| `/drive-codex`, `/drive-cursor`, `/drive-agy`, `/drive-claude` | Run another command-line agent to build or review a plan |

**Used by the skills above (not run directly)**

| Skill | What it does |
|---|---|
| `existing-mechanisms` | Eight questions about what the codebase already does, so nothing is duplicated or orphaned |
| `review-lenses` | The seven review lenses plus security, and the brief for handing a review to another model |
| `drive-common` | What every driven command-line agent has in common |
| `test-scope` | How wide each test run must be, and when an earlier run may be cited |
| `knowledge-graph` | How to use a [graphify](https://github.com/Graphify-Labs/graphify) index, if you have one |
| `test-driven-development`, `systematic-debugging` | Test-first and root-cause discipline, from [obra/superpowers](https://github.com/obra/superpowers) (MIT) |

Each skill's `SKILL.md` is the short, binding version. Its `references/` folder holds the full explanation and examples, loaded only at the step that needs them.

## Hooks (Claude Code)

Rules in markdown are advice; hooks always run.

- `guard.sh`: blocks edits to `.env` and key files, destructive commands, and edits to a frozen decision doc.
- `plan-gate.sh`: blocks source edits until a plan is approved in `docs/plans/active/`. For an S task, write one line to `docs/plans/.s-task` first. Docs, tests and config always pass.
- `amendment-guard.sh`: an active plan's Amendment Log is append-only.
- `format-on-edit.sh`: runs your `formatCommand` on each edited file.
- `session-brief.sh`: starts each session with where the work stands.
- `verify-on-stop.sh`: runs your `testCommand` before the agent may finish; failing tests send it back.

## Settings

In `.claude/workflow.json`; change them with `/workflow-config`.

| Key | Meaning |
|---|---|
| `testCommand`, `formatCommand`, `baseBranch` | Filled by `/setup-project` |
| `advance` | `auto` runs on and stops only where you are needed; `manual` stops after every step |
| `questionStyle` | `rounds` (related questions together) or `single` |
| `reviewers` | Other models or tools that review the decision, plan and code |
| `rigor` | `standard` or `strict` (L tasks always run strict) |
| `planGate` | `true` (default): no source edits without an approved plan |
| `testing` | `tdd` or `bdd` |
| `terse` | `off`, `lite`, `full`, `ultra` |
| `useGithubIssues` | `true` enables `/backlog` |
| `models` | Per-role models, or use `/models` |

## Credits and license

Built on [sawflow](https://github.com/nikhilw/sawflow) and [superpowers](https://github.com/obra/superpowers); see [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).

MIT License
