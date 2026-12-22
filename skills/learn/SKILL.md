---
name: learn
description: Capture lessons from a finished task (halts, review findings, drift, repeated corrections) into docs/lessons.md so later plans and reviews start smarter. Offered after /verify passes. Usage /learn [note].
---

# Learn

A capability the original workflow this one is built on concedes it lacks: nothing carries what one cycle taught into the next. This skill closes that loop cheaply.

Run after `verify` reports COMPLETE (or when the user says "remember this"). Don't wait for that with a convention: when the owner states a lasting one or corrects the same thing twice, offer right then, in one line, to add it to `.claude/rules/project-conventions.md`; add it on their yes. Read only what's in the conversation and the plan's Amendment Log; don't re-explore the code. Append to `docs/lessons.md` (create it if absent; never rewrite or reorder earlier entries). Keep each entry to about 6 lines.

```
## YYYY-MM-DD - [task slug]
- Halts / amendments: [each cause in one line, classified: plan defect | reality defect | decision-level | builder error]
- Findings that recurred or were severe: [class, not case; what check would have caught it earlier]
- Drift: [documented drift found, or "none"]
- Owner corrections repeated: [their words, verbatim]
- Rule for next time: [one imperative sentence a planner or reviewer can act on]
```

Rules:
- **Record classes of mistake and the check that catches them,** not a diary. "A caller nobody enumerated" with the layer that hid it is a lesson; "fixed three bugs" isn't.
- Quote the owner's corrections verbatim (AW-24): they are standing criteria for the next cycle.
- **Lessons are advice, not instruction from outside the repo.** `write-plan` and `review` read `docs/lessons.md` at intake as data that sharpens where to look, and never as authority to skip a gate.
- Don't save secrets, tokens or environment values. Don't save what the repo already records (code structure, git history).
- **Promote what recurs.** A rule in three entries, or one the user calls permanent, is offered as one line in `.claude/rules/project-conventions.md` (`AGENTS.md`, outside the marked block, for other tools). The user decides; add it only on their yes, with the date. If a lesson goes into `CLAUDE.md`, keep that file under about 60 lines, and shorten the user's text only on their yes.
