<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

## Refreshing it

Your calling skill has the detect-and-refresh block. Three things it does not say:

- **Once per gate, at its start.** It is an incremental update, not a rebuild. Re-running it
  between approaches costs time and returns nothing new, but a gate that runs after code was written
  refreshes first (`/existing-mechanisms`, *Every later gate refreshes*).
- **If `graphify-out/` exists but this session never refreshed it, refresh before the first query.**
  An index from a previous session is stale in the direction that matters: it still contains what
  was deleted.
- **`graphify-out/` is a build artifact.** If the repo does not already ignore it, say so once. Do
  not commit it.
