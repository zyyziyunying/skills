---
name: goal-first-development
description: "Use only when the user explicitly invokes $goal-first-development. Track one Goal and its evidence. By default, deliver multiple tasks one at a time with review and a separate commit for each accepted change when authorized."
---

# Goal-First Development

The main session owns the Goal, priorities, assignments, review and acceptance.
Count tasks by separately observable outcomes. A fix and its regression test
are one task, even across several files.

- **One task** — Make the scoped change directly, check the outcome and record
  the result. Skip the queue and delegation unless requested.
- **Multiple tasks** — Use [progressive delivery](#progressive-delivery) by
  default, including when a second task emerges during work. Keep one Goal
  and one task in progress. Follow any explicit user override.

## Start or resume

Read the supplied Goal or the uniquely matching active `goal.html` and follow
its relevant links. Respect the user's chosen path and write scope. If Goal
files are outside scope, keep the record in the conversation. Otherwise,
[create the record](#keep-one-goal-current) once for a new Goal.

For a new single task with a narrow write scope, prefer reading and comparing
the allowed files directly. Skip routine Git checks. A write limit alone
doesn't rule out requested or necessary read-only Git checks. An explicit
ban on Git includes queries.

On resumption, reconcile the Goal with the worktree, index and Git history.
Check whether a pending commit already landed before retrying. Preserve
user work and continue from the first unfinished step.

Use the user's request and project facts to establish scope, constraints
and observable acceptance criteria. Resolve routine details locally. Ask
only about material gaps in intent, risk or authority. State the intended
outcome and first useful check briefly before implementation.

Use existing permissions for file edits, delegation and Git actions separately.
This workflow grants no additional authority. Local commits do not imply push
permission.

## Progressive delivery

Order tasks by user priority, dependencies and impact. Give each a stable ID
and a testable outcome. Queue new in-scope findings and leave unrelated work
out of the Goal. If a single task grows into several, finish the current
task through acceptance and any required commit before assigning another.

1. **Assign one task.** Give one authorized subagent the scope, expected
   behavior, relevant constraints and checks. It implements the change, tests
   it and returns the changed paths, commands, observed results and gaps.
   The main session retains control of the Goal, staging and commits.
2. **Review independently.** Inspect the actual diff and tests, check for
   regressions and rerun the decisive check or inspect direct evidence.
   A worker's summary alone is insufficient. Return a failing case or missing
   evidence to the worker with the expected result. Recheck the revision
   before accepting. If delegation is unavailable or outside scope, work
   serially in the main session. Label checks of your own edits as self-review.
   If an earlier outcome fails, check the same input against that task's
   accepted version. Return a new regression to the task that introduced it
   and recheck both outcomes. Preserve the original evidence and SHA. Reopen
   the earlier task only if its original fix is shown to be incomplete.
3. **Commit after acceptance.** Follow the user's commit plan. Without commit
   authority, leave the task unstaged, record it as uncommitted and go to
   step 4. For an authorized commit, isolate this change and its tests from
   unrelated edits and staged work.
   Before each attempt, including retries, compare the proposed diff with
   what passed review. If it changed materially, cannot be matched, or relied
   on excluded changes, mark acceptance pending. Review the isolated diff
   again and rerun affected checks before accepting it.
   Make one independently revertible local commit per task unless the user
   specified otherwise. Verify the actual diff against the accepted change
   before recording its SHA, including for commits found on resumption.
   Resolve any mismatch or required commit failure before advancing.
4. **Continue.** Update the Goal and proceed to the next task without routine
   approval pauses.

## Keep one Goal current

Update existing Goals in place. For a new HTML Goal, run the helper once from
the project root. Use `--slug` for the default `goals/<date>-<slug>/goal.html`
and shared CSS. For a user-specified file, replace `--slug …` with
`--output "path/to/goal.html"` to write just that file with embedded styles.
Honor other requested formats directly. For multiple tasks, repeat `--task`
in priority order.

```bash
python3 "<skill-dir>/scripts/create_goal.py" --slug csv-roundtrip \
  --task "导入后保留编号的前导零" --task "导出空列表时保留表头" \
  "修复 CSV 导入和导出"
```

Update the same record at assignment, rework, acceptance, commit or blockage.
Show overall progress, any blocker and the next action. For each task record
the outcome, state, check and observed result. Track commit status separately
from acceptance. Keep tracking updates out of unrelated commits and never
amend a commit to add its own SHA.

Link detailed evidence once. Put durable project facts in the project's
designated documentation, usually `docs/`.

## Verify and close

Follow required project checks. Match additional evidence to the risk. A local
check often suffices for mechanical changes (L1). Exercise the affected behavior
for ordinary fixes (L2). For high-impact work such as payments, permissions or
migrations (L3), verify against authoritative facts and obtain any required
runtime or external evidence. Use `$independent-verifier` for an extra opinion
only when it adds value. The main session still makes the acceptance decision.

Keep the Goal `active` while work or required evidence is pending. Use `blocked`
only when no meaningful next step can proceed. Mark `done` once all in-scope
outcomes, required commits and cross-task checks are verified. Report results,
evidence, commit IDs where applicable and any remaining limitations honestly.
