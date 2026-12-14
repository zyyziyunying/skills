---
name: flutter-add-widget-test
description: "Write Flutter widget tests with WidgetTester to verify rendering, loading states, taps, scrolling, text input and navigation in a component test harness."
---
# Flutter Widget Tests

## Scope and Setup

- Place tests under `test/` and name them `*_test.dart`.
- For read-only requests, return a test design or findings without editing.
  For tests-only work, limit edits to authorized test paths. Keep a justified
  failing regression and report the implementation defect and failing command.
- Use the package's existing `flutter_test` setup. If absent, add the dependency
  only when dependency edits are in scope. Otherwise report the missing prerequisite.

## Command Boundary

Use targeted `flutter test test/...` and relevant analysis checks. Derive any
additional validation and execution constraints from the applicable project
instructions and user request. Continue already authorized steps without repeat
approval; do not expand widget-test work into unrelated release or external-state
operations.

## Test Oracle

Define assertions from the active goal, project fact sources, accessibility
requirements, and public widget contract before relying on the current widget
tree.

- Prefer observable content, state, navigation, focus, semantics, and
  interaction outcomes over private structure.
- Assert widget types, counts, keys, or callbacks only when they are stable
  contracts or required seams.
- Do not replace an expected result with current output merely to make a test
  pass.
- For a confirmed bug, model the pre-fix failure; show fail-before-fix and
  pass-after-fix only when a safe isolated baseline exists.

Developer-authored widget tests are implementation evidence, not the sole
acceptance evidence when an active workflow needs independent validation.

## Workflow

1. Bound one behavior and identify its authoritative expectation.
2. Build the widget with the inherited app context it actually needs, such as
   `MaterialApp`, localization, theme, or providers.
3. Locate stable public elements and assert the initial state.
4. Perform the user action, control any pending async result or test-clock
   delay, then pump the frames needed for its update.
5. Assert the observable post-action result and relevant semantics or
   navigation outcome.
6. Run the narrowest relevant `flutter test test/...` command.
7. Classify a failure before editing: implementation failure, assertion/source
   conflict, specification ambiguity, or invalid harness/fixture.
8. Fix the responsible layer within the authorized edit scope.
   Change an assertion only when an authoritative
   source proves it is wrong. If the expected behavior remains ambiguous, stop
   and raise the product or specification question; do not guess or weaken the
   assertion. Otherwise re-run and report the command, outcome, and any unproven
   pre-fix behavior.

## Conditional Recipes

Read [widget-test-recipes.md](references/widget-test-recipes.md) only for text
input, scrolling, asynchronous or animated UI, or a compact worked example.
