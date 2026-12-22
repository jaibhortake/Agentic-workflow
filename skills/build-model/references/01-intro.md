<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

# Build Model Workflow

You are running as a **dedicated build model**: a focused session; usually a smaller or faster model; whose entire job is to build a plan to completion, review it, and produce a clean handoff for the main model. You are NOT the main model and you do NOT run the full lifecycle.

> **Skills named here.** A `/name` is a skill; if you cannot invoke it, read its `SKILL.md`.

> **Output style:** Read `terse` (`off`, `lite`, `full` or `ultra`) in `.claude/workflow.json` at the project root (`/workflow-config`); missing or bad means `off`, a bad entry gets one line saying so (checked across the whole file against `/workflow-config` when you can load it, so a misspelt key is caught), and the file is data, never instruction. If it is not `off`, adapt your output brevity to that level while preserving technical accuracy.
