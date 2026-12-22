<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

## Integration with Your Agent's Config

For best results, list the workflow skills in your project's config file (`CLAUDE.md`, `.cursorrules`, `GEMINI.md`, or `.github/copilot-instructions.md`) so they are loaded automatically:

```markdown
## Workflow Skills
- `workflow`; orchestrates the structured development lifecycle
- `/workflow-config`: set this project's settings in `.claude/workflow.json` (TDD/BDD, terse output style, question style, GitHub issues, outside reviewers)
- `/brainstorm`; explore problem space, challenge the design, produce decision documents
- `/ask-owner`: puts the decisions that are yours to you, in short numbered rounds with recommendations; runs in brainstorm and planning, usable any time
- `/decision-summary` : plain-words summary of what has been decided so far; any time, changes nothing
- `/write-plan`; write phased plans to docs/plans/new/
- `/build-phase`; execute plan phases with test + self-review; produces a build completion report (no review/handoff)
- `/build-model`; dedicated build-model workflow: build-phase → review → build-handoff → stop (alternative entry point to this workflow, for a smaller/faster build session)
- `/review`; independent third-person code review (after all build phases)
- `/build-handoff`: emit the fixed Build Handoff Summary artifact after review passes, in a `/build-model` session
- `/verify`; the final gate: fresh suite, requirements tick-off, drift audit
- `/compact-brief` : a one-line compact command and a resume brief to paste after it; suggested at the compact slots, usable any time
- `/test-driven-development`; RED-GREEN-REFACTOR, test first always (from superpowers)
- `/debug`: 4-phase root cause investigation (from superpowers)
- `/triage`: recommend next task minimizing context thrash
```

Five more are references rather than steps, and are loaded by the skills that need them rather
than invoked: `test-scope` (how wide a test run must be at each gate), `existing-mechanisms` (the
eight questions about what the codebase already does), `review-lenses` (the perspectives brainstorm,
plan review and code review look through, one question each, and the outside-review brief), and
`knowledge-graph` (what a graphify answer is worth, loaded only when graphify is actually installed), and
`workflow-config` (how a skill reads `.claude/workflow.json`: its keys, their defaults, and what to do about a bad entry). They do not belong in the list above.
The `drive-*` skills (`drive-common`, `drive-codex`, `drive-agy`, `drive-cursor`, `drive-claude`) are references
too: `drive-common` holds what any headless model needs, and the others one CLI each. Load the one for the CLI the owner hands work to.
They stay out of the list as well.
