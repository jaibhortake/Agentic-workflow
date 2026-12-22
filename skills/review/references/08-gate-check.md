<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

## Round N: Gate Check: LOOP OR EXIT

**If ANY findings of ANY severity remain; first decide who fixes them.**

**Findings you are fixing yourself go to the ledger; the user gets one line** (AW-28): the counts by
severity, who is fixing them, and that nothing is needed from them. The full round goes to them when
they have to rule, which is when a Rework Brief goes back, when a finding changes the plan or the
decision document, when a fix needs rethinking, or when the review exits.

**A fix that needs rethinking goes to the user before the next round (RL-7).** The fix check's
"anything the fixes broke" and this round's findings show when a fix created a CRITICAL or MAJOR. A
slip put right within the fix's own approach is an ordinary finding. Stop and ask when fixing it
means changing the fix's approach, or when it is the second such defect in this review: the fix,
what it broke, and whether to fix it again or change the approach. Their answer decides how it gets
fixed, never whether: the exit stays zero findings.

**Settle each finding as a kind, across the whole change, before the next round (RL-8).** Name the
kind. List the set it can live in from the code or the schema, never from the plan or the diff's
own list, and search with a method that can see it. Where the sites repeat the same logic, the fix is
one shared mechanism the sites call, plus a guard that refuses the old shape where a cheap one can,
never each site by hand. Sites that only share a slip are corrected together, with no abstraction.
Record the kind, the search and its count in the ledger. A site outside this change is a Follow-up
unless the change depends on it or exposes it; when in doubt it is a Finding (*Findings vs.
Follow-ups*). Sites inside the change that repeat the same logic count toward the send-back test
below: at three or more, the brief's *Systemic* section decides the mechanism and the builder writes
it, so you stay the reviewer.

**Design the round's fixes as one set before writing any test or code for them (RL-10).** Verify
each finding, trace each kind to the decision or code that caused it, and decide every fix first:
findings with one cause take one fix, at the cause; each fix is the simplest change that removes its
cause, checked against the others and through the impact trace's three axes at the depth it needs
(for a Rework Brief, *Before you hand it over* runs them, once). Before a fix adds a state, flag, special case or control, take the simpler
design that could not have the defect. A fix that adds a control or feature the plan did not name
changes the plan, and goes to the user before it is made. **Stop patching** a unit that has taken
findings of one kind in three rounds, or that fixes have grown in states, flags, special cases or
paths in two rounds while its requirement has not changed (one fix adding a missing error path is
not growth): re-derive it from the plan's requirement and put the simpler design to the user beside
the patched one, in the RL-7 ask, before any edit to it (RL-11). Under `/build-model`, either of
these that changes the plan is carried as a Build Halt Report instead, as *Plan & Decision Conformance* says. A restart
at Round 1 after a Rework Brief keeps this review's history, for this and for RL-7; a unit's count starts again from the user's answer about it. The fix review (*Fixing them
yourself*, step 5) reads the fixes through the lenses before the work moves on or any outside reader
sees them, the fix check included.

Fixing them yourself is the default, and the only route under `/build-model`, where you are the build model. Otherwise send the work back to the build model when any of these hold:

- more than roughly **8 open findings**, or findings spanning more than half the phases;
- the same defect **repeats across three or more sites**: a systemic misunderstanding, not a slip;
- a **phase is missing, unwired, or untested** rather than merely wrong;
- fixing would mean substantially rewriting what the build model produced.

Past that volume you stop reviewing and start rebuilding; and you cannot review code you just wrote. Small, local, few: fix them here.

### Sending back: the Rework Brief

It goes to a model with no memory of this review, so it carries a plan's contract burden: self-contained findings, decided fixes, and the exact run that proves each one. **A brief is a plan, and it gets a plan's review before it leaves your hands.** See *Before you hand it over*, below.

```
## Rework Brief: [feature]

**Plan:** [path]   **Base:** [commit/range]   **Round:** [N]
**Do not touch:** [files/areas outside scope; unrelated worktree changes]

### R1: [SEVERITY] [one-line title]
**Where:** `path/to/file:120-134`
**Now:** [what the code currently does]
**Wrong because:** [defect, contract, or plan requirement violated; cite plan §/decision doc]
**Required:** [the specific change; decided, not "consider"]
**Yours to judge:** [omit unless the brief genuinely cannot decide this. Where it appears, say what
must be reported back: which way you went, and what you traced to check it]
**Prove it:** [the run that must go green; plan criterion or test id] → [assertion that must pass]

### R2: ...

### Systemic
[Each kind whose sites repeat the same logic: the pattern once, the search that found its sites and
the count, every site, and the one shared mechanism and guard that fix it. The sites only call it
(RL-8).]

### Standing criteria
[Every general criterion the owner stated during this review, verbatim. They apply to every item
above and to every later round, not only to the case that prompted them. "None." if there are none.]

### Do not regress
- `[full suite command]` → [current expected result]. T4 full, never a scoped run
- `[the plan's Test Commands rung this rework touches]` → [current expected result]
- [invariants/paths already verified; must still hold]
```

Every item gets a failing-test-first instruction. Never send a partially-fixed worktree; fix a finding fully or leave it untouched and list it. State which findings you already fixed so they are not re-litigated. When the build model returns, **restart at Round 1 with fresh intake**; its report is a claim, not evidence.

#### Before you hand it over

A brief is executed literally by a model that cannot see what you meant, so a wrong line number does not produce a question; it produces an invented implementation. Run the plan reviews that apply to a brief, the ones below, in the order `/write-plan` runs them and for the same reason: the trace can still add fixes to the brief, so names verified before it are names verified against a list that was about to grow.

- **First, trace what the fixes change the meaning of.** This is a plan's impact pass, run on the brief, and it starts from the code rather than from the brief: `/existing-mechanisms`' **impact trace**, all three axes. **Structural**, for every symbol, default, format or contract a fix alters, what reaches it and what it reaches, including the inbound edges that never spell the name. **Functional**, which end-to-end flows the fixes move, since a review fix that satisfies a finding and breaks a flow is the worst possible trade at this stage. **Consolidation**, whether the fixes leave anything unused, add a pathway beside an existing one, or duplicate something the codebase already has; a rework round is where that happens most, because each finding is fixed in isolation. **Count the call sites; do not estimate them.** A brief that says four sites where there are seven is executed at four, and comes back green. A fix whose callers are not in the brief is the review handing the build model the same gap the plan had.
- **Then walk each fix through the cases around it.** This is `/review-lenses`' logic lens, applied to the brief. A review fix is written against one finding, which makes it the most likely change to break the cases next to it: the empty input, the page boundary, a crash between its writes, two copies running at once, a helper reused across a contract it was never built for. Step each fix through those with concrete values before handing it over.
- **Then read the brief back against the decision document.** It can satisfy every finding you raised and still ask for something the decision ruled out. It is the same drift pass you run on the code, run on your own instructions.
- **Then check that each fix's failing test would actually fail.** This is the proof lens: name the revert, confirm the break is observable at all, and confirm the assertion sees it. A brief whose tests go green on the unfixed code comes back green and unfixed.
- **Then confirm every name, file, line and command in it exists, and every cited line holds what the brief says it does.** A line number that resolves to the wrong code passes an existence check. Check them one at a time against the codebase, not against your memory of reading it an hour ago. This is `/existing-mechanisms`' *"`/review`, before a Rework Brief is handed over"* row: the second sweep, run against the artifact.
- **Test every search pattern the brief hands over against every form of the defect.** A pattern given to a build model defines what it fixes, so one that matches `row[0]` and misses `rows[j][0]` or a tuple unpacking leaves those sites unfixed and the round green. Run it, and confirm it finds each form you know of before it goes in.
- **And check whether any fix is inert without another.** Two guards on consecutive lines means removing one changes nothing. Name the pairing and require them built together, or the round costs a relaunch and moves nothing.

### Fixing them yourself

1. **Prove it before you fix it.** For anything behavioural, write or identify a **failing** test first. A fix with no failing test to its name is unverifiable, and this workflow does not permit untested patches; least of all during the review that exists to catch them.
2. **Investigate before patching.** If the behaviour surprises you, run `/debug`. Fix the root cause; a symptom that disappears without explanation is a finding you hid rather than resolved.
3. **Re-run in widening circles**, per `/test-scope`'s *"`/review` while fixing findings inside a round"* row: the new test, then the impacted or segment suite. The full suite belongs at sign-off, not after every finding. Record which runs you did, at which rung, and what they reported, for the summary.
4. **Preserve unrelated work.** Do not revert, stash, reformat, or tidy anything outside the scope established at intake. If a fix genuinely requires it, say so in the summary.
5. **Review the fixes through the lenses: the fix review (RL-10).** Take the diff this round's fixes made and run each lens over it and what it reaches, one at a time, in order: **impact** (what else calls, reads or depends on what changed: `/existing-mechanisms`' three axes at the depth the fix needs) · **removal** (each deleted line: its job, and where that job lives now) · **logic** (step the fixed code through the cases around each finding, not only the one reported) · **behaviour** (the fixed path, driven where you can drive it) · **business sense** (would a typical user find what the fix does odd) · **proof** (each fix's failing test fails on the revert, checked as *Tests* above asks) · **coherence** (each fix against the code around it, the other fixes, and the plan). One ledger line per lens: what it checked, what it found or that it found nothing; none is skipped. What it finds is settled as one set, the same way, and those fixes get a fix review of their own, until one finds nothing. Only then does the fix check start.
6. **Go back to Part 2, Round N+1.** Re-read from disk, run the full checklist again.

**Only when zero findings remain (CRITICAL = 0, MAJOR = 0, MINOR = 0), every ledger row is settled, a deep read that was started has returned or is recorded in the ledger as not having run, every fix check started has returned and been settled, and a configured `code` list has run its course (*The code list*, below: each reviewer read, failed or was skipped; none runs under `/build-model` or with reviews off):** take the sign-off run, then write the final summary, then start `/verify` in the same turn, unless the owner waived it by name or the change is prose docs only (AW-30); under `/build-model`, hand back to it for its handoff instead. The only pause between the two gates is the compact suggestion, and only with `advance: manual`; stopping after the sign-off for anything else is not allowed (AW-30). An outside-review offer made with the sign-off does not hold `/verify`; if the user runs that review, its findings reopen this one at Round N+1 and verification runs again after the next sign-off.

### The code list, before sign-off

When `reviewers.code` in `.claude/workflow.json` lists reviewers (read it now, `/workflow-config`) and
`reviewers.enabled` is not false, they read
**once per review, when a round first reaches zero findings and no fix check is still reading** (RL-9), before the sign-off run and before
`## Review Complete` is written, so a sign-off means each has read, or its skip or failure is on record. They read even when the deep
read ran. They run in order, one at a time (RL-9), with no question per review (a CLI tool only after the session's one yes; a `subagent` needs none), by `/review-lenses`' *Running a configured list*; the
binding rules for starting them are the ones *Fresh readers* gives, and two more: an entry for the
tool this session runs in is skipped unless `reviewers.skip_own_tool` is false, and an ask the user
must rule on stops the list until they answer. Each gets the outside-review
brief filled in for this build: the change, the decision document and the business requirement, not
the plan. Each reviewer's findings reopen this review at Round N+1, which runs to zero with its fix
check, and only then does the next reviewer read; after the last, the review signs off. The list
does not run again in this review. If a reviewer's findings send a Rework Brief back, the reviewers
that have read do not read again; those that had not yet read run when the restarted review first
reaches zero. A `[BUSINESS SENSE]` question one of them raises waits for the sign-off's *For the
owner* line like any other. Under `/build-model`, none of them runs.

**The sign-off run** is `/test-scope`'s *"`/review` sign-off"* row: the full suite. If you made a full-suite run earlier in this review and have changed nothing since, cite that run under the citable-run rule instead of repeating it, and write the citation into the summary with what proved the tree unchanged. A review that found nothing therefore costs one full-suite run, not two; a review that fixed something costs two, because the first one is no longer about this code.

Then `/verify`. You proved the *code* is sound; that is a different, final gate, and it is not another review. It re-checks the plan's requirements line by line, which always runs fresh, and it needs a full-suite run true at the moment of completion, which is exactly the run you just recorded. Leave it citable: record the rung, the exit code and the counts in the summary below, and change nothing after signing off.

**DO NOT exit with open MINOR findings.** "We can clean those up later" is how codebases rot. You are the person who said this was good enough; make it actually good enough. The only legitimate dismissal is demonstrating in writing that a finding was wrong, on the evidence RL-5 names; "low priority" is not a dismissal.

---
