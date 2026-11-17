---
name: session-work-report
description: "Summarize substantial work from the current conversation into a concise, evidence-backed status report or handoff. Use when the user asks for a session recap, progress briefing, completion report, retrospective, or a visual summary of several workstreams; do not activate for an ordinary short final response."
---

# Session Work Report

## Outcome

Turn a long or multi-part conversation into a report that lets the reader quickly
understand the result, evidence, impact, and remaining work. Report in the
user's language unless they request another language.

By default, answer in the conversation. Do not create a document, publish a
page, send a message, or mutate project state unless the user explicitly asks.

## Establish The Record

Reconstruct the report from the current conversation, available conversation
summary, tool results, and relevant workspace artifacts. Inspect current files
or version-control state only when it resolves a material ambiguity; do not
repeat expensive work merely to produce the report.

Identify:

- the user's goal and the outcome reached;
- completed work, decisions, and meaningful changes;
- validation or other evidence actually observed;
- blockers, partial results, deferred work, and the most useful next action;
- artifacts or entry points the user is likely to open next.

Separate these states explicitly when they differ: **completed and verified**,
**completed but not verified**, **attempted or partial**, **not started**, and
**blocked**. Preserve exact commands, counts, paths, and test results only when
they are supported by the record. Do not turn a plan, intermediate update, or
tool start into a completed result.

If earlier context was compacted or unavailable, report from the available
record and disclose any material coverage limit instead of implying a complete
transcript audit. Distinguish changes made during the session from unrelated or
pre-existing workspace changes when that distinction matters.

## Shape The Report

Lead with the outcome. Start with the status table when it already gives the
outcome.

- For a small recap, give the outcome, evidence, and any remaining action.
- For comparable workstreams, use one table row per workstream with its status,
  evidence, and any blocker or next action. Tables also suit exact comparisons,
  such as ownership or before-and-after values.
- For a handoff, emphasize current state, decisions and rationale, artifact
  locations, reproducible evidence, unresolved risk, and the next executable
  step.
- For an executive audience, focus on outcome, impact, risk, and decisions.

Include chronology only when it explains the outcome or a failure. Link local
artifacts with absolute clickable paths when supported. Omit empty sections,
activity logs with no reader value, and generic offers.

## Show Relationships

State simple rules in short sentences. Use a decision table when readers need to
look up outcomes by multiple conditions.

Put a compact diagram near the result when readers need to follow process logic,
even for one fix. Use prose or a list for a flat or trivial recap. Honor requests
for text only.

| Relationship | Mermaid diagram |
| --- | --- |
| Branches, retries, dependencies, or downstream effects | `flowchart` with the trigger, labeled conditions, and relevant success, fallback, and stop outcomes |
| Component interactions or event order | `sequenceDiagram` with unambiguous participant names |
| State changes | `stateDiagram-v2` with the meaningful transitions |

Use fenced `mermaid` blocks with short labels and roughly 4–10 nodes. Keep
evidence, scope limits, and artifact links outside the diagram. Use the record
for relationships, label proposed or unverified paths, and state material gaps.

## Evidence Integrity

- Attribute evidence to its source: tests, static analysis, runtime observation,
  diff inspection, external system, or user confirmation.
- State the scope of a check; a targeted test does not prove the whole system.
- Report failures and skipped checks close to the affected claim.
- Do not claim deployment, publication, delivery, external state, or complete
  process cleanup without direct evidence.
- Mention a breaking change prominently with affected API or behavior, callers,
  migration path, and documentation or tests that must stay synchronized.

## Final Check

- Confirm the outcome, material changes, supporting evidence, and open work.
- Check that readers can follow key paths in the diagram and look up outcomes
  in the decision table where applicable.
- Remove prose that repeats any diagram or table, including the opening recap.
- Remove unsupported certainty and decorative detail.
