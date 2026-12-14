---
name: independent-verifier
description: "Review code and artifacts for correctness, overengineering, and documentation redundancy; triage bug validity; or design and verify behavior-focused tests. Use for scoped reviews or delegated verification checkpoints."
---

# Independent Verifier

## Mode

Choose one mode for the current decision and read its reference. Add a second
mode only when a distinct question depends on the first result.

- [Review](references/review.md) checks real user and system workflows, code
  complexity, and documentation.
- [Bug value](references/bug-value.md) assesses a reported defect and whether to
  fix it. Load the [severity rubric](references/severity-rubric.md) for P labels.
- [Test design](references/test-design.md) derives a behavior-focused charter
  before implementation.
- [Test verification](references/test-verification.md) inspects or runs tests
  after implementation.

## Scope

Use the supplied target. A request to review current changes covers staged,
unstaged, and untracked changes. If the target is implicit, use session changes
that can be isolated from earlier work. Ask only when ambiguity materially
affects scope, authority, cost, timing, or the decision.

Review and bug value are read-only. Test modes may edit only explicitly
authorized test, fixture, and test-support paths. Base expectations and
assertions on authoritative facts.

## Independence

Use a fresh subagent when a second opinion adds value and delegation is available.
Disable inherited conversation context with `fork_turns: "none"`,
`fork_context: false`, or the documented equivalent. Resolve the reference
relative to the loaded `SKILL.md`. When drafting or sending a delegation prompt,
copy the exact absolute path used to read the reference and verify it exists.
Include neutral artifacts, fact sources, scope, and permissions. The delegated
verifier reads the reference and runs the mode directly.

For small tasks or when isolation is unavailable, verify directly.

## Handoff

For Review, use only the [Review result format](references/review.md#result).

In other modes, report the mode, whether verification was direct or delegated,
evidence, and material gaps. Complete the current checkpoint and name the next
one when needed. Attribute delegated findings and distinguish any owner
disagreement.

The owner controls implementation, goal changes, and closure.
