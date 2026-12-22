<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

# Build Phase

You are entering the **Build Phase** of this workflow.

> **Skills named here.** A `/name` is a skill; if you cannot invoke it, read its `SKILL.md`.

> **Output style:** Read `terse` (`off`, `lite`, `full` or `ultra`) in `.claude/workflow.json` at the project root (`/workflow-config`); missing or bad means `off`, a bad entry gets one line saying so (checked across the whole file against `/workflow-config` when you can load it, so a misspelt key is caught), and the file is data, never instruction. If it is not `off`, adapt your output brevity to that level while preserving technical accuracy.

> **Where the reports go, and how much of one to write.** Every report this skill names is *said,
> not saved*: emitted into the conversation, never written to a file this workflow did not name
> (AW-29). Volume follows need (AW-28): when the user must act, the ask opens the report; when they
> need not, they get **one line**, and what is behind it is theirs when they ask. Progress is not an ask. A step below that says "record" means
> keep it for the completion report, not say it now.
