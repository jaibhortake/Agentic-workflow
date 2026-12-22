<!-- Full detail for this skill. ../SKILL.md is binding where the two differ (S/M/L sizing, rigor, docs/plans/active/, docs/decisions/, terse). -->

**This gate has one in front of it (AW-30).** If anything changed that runs or gets built, `/review`
must have signed off on it, in its own output: reading the diff or an inline check is not that gate.
If it has not, and the owner has not waived it by name for this change, it comes first. Every such
change owes it, whatever its size. "Go ahead", "commit" or accepting a test run waives nothing. A
sign-off carried past a compaction in the resume brief counts for the code it read; that review is not owed
again, code changed since the sign-off still owes one, and so does a brief that cannot say what changed. Check
the list against `git status` and `git diff` from the commit the brief names: a file there that is neither in
the change the review read nor in the list owes the review too. This gate still takes its own run.

## The Gate Function

```
BEFORE claiming any status or expressing satisfaction:

1. IDENTIFY  What proves this claim? (command, checklist, document comparison)
2. RUN       Execute it fully, fresh, now
3. READ      Full output, exit code, counts, both sides of every comparison
4. VERIFY    Does the evidence confirm the claim?
             If NO:  state the actual status, with the evidence
             If YES: state the claim, with the evidence
5. ONLY THEN make the claim

Skip any step and you are not verifying, you are asserting.
```

---
