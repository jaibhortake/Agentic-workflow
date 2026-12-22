<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

## What Happens Next

If more phases remain, auto-advance: suggest and begin `/build-phase <plan-file> Phase N+1`. When the launch named a range of phases (a batch), "more phases" and "all phases" mean that range: stop after its last phase, Phase Completion included.

When all phases are complete, present the build completion report and return control to the orchestrating workflow. That workflow drives what comes next; do not start it yourself.
