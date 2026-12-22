<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

## Kinds of defect that keep coming back

Mined from reviews of finished builds. A lens is a way of looking; this is what it most often finds. Nobody should wait for review to look. `/write-plan`'s logic pass reads them against the design, `/build-phase`'s self-review keeps a copy of those its other checks do not cover, and `/review` searches the built change for each one in Round 1.

- **Screen truth:** what a screen shows is not what is stored or what would be sent.
- **A bad value:** one malformed or hostile value is accepted, or breaks a whole read rather than failing alone.
- **One value, several shapes:** stored, shown and sent forms disagree, and no document says which is which.
- **Stale edit state:** a refetch overwrites an edit, a second save differs from the first, unsaved edits follow you to another record (the logic lens's *Editing* walks the whole set).
- **A storage contract:** the writer and the reader of a value disagree on what it means.
- **Half a batch:** one failure leaves part of a batch applied, with nothing saying which part.
- **After the commit:** an error once the write has landed, so the user is told it failed, and a retry does it twice.
- **Cleanup:** what a failure, a delete or a retired setting leaves behind.
- **Cost:** one query per row, or a whole set held in memory.
- **A silence filled:** something the plan left open that the build decided without saying.
- **Duplication:** the second way to do a job, or the same logic at several sites.
- **Tests that cannot fail:** the shapes in the proof lens.

## Which gate runs which lens

Each gate is a column. Depth is the gate's, and so is what happens to a finding.

| Lens | `/brainstorm`: on the approaches and the recommendation | `/write-plan`: on the finished plan | `/review`: on the built code |
|---|---|---|---|
| impact | every approach at survey depth; the recommendation in full, in the decision audit | the **impact pass** (structural and functional), then the **consolidation pass** (the trace's third axis and the self-duplication inventory, as a pass of its own under RL-1) | *Consumer authority*, *Coupling through storage, both ends*, and the plan's Impact Analysis block checked against the code |
| removal | what each approach removes and what does that job after; a job with no replacement is a cost in the comparison, and it goes to the owner | the **removal pass** | *Retirement actually happened*, plus the new-path test for each removal |
| logic | every approach through the main case and its edges, enough to rank them; the recommendation in full, especially *values against each other* and *can the mechanism express the rule*, which are cheapest to fix here | the **logic pass** | *Correctness*, walking the built code with concrete values rather than reading it |
| behaviour | what the user sees under each approach; the recommendation's user-facing sentences go into the decision document's **What the User Sees** | the **behaviour pass**, checked against those sentences | the *Behaviour* section: drive the built thing on each surface and compare with the sentences |
| business sense | every approach, and the owner's own steer, read cold | the **business-sense pass** | the *Business Sense* section: the plan does not matter on its own; the built thing has to work the way the business needs. A defect is graded and fixed like any finding; a question goes to the owner and does not hold the gate |
| proof | for each load-bearing claim, what would prove it (BS-9, BS-10) | the **proof pass** | *Tests*, with the mutation checks run |
| coherence | the decision document once written, before `/write-plan`: Decision against Consequences, the scenario table and What the User Sees | the **coherence pass** | not run on code; *Codebase Consistency* covers the equivalent |
