# Flutter Widget-Test Recipes

Load this reference only when the selected interaction needs it.

## Pump and Interact Deliberately

- Static render: `pumpWidget`, then assert.
- One synchronous state change: trigger it, then use `pump()`.
- Text input: `enterText`, trigger the action that consumes it, then pump.
- A long list: use `scrollUntilVisible` with the intended scrollable before
  interacting with the item.
- For a finite animation, pump the frames it needs. Use `pumpAndSettle()` when
  all scheduled animations are finite and their exact frame timing is irrelevant.
- For async UI, complete the fake's `Future` or emit the stream event, then pump
  to render the result. For timers or debounces, use `pump(duration)` to advance
  the test clock by the intended delay. `pumpAndSettle()` waits for frames to
  stop, so it can return before an idle timer fires or time out while a loading
  spinner keeps scheduling frames.

```dart
testWidgets('shows data when the pending request completes', (tester) async {
  final response = Completer<String>(); // From dart:async.
  await tester.pumpWidget(
    MaterialApp(
      home: FutureBuilder<String>(
        future: response.future,
        builder: (context, snapshot) => Text(snapshot.data ?? 'Loading'),
      ),
    ),
  );
  expect(find.text('Loading'), findsOneWidget);

  response.complete('Ready');
  await tester.pump();
  expect(find.text('Ready'), findsOneWidget);
});
```

## Compact Interaction Example

```dart
testWidgets('adds then removes a todo', (tester) async {
  await tester.pumpWidget(const TodoList());
  expect(find.byType(ListTile), findsNothing);

  await tester.enterText(find.byType(TextField), 'Buy groceries');
  await tester.tap(find.byType(FloatingActionButton));
  await tester.pump();
  expect(find.text('Buy groceries'), findsOneWidget);

  await tester.drag(find.byType(Dismissible), const Offset(500, 0));
  await tester.pumpAndSettle();
  expect(find.text('Buy groceries'), findsNothing);
});
```

Use a key, semantic label, or callback seam when visible text is not a stable
public contract. The test target should remain the observable behavior, not the
particular internal widget tree.
