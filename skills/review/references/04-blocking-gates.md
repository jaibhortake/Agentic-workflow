<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->
## Blocking Gates

Three things block sign-off no matter how good the code looks. Check them explicitly and by name; do not let them dissolve into the checklist.

**Gate 1; Every material value path has a no-mock proof.**
Green tests do not prove a feature works; tests that mock the load-bearing seam prove only that the mock was called. A feature usually has *several* independent paths (`screen → request → route → store → back to the screen`, `request → route → repo → response`, `worker → derived store → completion record`, `mutation → background job → updated read`, `migration → upgraded deployed DB`). Name every one. For each, require a test crossing the real seam or evidenced manual verification (screenshot, captured log line, curl transcript). A path with neither is **CRITICAL**: it is unverified, whatever the unit tests say. Assertions must target the **leaf**: proving an intermediate holder received a dependency is insufficient; assert the actual consumer that uses it.

**Gate 2; Nothing rests on an unproven criterion.**
Any concern, in a handoff or a build report, of the form "not integration-tested" / "manual E2E not executed" / "live X not verified" is blocking. It cannot be dismissed by reading code or running mocked tests; clear it by exercising the real seam, or by explicit written risk acceptance from the human (under `/build-model`, see below Gate 3).

**Gate 3: Zero open findings, and every ledger row settled, at exit** (see Gate Check). The coverage rows and each outside reader's not-covered items are ledger rows like the rest; the list is closed, and the review ends only when each has its disposition.

**Under `/build-model`, where no human is present,** a criterion the plan marks manual, with WP-5's recorded check, that this session cannot perform does not hold the sign-off under any of these gates. Its ledger disposition is "carried to the handoff's Unproven Criteria", which the main model's review then holds. A path the plan gives no proof at all stays **CRITICAL**. A coverage row this session cannot perform is carried only on those same terms; any other stays open as a finding.

**Work with the test infrastructure that exists.** These gates demand proof, not a particular harness. Verify each harness, fixture, and command actually exists here before citing it as evidence or demanding it in a finding. Do **not** stand up an unrelated browser/E2E framework to satisfy this skill; introducing a test stack the project never chose is a bigger change than the feature, and not a reviewer's call. Where no suitable harness exists, take the strongest real automated seam plus the plan's bounded manual evidence, and record in the summary which harness was absent and how you confirmed that. "No harness exists" explains why proof is manual; it never excuses proof being absent.

---
