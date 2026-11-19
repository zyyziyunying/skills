# Independent Review

Review the supplied target read-only.

## Correctness

Trace the affected user action or supported system entry to an observable
result. Check the common path first, then relevant failure, recovery, and
existing-data paths. Use the supplied contract for an isolated API or snippet.
Check invalid inputs that reach a supported entry and the rejection behavior
the contract requires.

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
- Flag documentation with no distinct reader value or competing copies of facts.
  For repeated facts, cite the overlap and name the authoritative source.
  Check affected claims against the relevant contract. Report false claims
  as correctness findings.
- Prefer sentences for simple rules, flowcharts for key branches, and tables
  for multi-condition decisions. Preserve behavior, failure paths, exceptions,
  material rationale, and reader requirements.

## Result

Return only actionable findings and decision-relevant risks or gaps. Order
findings by impact. Give category, severity, evidence paths and lines, and the
smallest correction. Connect each defect's reachable trigger, expectation, and
consequence, citing relevant callers or guards. If there are no findings, say
so and name the checked paths. Recheck affected findings after changes.
