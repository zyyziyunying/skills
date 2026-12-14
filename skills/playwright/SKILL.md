---
name: "playwright"
description: "Use when the task requires automating a real browser from the terminal (navigation, form filling, snapshots, screenshots, data extraction, UI-flow debugging) via `playwright-cli` or the bundled wrapper script."
---


# Playwright CLI

For macOS Web and Flutter Web tasks, start with [browser runtime](references/browser-runtime.md) to choose between the Codex in-app browser and an external CDP session.

When the task calls for terminal browser automation, use `playwright-cli`, preferably through the bundled wrapper. Create `@playwright/test` files only when the user requests them.

## Runtime and path

Check `command -v npx` before using the wrapper. If missing, inspect available runtimes or a supported browser tool before requiring installation. Use any alternative tool through its own documented API. If no compatible runtime exists, explain the missing Node.js/npm prerequisite; do not prescribe a global CLI install as necessary.

Replace `<playwright-dir>` with the directory containing this loaded SKILL.md.
Use that installation for both the wrapper and the launcher.

```bash
export PWCLI="<playwright-dir>/scripts/playwright_cli.sh"
"$PWCLI" --help
```

The wrapper uses `npx --yes --package @playwright/cli playwright-cli`; its first use may download a package and write to npm's cache. Respect task authorization and network permissions. A global installation is optional; reuse it if the repository already standardizes on one.

## Interaction loop

Use the same named session for each command. On platforms where the CLI owns
browser startup, use `open` to create the session before navigating.

```bash
# Use the name chosen when attaching or opening the session.
"$PWCLI" --session=web-qa goto https://example.com
"$PWCLI" --session=web-qa snapshot
# Replace e3 with an element ref observed in that snapshot.
"$PWCLI" --session=web-qa click e3
"$PWCLI" --session=web-qa snapshot
```

Always obtain a snapshot before using element refs. Snapshot again after navigation, tab switches, menus/modals, significant DOM changes, or a stale-ref failure. Never invent live refs. For commands described but not executed, placeholders such as `eX` should be explicitly identified.

Prefer explicit commands over `eval`/`run-code`; do not bypass snapshot ref requirements with code. Use `--headed` when visual inspection helps. Scope checks and artifacts to the requested flow and relevant risks. Store repo artifacts under `output/playwright/` unless the user or project specifies another location.

## References and lifecycle

- Read [CLI reference](references/cli.md) for exact command syntax, options, tabs, and artifact commands beyond the basic loop.
- Read [workflow reference](references/workflows.md) for forms, extraction, traces, configuration, named sessions, or troubleshooting. Choose only the relevant workflow and re-snapshot points.
- For macOS CDP sessions, follow the runtime reference's cleanup steps. Use the CLI's `close` for sessions it launched. Apply command timeouts and a wall-clock watchdog where a command may hang; confirm process exit after interruption or cleanup. Do not close unrelated user sessions.
