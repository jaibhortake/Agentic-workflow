---
name: close-feature
description: Close a finished feature after /verify reports COMPLETE - write its feature record, bring the project docs up to date, archive the plan and refresh the roadmap and blast-radius index. Not a review; it never changes code.
---

# Close a feature

Runs once, after `/verify` reports COMPLETE. It leaves the project so the next person, or the next session, can see what this feature touched without reading its code. **It changes documents only.** If you find something wrong in the code, stop: the work goes back through `/review` and `/verify`.

**Not for work without a plan** (S tasks, bug fixes): those end at `/verify`.

1. **Draft the feature record:** `sdlc.py draft` (see "Project state" in `/workflow`) creates `docs/features/FEAT-NNN-<name>.md` with every changed file from the real diff, and marks the ones the plan never named.
2. **Fill it from the diff and the plan, not from memory.**
   - One bullet per item, `` `identifier` - note``, using the name someone would search for: a route, a table, an event, a setting. The index is built from these.
   - **Not in the plan:** why each of those files had to change. A reason that amounts to a design change nobody logged is undocumented drift: stop and take it to the owner (AW-21).
   - **Dependents checked:** what calls or relies on what changed, and how each was shown to still work. Start from the plan's impact pass and check it against the final diff. "Looked fine" is not a check.
   - **Regression risk areas:** what to re-test when someone touches this next.
   - An empty section says `none - <reason>`.
3. **Update the project docs that this feature made untrue,** and only those: `docs/project/architecture.md`, `techstack.md`, `docs/project/api/`, the README's commands, and `CLAUDE.md` if a command, folder or gotcha changed (keep it under about 60 lines; never shorten the user's text without their yes). Check each against the code as it is.
4. **Close:** `sdlc.py close`. It refuses while a phase, a gate or a part of the record is missing, and says which. Fix what it names; never work around it. It moves the plan to `docs/plans/done/`, marks the roadmap row DONE and rebuilds `docs/blast-radius-index.md`.
5. **Clean up:** delete `WORKING-MEMORY.md`, and `docs/handoff.md` if it was about this feature.
6. **Offer `/learn`** in one line if there was a halt, a recurring finding or a repeated correction.

Then `/security-check` and `/pr`. When `useGithubIssues` is on, the pull request closes the issue, not this skill.

**No `.ai-sdlc/sdlc.py` in the project** (skills installed alone): move the plan with plain `mv docs/plans/active/<plan> docs/plans/done/`, do steps 3, 5 and 6, and write a record only if `docs/features/` already exists.
