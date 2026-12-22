<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

# Planning Phase

You are entering the **Planning Phase** of this workflow.

> **Skills named here.** A `/name` is a skill; if you cannot invoke it, read its `SKILL.md`.

> **Output style:** Read `terse` (`off`, `lite`, `full` or `ultra`) in `.claude/workflow.json` at the project root (`/workflow-config`); missing or bad means `off`, a bad entry gets one line saying so (checked across the whole file against `/workflow-config` when you can load it, so a misspelt key is caught), and the file is data, never instruction. If it is not `off`, adapt your output brevity to that level while preserving technical accuracy.

> **How much of this reaches the user.** The plan goes in the file, and each review pass's result
> goes in its Review Passes block. The user hears what they must rule on, and it comes first: a
> round of questions before the phases are written, a
> difference from the decision document, a business-sense question, a removal with no replacement,
> a plan that outgrew the size they agreed to, a fix that needs rethinking (RL-7), what a reader could not check and no pass covered, and the
> once-per-session question before `.claude/workflow.json` sends the work to another vendor's tool. A configured
> reviewer list running is one line when it starts and one per reviewer, naming the reviewer and what it found. Everything else is one line (AW-28), such as
> "ten passes, two rounds, 14 found and fixed, nothing needs you". Passes are worked, not narrated one by
> one, and any of them is theirs when they ask. Everything you emit is *said, not saved*, except the plan and, for a build that will span compactions, `WORKING-MEMORY.md` (AW-29).
