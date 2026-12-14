# Independent Review

Review the supplied target read-only.

## Correctness

Trace the affected user action or supported system entry to an observable
result. Check the common path first, then relevant failure, recovery, and
existing-data paths. Use the supplied contract for an isolated API or snippet.
Check invalid inputs that reach a supported entry and the rejection behavior
the contract requires.

Check documented claims and branches against the contract, including outcomes
implied by arrows or table entries. Report false claims and material omissions
as correctness findings.

| Evidence and impact | Action |
| --- | --- |
| A supported path violates an established expectation with actionable impact | Report it, including rare failures with serious harm. |
| A plausible failure could change the decision and a material fact is missing | Flag the risk and name the smallest check. |
| No supported entry can trigger the state and the contract requires no handling | Omit it. |
| The issue has negligible impact | Omit it in routine reviews. Include it when requested. |

A complete static trace can establish a defect. Run a focused check through the
supported entry when it would resolve material uncertainty. Label executed
checks and ground reach and frequency claims in evidence.

## Maintainability

- Tie code complexity to a concrete maintenance cost. Check callers and
  constraints before recommending a smaller implementation.
- Flag documentation that adds no reader value. Independently compare prose,
  diagrams, and tables for repeated rules or paths, even when another branch
  is wrong. Keep representations that support distinct reader decisions.
  Report duplication as a separate finding. Cite the overlapping passages or
  branches and name the authoritative source to retain.
- Prefer sentences for simple rules, flowcharts for key branches, and tables
  for multi-condition decisions. Preserve behavior, failure paths, exceptions,
  material rationale, and reader requirements.

## Result

Return only actionable findings and decision-relevant risks or gaps, ordered
by impact. Omit introductions, mode or delegation labels, and closing summaries.
Give category, severity, evidence paths and lines, and the smallest correction.
Connect each defect's reachable trigger, expectation, and consequence, citing
relevant callers or guards. Include checks and evidence limitations that affect
the decision. Recheck affected findings after changes.

If there are neither findings nor material gaps, state only that conclusion
and the paths checked. Omit dismissed issues and minor observations.
