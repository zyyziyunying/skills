# macOS browser runtime

Use the available browser tool when it fits the task and the user's browser
preference. For external Chrome on macOS, separate browser startup from the
restricted Node runtime. Direct Chrome launches can abort in macOS application
registration before a Web page loads; Chrome's `--no-sandbox` flag does not
remove the caller's OS sandbox.

## Start once, connect and reuse

Use the personal launcher from any project directory:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/playwright/scripts/start_web_test_browser.py"
```

Run that exact command in an ordinary terminal, or through a Codex shell tool
with scoped approved execution (`sandbox_permissions: require_escalated`). The
launcher deliberately refuses a known restricted macOS caller before starting
Chrome. It also checks loopback listening. These checks do not grant permissions
or change any global sandbox setting.

The launcher uses an installed Chrome, a fresh temporary profile and a free port
bound to `127.0.0.1`. Keep its observable process session running. It prints
`BROWSER_CDP=http://127.0.0.1:PORT`; use the actual printed URL, not a fixed port.
Add `--headed` when a visible browser window helps. `--executable PATH` selects
another installed Chrome/Chromium. No browser or dependency is downloaded.

In Node REPL, after the existing Playwright dependency bootstrap:

```javascript
// Replace PORT with the actual value printed by this task's launcher.
var BROWSER_CDP = "http://127.0.0.1:PORT";
browser = await chromium.connectOverCDP(BROWSER_CDP, { timeout: 10000 });
context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
page = await context.newPage();
```

Use fresh contexts, never the default context or unrelated existing tabs. Reuse
this browser for the task's later checks. If the Node runtime cannot connect to
loopback, run the task-owned check from the approved shell with an existing
Playwright installation. Do not fall back to `chromium.launch()` in the restricted
Node runtime. Browser startup and local checks remain within the current task's
authorization; this workflow grants no access to accounts or external systems.

For the Playwright CLI, run the CLI commands directly through the approved shell;
do not invent a CDP CLI flag. The wrapper checks macOS startup permissions only
for `open`; information, existing-session operations and cleanup pass through to
the CLI. Pass the command positionally; reserved `_` options are unsupported.
Follow the CLI skill's session lifecycle.

## Stop

For CDP checks, close task-created contexts, then call `browser.close()` to
disconnect Playwright. Stop the launcher's process session with Ctrl+C; it closes
its Chrome process group, waits for the whole group to exit, and escalates to
SIGKILL if helpers remain after SIGTERM. It then removes its temporary profile.
Cleanup has bounded waits and reports failure if the group still exists. Verify
process exit.
Closing the CDP connection alone does not stop the independent launcher.

Do not point this workflow at a personal Chrome profile. If a launch is blocked,
request scoped execution rather than changing Codex's global sandbox mode.

After changing these scripts, run `python3 scripts/test_browser_runtime.py` from
this skill directory in an ordinary terminal or approved shell. The regression
tests use temporary processes and CLI stubs; they do not start Chrome or download
packages.
