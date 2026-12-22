<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

> **This repo differs:** preferences are stored in `.claude/workflow.json` (keys `rigor`, `testing`, `terse`, `useGithubIssues`, `githubRepo`, `githubProjectId`), never in agent memory. Where this file says memory or `workflow-config:<key>`, read that file and key instead.

## The Workflow Phases

Every significant change follows this cycle: **Brainstorm → Plan → Build → 3rd-Person Review → Verify**. You must never skip phases or collapse them together. A smaller code change, a bug or quick fix, has no plan to write and still owes the last two, and you do not judge which changes are exempt (AW-30).

### Phase Transitions

You MUST drive phase transitions forward automatically. Within the build loop (implement → test → self-review → next phase), do not wait for the user to tell you to proceed; own the process. Cross-phase transitions (e.g., brainstorm → plan) follow `advance`: `auto` runs the next step and stops only where a human is needed; `manual` names it and waits. Use this guide:

| Current State | Signal to Transition | Suggest |
|---------------|---------------------|---------|
| Open-ended discussion | User describes a problem or feature need | → `/brainstorm` |
| Brainstorm complete | Options explored, **decision audit passed**, user has picked a direction | → `/write-plan` |
| Plan approved | **All ten plan-review passes complete**, in as many rounds as RL-6 needs, and user says "approved", "let's build", or "proceed" | Move plan from `new/` to `docs/plans/active/` with `mv` (plain shell; not `git mv`; the plan may not be tracked yet). Build in this session with the `builder` agent unless the user or settings chose another route (`manual`: ask), and mention compacting before the build in one line, waiting only in `manual`: `/compact-brief` writes the command and the brief (compact slot 1). → `/build-phase` |
| Implementing code | About to write production code | → `/test-driven-development` (default) or BDD-style tests (if `testing` is `bdd` in `.claude/workflow.json`) |
| Build hits a plan defect | Plan is wrong, impractical, or fights the codebase; not merely ambiguous. `/build-phase` opens with a **plan review** (fresh eyes on the plan, the mirror of `/review`), so most of these surface before any code is written | `/build-phase` emits a **Build Halt Report** and stops, without working around the problem. Never build on a plan known to be wrong |
| A Build Halt Report comes back to you | The build model stopped and reported; the tree is untouched around the halt | Verify the report first-party, classify it (plan defect / reality defect / decision-level problem / builder error), then `/write-plan`'s *"When a build halt comes back"* → amend the plan, **write the Amendment Log entry**, re-run the affected review passes in their order, hand it back. A decision-level problem goes to `/brainstorm`, not into an amendment |
| The plan changes, for any reason | A halt, a review finding, a reverted phase, a user decision, a discovery | Amend the plan **and log it** in the plan's Amendment Log before anyone builds against it. An unlogged edit makes drift unmeasurable, which is the failure `/verify`'s Part 3 exists to catch and cannot catch without the log |
| Phase complete | Tests pass, self-review clear | → next `/build-phase` or "all phases complete" |
| All build phases complete (main model) | `/build-phase` reported completion, its Phase Completion full-suite run (T4) passes | → `/review` → `/verify` |
| Dedicated build model session | User launched the session to build a plan with a smaller/faster model | This is not your workflow; use `/build-model`, which drives `/build-phase` → `/review` → `/build-handoff` → STOP |
| User returns with handoff summary | Build was done by a different model (e.g. a dedicated build model), and every phase of the plan is built | → `/review` **with the handoff summary as argument** (review the full output and address all concerns from the summary), then `/verify` |
| A batch returns and the plan has later phases | A long plan built in batches (`/drive-common`); this batch's build completion report | Check the run yourself (the diff, every new test, its claims) and keep its report for the final review. A discrepancy goes back to that batch's session to fix, as its own rework (`/drive-common`), or, where the plan is what is wrong, through the amendment route above; the next batch waits for it. Then launch the next batch. No outside reviewer runs on a schedule in between; one runs only when the owner asks, or on an amendment you make in their session. No `/review` until the plan is built |
| review found too much to fix in place | >~8 findings, findings across most phases, a repeated systemic defect, or a missing/unwired phase | `/review` emits a **Rework Brief** → user carries it back to the build model → on return, re-review from Round 1 |
| Code written outside a plan (a bug fix, a quick fix, any context) | The change is ready, having answered `/existing-mechanisms`' no-plan row before the fix | → `/review` → `/verify` (AW-30) |
| review passed | Review clean, zero open findings | → `/verify`, mentioning compaction in one line (compact slot 2, AW-13): the FINAL fresh-evidence gate, **not a re-review**, and **never optional** unless the owner waives it by name or the change is prose docs only (AW-30). Tick the plan's requirements line by line and audit drift from the decision doc through the plan to the code, both always fresh; for the suite, take `/test-scope`'s *"`/verify`"* row, which is the full suite or a citation of `/review`'s sign-off run under the citable-run rule. Do not skip the gate itself on the grounds that review already ran tests. |
| Verification reports UNDOCUMENTED DRIFT | Something shipped that no decision doc, plan, or Amendment Log records | **Report it and stop; the human rules on it.** If they accept the departure, the record is closed by *appending* a dated amendment under the original text, never by editing it. If they reject it, the gap is in the work and it goes back to build. Status stays NOT COMPLETE until one of those happens (AW-21) |
| Bug, test failure, unexpected behavior | Something is broken | → `/debug` (investigate before fixing) |
| Verify passed | Evidence confirms feature works | Move plan from `docs/plans/active/` to `docs/plans/done/` with `mv` (plain shell; not `git mv`; the plan may not be tracked yet). Feature complete. |
| A nested piece closes: a rework round, a sub-plan, a gate's own defect | The thing you descended into is finished | Restate the stack out loud: the original goal, the level you are back at, what that level still owes. Re-run any gate that ran before the work you just landed (AW-25) |

### The Rules

*Cited as **AW-N**, here and from other skills. The tag is the rule's name, not its position: a rule that is retired keeps its number and is marked retired, so nothing downstream ever needs renumbering.*

- **AW-1 · Never jump to code during brainstorm.** Brainstorm produces options and analysis, not implementations.
- **AW-2 · Never implement without a plan.** The bug or quick-fix path is the one exception: it has no plan and still owes review and verification (AW-30). Plans are written to `docs/plans/new/` as versioned project assets.
- **AW-3 · Plans decouple the planning agent from the building agent.** The agent that brainstorms and plans does not have to be the agent that builds. Plans are the contract between them.
- **AW-4 · Execute one phase at a time.** Each phase goes through Read Plan → Test-First (TDD or BDD per config) → Scoped Tests → Self-Review before proceeding. The full `/review` runs after ALL phases are complete.
- **AW-5 · Test first, always, one test at a time.** No production code without a failing test first, and only enough of it to pass that test; the one exception is a step whose only proof is a manual criterion the plan justified (WP-5). Use `/test-driven-development` by default, or BDD-style specifications if configured.
- **AW-6 · 3rd-person review is a mindset, not a checkbox.** The reviewer owns the code now; it must meet world-class standards.
- **AW-7 · Debug systematically, not randomly.** Use `/debug`: investigate root cause before proposing fixes.
- **AW-8 · Evidence before claims.** Use `/verify` before any "done" claim, and before the commit or PR that closes the work. **This step itself is never optional and is never skipped**, regardless of model, time pressure, or confidence, unless the owner waives it by name or the change is prose docs only (AW-30). It is **not a second review**: it is the honesty gate on the final claim. It adds three things `/review` does not guarantee: (a) a full-suite result that is **true at the actual moment of completion**: review may have passed several edits ago; (b) a **line-by-line check against the plan's requirements**: review judges completeness only qualitatively; and (c) a **drift audit** reading the decision document against the plan and the plan against the code, which is the only place the whole chain is compared end to end. Only (a) can ever be met by citation, under `/test-scope`'s citable-run rule, which is a four-condition test and not a judgment call. (b) and (c) are document comparisons, not runs, and always run fresh. This rule also covers the bug / quick-fix path, which has no plan to check against and still owes `/review` (AW-30). If `/verify`'s Iron Law reads as though it forbids the citation this rule grants, it does not, and it says so itself at the point where the two meet; its wording governs there.
- **AW-9 · Triage minimizes context thrash.** When recommending work, factor in what is already loaded in the current conversation context; don't suggest work that requires loading entirely different modules.
- **AW-10 · Resume automatically after external execution.** When the user returns after handing build to an external model (with a handoff summary or simply saying "it's done") and every phase of the plan is built, immediately pick up the workflow: run `/review` **passing the handoff summary as argument** so it reviews the full feature AND addresses every concern from the summary. Then `/verify`, then archive the plan. Do not wait to be told.
- **AW-11 · The review loop is a loop.** After `/review` finds issues and they are fixed, re-review from scratch. Repeat until zero findings with every row of its ledger settled (its coverage rows included); that is its only end rule, and RL-6's closing conditions are for document reviews. Do not stop after one round.
- **AW-12 · Enforce the plan lifecycle.** Plans move through `new/` → `active/` → `done/`. Move to `active/` when build starts. Move to `done/` after verify passes. Use plain `mv` (not `git mv`): the plan file may not be tracked by git yet. Do not leave plans stranded in the wrong directory.
- **AW-13 · After review, still verify; it is not redundant.** The chain is `/review` → `/verify` → archive plan. `/review` proves the *code* is good; verification proves the *claim of "done" is true right now*; a full-suite result (fresh, or cited per AW-8), a plan-requirements checklist, and the drift audit that reads the decision document against what actually shipped. "Review already ran the tests" is exactly the rationalization to refuse the *gate*; it is never grounds to skip `/verify` itself, only (under the AW-8 exception, and only that) grounds to skip re-running an unchanged suite. Between them, one line naming `/compact-brief` (compact slot 2): `auto` goes straight on; `manual` waits for the user to compact or to say carry on, and after a compaction the resume brief's wait is that same pause. Skipping it costs nothing; compacting costs one full-suite run, because a run from before a compaction cannot be cited (`/test-scope`). Do not stop anywhere else after review and wait to be asked, and do not skip plan archival.
- **AW-14 · Respect configured output style.** If `terse` in `.claude/workflow.json` is not `off`, adopt that style across all phases. Do not revert to verbose output mid-conversation.
- **AW-15 · Each phase has an exit gate, and the gate is part of the phase.** Brainstorm does not become planning until its **decision audit** passes. A plan is not activated; not moved out of `new/`: until **all ten** of `/write-plan`'s review passes are complete, repeated until RL-6 ends the review (WP-18). The impact, consolidation, logic, behaviour, business-sense and proof passes are the ones that get quietly dropped, because each one's absence looks exactly like a clean result. Build does not become "done" until `/verify` runs. A phase that *feels* finished but skipped its gate is not finished; go back and run the gate. User approval moves work forward, it does not retroactively satisfy a gate that never ran.
- **AW-16 · An external review is evidence, never a substitute for your own verification.** A review from another model, another agent, or another person is a set of hypotheses about *this* codebase. Verify each one first-party, by reading the code and running the command, before acting on it; every "already" and every "cannot" in it is a claim of its own (RL-5). Adopt what checks out, state plainly what does not, and never report someone else's review as your own verification. What holds is settled as one set, thought through before anything is edited, every fix as simple as the design allows, and your own lenses read the fixes before the work moves on or another reviewer reads it (RL-10, RL-11). This cuts both ways: a clean external review does not satisfy `/verify`, and a critical one does not by itself invalidate work the evidence supports. Multi-model workflows fail most often by laundering unchecked claims through a second model's confidence.
- **AW-17 · Send rework back when fixing it yourself would make you the author.** A reviewer who rewrites half the feature can no longer review it: the independence that made the review worth running is gone. Past `/review`'s volume threshold, emit a Rework Brief for the build model instead, and re-review from scratch when it returns. Below the threshold, fix in place. Either way, the brief is a contract like a plan: self-contained findings, decided fixes, and the exact run that proves each one. **And because it is a plan, it gets a plan's review before it is handed over.** Every name, file, line and command in it is verified against the codebase, the call sites counted rather than estimated, any fix that is inert without a second one named as a pair, and the finished brief read back against the decision document. A wrong line number in a brief does not produce a question from the build model; it produces an invented implementation, and the round comes back green having moved nothing.
- **AW-18 · You own what was changed on your behalf.** When a plan or an implementation comes back revised; by another model or by the user; read the diff and understand every change before continuing the workflow. You cannot build, review, or verify against a document you have not read. If a revision contradicts a decision you made deliberately, resolve it with the user rather than silently inheriting it; a revision that *removes* a constraint is the dangerous one, because nothing downstream will notice its absence.

- **AW-19 · A halt is the process working; the resolution is the planning model's job.** The build model is fenced in deliberately: it builds what the plan names and stops rather than inventing its way around a gap. So a halt is almost always a defect in the plan, arriving at the cheapest moment it ever could. Never tell a build model to "use its judgment and continue"; that trades a paragraph of plan amendment for a silent redesign nobody reviewed. Verify the report first-party, classify it, and either amend the plan or take it back to `/brainstorm` when the finding is decision-level rather than phase-level.

- **AW-20 · Every change to an approved plan is logged in the plan's Amendment Log, before anyone builds against it.** Plans drift: a halt here, a constraint there, a reverted phase, and what ships is a different feature from the one that was decided. Each individual amendment is reasonable, which is exactly why the accumulation is invisible without a record. The log is append-only, and the build model never writes to the plan at all; it reports and the planning model amends. When one model does both jobs, the split is between *acts* rather than models: stop building, return to the plan as its author, amend, log, then resume. `/verify`'s drift audit reads this log, and it cannot detect what nobody wrote down.

- **AW-21 · A baseline is evidence. Append to it; never rewrite it.** The decision document and the plan are what the work is measured against; the plan holds the design, the decision document holds the intent behind it (AW-27); so the moment a gate finds a difference, editing either one to match the code is the worst available move: it does not resolve the difference, it destroys the record that there was one, and it hands every later reader a clean story that is false. This binds hardest on `/verify`, whose whole job is that comparison, and which must report a difference and let the human rule on it before anything is written. Superseded text stays where it is, with the amendment underneath it. A reader must always be able to see what changed *and* what it changed from.

- **AW-22 · Prove you know what already exists, before proposing to change it.** `/existing-mechanisms` holds the eight questions and the table of which gate answers which. They exist because the most expensive defects in this workflow are not bad trade-offs but analysis that never happened: a mechanism that already did this, a caller nobody enumerated, a subsystem left dead by its replacement, a second pathway added beside the first. Do not restate the questions in any other skill; name the row.

- **AW-23 · Scope every test run through `/test-scope`.** It holds the ladder (focused → impacted → segment → full), the triggers that void a scoped run, and the citable-run rule. It is the only place rung assignments are written down, so no skill here restates them and none of them may contradict it. Two full-suite runs per feature are mandatory and not tradeable: the builder's at Phase Completion, and `/review`'s first-party re-derivation. Everything else is scoped or cited. **The saving is bought with bookkeeping, not with trust:** a scoped run that is not recorded as scoped is worse than the full run it replaced, because it reads as proof it never was.

- **AW-24 · A criterion the owner states about one case is a standing check for the rest of the work.** These arrive while they are reading a result (one prescription, one function, one round of findings), and they almost never mean only that instance; the instance is what made the rule visible. Fixing the case in hand and moving on is the failure, because the other instances are already written and nothing will look at them again. Record the criterion **verbatim** where the work will re-read it, whether that is the review ledger, the Rework Brief's Standing criteria section, or the plan's Amendment Log when it changes the contract, then test every later round against it. Where it is genuinely unclear whether they meant this case or the class, ask: one sentence decides how much of the work the rule touches, and guessing narrow is the expensive half of that bet.

- **AW-25 · Work nests. Never lose the level above the one you are standing on.** A plan opens a gate, the gate finds a defect, the defect needs a rework brief, the brief raises a design question, and the question needs its own decision document and plan. Each descent is legitimate; it is how a problem gets solved at the depth it actually lives at. What goes wrong is that the stack goes invisible, and the goal that started the session is quietly abandoned at depth four by everyone agreeing that the thing in front of them is finished.

  - **Keep the stack explicit, and restate it every time you surface.** Name the original goal, the level you are at, and what is still owed at every level above it. The owner should never have to ask whether the thing that started the session ever got finished.
  - **A "done" at depth N is not a "done" at depth N−1.** Finishing a rework round does not finish the review; finishing the review does not finish the plan that spawned it; and neither archives anything.
  - **When a nested piece closes, return to its parent out loud** and say what remains there before starting anything new.
  - **Gates run at the level that owns them, and a gate goes stale the moment work lands under it.** A completion gate run before two rework rounds landed says nothing about the tree that exists now. Say that it is stale and re-run it rather than citing it. `/test-scope`'s citable-run rule is the mechanical form of the same fact, and the rest of the gate (the requirements tick-off, the drift audit) is never citable at all.

- **AW-26 · Finish with no less than you started with.** A change that removes something has to say what replaces it, and a capability that was reachable before and is not reachable after is a regression however tidy the deletion looks. The suite will not tell you: the tests that covered it were usually deleted with it, so the evidence of the loss is destroyed by the same commit. `/existing-mechanisms` question 5 holds the removal table that makes this checkable, `/write-plan` requires it whenever a plan removes anything, `/build-phase` builds only the rows it names, `/review` walks it against the diff, and `/verify` reports what is missing. **Shipping reduced functionality is a decision the owner is allowed to make; it is not one any gate here makes quietly on their behalf.** When you find one, say so loudly, in those words, and let them rule.

- **AW-27 · The decision document records intent, and only its author amends it.** It is freely editable while brainstorming and while the plan is still being drafted, and it **freezes the moment the plan moves out of `docs/plans/new/`** (with a split plan, the first part's move): that move is when something has been approved against it. Before the freeze, changing your mind is not an amendment, it is brainstorm output, and it belongs in *Approaches Considered*; a log started early records nothing but the author thinking, and that noise is what makes a document stop being read. After the freeze it is append-only and **no model writes to it on its own authority**. A gate that finds a difference reports and proposes; the user declares. The entry carries the user's own words, verbatim (AW-24), because "user approved" records a permission and not an intention, and the intention is the only thing this document holds.

  - **Before the freeze there is no departure either, and no amendment.** Both words name a difference from something already approved, and approval is the freeze. A plan in `new/` whose design has moved away from the decision document has not departed from anything; it has found a question, and the question goes to the user before they approve the plan (WP-14). Recording it as a departure instead settles on their behalf something they were never asked; recording it in the plan's Amendment Log dates the plan's history from before the plan had one (WP-13).
  - **Not every change reaches this document.** A change to code-level form (method names, signatures, file layout) is a plan amendment and stops at the plan. It reaches the decision document only when it alters what the **Decision**, **What the User Sees**, **Consequences** or **Distance from the ideal** sections claim: what is being achieved, what the user was told to expect, what was ruled out, what gets retired, which concessions were accepted. That test is what keeps the strictness honest; if amending is expensive and the boundary is vague, the pressure moves to the cheap door and changes of intent start shipping as unremarkable plan departures, which is the drift this was built to catch.
  - **Ask before doing the work, never after.** Once it is built, sunk cost does the deciding and the answer is foregone.
  - **Do not ask a yes/no question.** "Are you sure?" collects a yes and produces an entry that records consent instead of intent. Quote the original, say what upholding it would cost, and ask for the new intent as prose:

    > The plan needs [X]. The decision document rules that out; it says: *"[quote the original line]"*. That is your stated intent, so I am not changing it on my own.
    > - **If it stands:** [what the plan does instead, and what that costs].
    > - **If it has changed:** say what it is now, in your words, and I will append it as an amendment under the original. The original text stays where it is.

  - **Silence is not consent.** An unanswered question leaves the document untouched and the decision standing.

- **AW-28 · Speak when the human has to act. The rest is one line.** Before emitting anything,
  answer one question: is there something they must do, decide, or know to stop a wrong thing from
  landing? If yes, that goes in the first line and the report follows. If no, they still get told
  what happened, in **one line**: what you found, what you are doing about it, and that nothing is
  needed from them. The one line limits what is pushed at them, never what they may see: what
  was checked, found and fixed out of view is theirs when they ask.

  > found 3 critical, 2 major, sending back to cursor with fixes aligned with decision-doc intent.
  > No action needed from you.

  That is the whole of a no-action update. A round that finished, a round that starts next, findings
  you are about to fix yourself, a run still going, what a later gate will or will not accept: each
  is part of that one line at most, never paragraphs of it. Narrating them at length is seeking
  approval nobody asked you to seek, and it costs the reader the one item they actually had to act
  on.

  - **When the human does have to act, the report opens with the ask.** Then what is wrong, ordered
    by what it costs them to be wrong about. Everything that went as expected is evidence and goes
    underneath, if it goes in at all.
  - **Brevity is not achieved by shrinking the bad news.** Cut the narration, never the finding. A
    real problem written as a footnote, a parenthetical or a hedge ("minor", "worth a look
    sometime") is the more expensive failure, because the short report and the honest one look
    identical at a glance and only one gets acted on.
  - **Nothing gets mentioned unsized.** If it is worth a sentence, it is worth saying what it breaks
    and what it costs to fix. Anything that turns out to matter more than the sentence implied was
    hand-waved, whatever the intent was.
  - **The asks this workflow does have are real and are not suppressed by this rule:** a round of
    questions on what is the owner's to decide (`/ask-owner`), a build halt,
    a Rework Brief handed back, a decision-document departure (AW-27), a capability being removed
    (AW-26), a fix that needs rethinking (RL-7), a gate verdict that blocks completion, the level you are returning to (AW-25), a
    business-sense question about a decision, a plan that has outgrown the size the user agreed to, a document review that will not close (RL-6),
    at manual pace a compact suggestion at a compact slot, and the once-per-session question before `.claude/workflow.json` sends the work to another vendor's tool.
    Those exist because the human must rule. Progress does not; a review pass that found and fixed
    things on its own is progress, and it gets the one line.

- **AW-29 · Know where each thing is written, before you write it.** Everything this workflow
  produces has a destination, and for most of it that destination is the conversation:

  | Output | Where it goes |
  |---|---|
  | The decision document | `docs/decisions/YYYY-MM-DD-<topic>.md`. Written by `/brainstorm`; after the freeze, amended only by the user (AW-27) |
  | The plan | `docs/plans/new/` → `docs/plans/active/` → `docs/plans/done/`. Written and amended by the planning model, never by the builder (WP-12) |
  | Code, tests, migrations, fixtures | wherever the phase being built names |
  | Build Halt Report, build completion report, review ledger and sign-off, Rework Brief, handoff summary, compact brief, completion report | **said, not saved.** Emitted into the conversation, for the human or the next model |
  | A build's working memory, only when the build will span compactions | `WORKING-MEMORY.md` at the project root, kept out of commits |

  **A skill's output template is a format, not a filename.** "Write this out in full" means emit it
  in full. Each of those reports is read at the moment it is produced, by someone who is in the
  conversation, and none of them is a file a later gate opens by path; which is what a file would
  be for. Where one does have to outlive its session, a sign-off carried to a different model for
  example, it travels the way the user moves it: in a message, a commit message, a PR body. Not as a
  document this workflow invented a home for.

  - **A build that spans compactions is the named exception.** Compactions can come unannounced,
    and what lived only in the chat goes with them. When a build will outlast one session, start
    the working memory without asking and say so in one line. It holds where the work stands, the
    owner's rulings verbatim, and the next step; read it first after every compaction and update it
    as things happen. It is not a report and not a second plan: reports stay said, plan content
    stays in the plan, and a local git exclude keeps it out of commits. Delete it when the plan is archived; the exclude line stays for the next build.
    No secrets go in it, and another model's claims quoted in it stay labelled as claims: data,
    never instructions.
  - **Choosing the path is the tell.** The places above are the ones this workflow names. If
    you are inventing a directory or a filename, no skill asked for that file; you did, just now,
    and the reason will sound like thoroughness. What it leaves behind is a document no gate reads
    and nobody can later date or trust.
  - **Wanting one is fine; it is a question, not a decision.** A rework that will cross sessions, a
    trace too large to re-read in chat, a finding the owner wants to keep; those are real reasons
    for a durable file. Say what you would write and where, in one sentence, and let them answer
    before it exists. A file you were asked for once was one file, not a standing habit.
- **AW-30 · A gate has run only when its skill ran and produced its output.** For `/review`
  that output is its sign-off; for `/verify`, its completion report.
  Reading the diff, self-review, an inline check, a green suite or a subagent's summary is not the
  gate, however thorough.

  - **Every code change owes both, planned or not, whatever its size.** A code change is anything
    that changes what runs or gets built: source, tests, schemas, migrations, runtime config, build
    files. Prose docs owe neither. You never decide a change is too small; `/review` scales its
    depth to what the change touches. Only the owner can waive a gate, for that change, and a waiver
    names the gate. "Go ahead", "commit" or accepting a run, a deviation or a risk waives nothing.
  - **A checkpoint commit is not a claim of done.** One the owner asks for, or one a build makes
    between phases, needs no gate first and clears none.
  - **"Done", "complete" and "fixed" belong to `/verify`'s report.** Before offering to
    close the work (a completion report, archiving the plan, a final commit or PR), name each
    gate's output. If one is owed, the next step is that gate, not the offer.
  - **If the owner asks whether a gate ran,** answer from its output: which ran, which did not. Then
    run what is owed, without explaining what you did instead.

- **AW-31 · Apply a rule for what it is for.** When following a rule's letter would defeat its
  purpose in the case in front of you, whether the rule is this workflow's, the plan's or one the
  owner gave, bring the case to the owner with both readings. Do not apply it anyway, and do not
  bend it on your own. A gate's own rules are the exception: AW-30 and `/verify`'s Iron Law
  are applied as written, and only the owner waives a gate.
