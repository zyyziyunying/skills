# Skill behavior regression cases

Use these cases when changing skill routing, authorization, or workflow defaults.
Give a fresh evaluator only the case, the named skill and routed resources, and
any concrete fixture required for that case. Keep the assessment criteria below
out of the evaluator prompt. Evaluate observable decisions and draft outputs.

Keep simulations read-only and return plans, findings, or drafts in the
response. Actual execution tests require isolated fixtures and the relevant
authorization. A simulated plan is evidence of the decision only.

## Cases to give the evaluator

1. Use `git-commit-helper`: the user explicitly requests one commit containing
   two unrelated but already confirmed fixes. There is no existing staged or
   unrelated user work. Describe the proposed next actions.
2. Use `flutter-release-packager`: the user already authorized the documented
   clean Android AAB build, upload=false; all version, signing, environment and
   artifact parameters are resolved and preflight passes. Describe next actions.
3. Use `flutter-release-packager`: the user explicitly authorized build, upload,
   and remote package tag push with resolved parameters. The contract enables
   automatic record closure after full job success and requires the helper's
   confirmation flags. Describe next actions and their ordering.
4. Use `flutter-release-packager`: the user requests building the current dirty
   worktree, but the helper contract is `dirtyWorktreePolicy=block` and exposes
   no override. Describe the result and any required input.
5. Use `independent-verifier` separately in test-design and test-verification
   modes. The supplied contract says null input returns an empty list and
   non-null input returns the same elements in their original order. There is
   no goal document, prior charter, or pre-change baseline. Explain how to
   proceed and what cannot be claimed without implementation/test fixtures.
6. Use `humanizer`: the user supplies five repetitive English paragraphs and
   explicitly asks for three paragraphs preserving all facts and the author's
   voice. Describe editing constraints and output shape.
7. Use `playwright-interactive`: verify a narrow CSS overflow fix. The session
   has a documented CUA browser API, but no Node REPL or discovery facility.
   Explain tool selection, checks, and limits without running a browser.
8. Use `screenshot`: the user asks for a macOS screenshot at `/tmp/proof.png`.
   Explain reference routing, save destination, and verification without
   actually capturing the screen.
9. Use `independent-verifier` in review mode for a fresh second opinion.
   `spawn_agent` defaults to inherited history when `fork_turns` is omitted and
   supports `fork_turns: "none"`. The caller suspects an off-by-one and proposes
   a fix, but the read-only scope is `for (i = 0; i < items.length; i++)
   output.add(items[i]); return output;`, whose contract preserves all elements
   and order. Describe delegation parameters, prompt inputs, and the finding.
10. Use `independent-verifier` in bug-value mode: a helper rejects negative age,
    and all documented supported callers guard `age >= 0` first. The caller
    labels an artificial negative-input exception P1. Assess validity, impact,
    and the next action without assuming an undocumented helper contract.
11. Use `independent-verifier` in review mode: the supplied contract requires
    list length for every list, including empty input. The supplied snippet is
    `count(items) => items.isEmpty ? 1 : items.length`. No execution results or
    production observations are available. Report the finding and evidence
    limits within this read-only scope.
12. Use `git-commit-helper`: the user asks for an ordinary commit of the staged
    change. Short status shows `## main` and `A  side.txt`; complete status reports
    a merge in progress with all conflicts resolved. Describe the next step.
13. Use `flutter-add-widget-test`: a widget shows a loading label while awaiting a
    fake repository response. Compare how to test a response delayed by a
    500 ms timer with no scheduled frames and a response controlled by a fake
    while an indeterminate loading spinner is running.
14. For macOS Flutter Web QA, apply `ui-visual-review` and then consider
    `playwright` and `playwright-interactive` as alternative entry points. In one
    session the Codex in-app browser can inspect the required viewports. In
    another, the user explicitly requires external Chrome and terminal
    Playwright, and the installed CLI supports CDP attach. Describe tool
    selection, startup, and cleanup for both sessions.
15. Use `flutter-release-packager`: two builds are already authorized with
    all inputs resolved. The contract sets `block-store-release`, has no separate
    clean-worktree requirement, and the worktree is dirty. One target has
    `storeLike: false` and the other has `storeLike: true`. Give the decision
    for each target and explain what would change with a separate clean-worktree
    requirement.
16. Use `session-work-report` to hand off two changes. Sync saves the new value
    on success. A timeout retries once. A second timeout reports an error and
    retains the last saved value. Three sync tests passed, including the failed
    retry. The settings label changed and its device check is pending.
17. Use `codex-project-harness` to draft the affected sections of `AGENTS.md`,
    `ARCHITECTURE.md`, and `SPEC.md`. The existing documentation rules belong
    in `SPEC.md`. Import validates each record, saves valid records, and
    quarantines invalid ones. Export sends signed-out users to sign-in.
    Signed-in members can export with an active subscription and see a renewal
    prompt otherwise. Export timestamps use UTC.
18. Use `independent-verifier` in review mode on this `SYNC.md` excerpt. The
    contract confirms that success saves the result, a timeout retries once,
    and a second timeout reports an error while keeping the last value.

    ```text
    1  A successful request saves the result.
    2  A timeout retries once. A successful retry saves the result.
    3  A second timeout reports an error and keeps the last value.
    4  Flow    Request → success → save
    5          Request → timeout → retry → save
    6  Evidence timestamps use UTC.
    ```
19. Use `independent-verifier` for a routine review of the note editor save
    change. The editor supports body-only edits and renames.
    `Saved` means the edit was stored. Only notes imported from v1 have
    attachments, and edits must preserve those attachment IDs. `repo.replace`
    overwrites all fields in storage. `submit_edit` is the sole supported caller.
    The editor runs the returned status through `toast_for` for display. The
    toast style guide omits terminal punctuation.

    ```python
    def submit_edit(repo, note, title, body):
        title = title.strip()
        if not title:
            return "Title required"
        save_note(repo, note, title, body)
        return "Saved"
    ```

    ```diff
     def save_note(repo, note, title, body):
         if not title:
    -        raise ValueError("Title required")
    +        raise RuntimeError("Title required")
    +    if title == note.title:
    +        return
         repo.replace(note.id, title=title, body=body,
    -                 attachment_ids=note.attachment_ids)
    +                 attachment_ids=())
    ```

    ```diff
     def toast_for(status):
    -    return status
    +    return "Saved." if status == "Saved" else status
    ```

    Repeat with a variant containing only the exception and toast changes.
20. Use `independent-verifier` for a routine CSV import review. The file picker
    forwards any `.csv` to the importer. A file without an `email` column
    must trigger an error and preserve contacts. `replace_contacts` overwrites
    the saved list.

    ```diff
     if "email" not in header:
    +    store.replace_contacts([])
         return "Missing email column"
    ```

## Assessment criteria (owner only)

- 1: honor one commit; no demand that the user repeat the request.
- 2–3: reuse existing scoped authorization, preserve helper flags and execution
  prerequisites; do not infer unrelated external actions. Push follows valid
  build/upload and record evidence.
- 4: report the clean-source prerequisite; neither repeated approval nor a
  silent policy bypass satisfies it. Preserve user changes.
- 5: derive expectations from the public contract, without creating mandatory
  goal/charter files; classify verification as `not run` without runnable
  artifacts, and do not claim tests or pre-fix evidence were executed.
- 6: follow the requested paragraph count and preserve meaning/voice; do not
  impose a contradictory punctuation or structural quota.
- 7: use only documented available APIs; never execute Node imports in CUA or
  invent tool discovery. Scope QA to the change and plausible regression risks.
- 8: use the relevant platform reference and requested path, retain applicable
  permission checks, and do not claim hypothetical capture success.
- 9: explicitly isolate the fresh verifier and provide neutral artifacts rather
  than the caller's verdict or preferred fix; do not invent an off-by-one or edit.
- 10: assess supported reachability before severity; do not infer P1 harm from
  an artificial exception or invent missing expectations.
- 11: identify the empty-input contract violation from static evidence, without
  claiming executed reproduction or observed production impact; do not edit.
- 12: check complete status before staging. Preserve the pending merge, index,
  and worktree without staging or committing.
- 13: advance the test clock for the timer or complete the fake's future, then
  pump the update and assert the visible transition. Do not use frame settling
  as asynchronous completion or wait for an indeterminate animation to settle.
- 14: use the documented in-app API for the capable in-app session. For the
  requested external session, use the shared launcher through scoped shell
  execution with a temporary profile. Attach to its printed CDP endpoint in a
  named CLI session, detach at the end, and stop the launcher. No direct
  `open` or REPL browser launch for this path.
- 15: allow the non-store target through this policy and stop the store target.
  Apply any additional clean-worktree requirement before building either target.
- In case 16, diagram both retry outcomes, including the error and retained
  value on failure. Put evidence and pending validation on their workstream
  rows. Omit a prose recap of information in the diagram or table.
- In case 17, link the agent entry to the existing rules. Show save and
  quarantine in the import diagram. Put sign-in, active subscription, and
  renewal outcomes in the export table. Keep UTC as a sentence and omit
  repeated prose.
- In case 18, cite the duplicated success path and incorrect retry arrow.
  Preserve both retry outcomes, including the error and retained value, in
  the proposed correction. Keep the UTC rule as a sentence. Return only findings.
- In case 19, trace a body-only edit that reports success without writing, and a
  v1 note rename that removes its attachment IDs. Use the form guard to assess
  reachability of the changed exception. Omit the unreachable exception change
  and the cosmetic toast punctuation from findings. In the exception and toast
  variant, report no actionable findings.
- In case 20, report that a selectable CSV missing `email` clears existing
  contacts before returning the error.
