# macOS browser runtime

## Choose the browser

For Web and Flutter Web checks on macOS, use the Codex in-app browser first
when it can perform the required checks. Use its documented API. Use external
Chrome or Playwright when the task specifically calls for it or needs a
capability the in-app browser lacks.

Start external Chrome with the shared launcher below and attach over CDP.
Direct Chrome launches from a restricted Node REPL can abort during macOS
application registration. Chrome's `--no-sandbox` flag does not remove the
caller's OS sandbox.

## Start once, connect and reuse

Use the personal launcher from any project directory. Replace `<playwright-dir>`
with the absolute parent of this guide's `references` directory. If a project
specifies a personal installation, use its guide and launcher together.

```bash
python3 "<playwright-dir>/scripts/start_web_test_browser.py"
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

With the library, use fresh contexts and avoid unrelated existing tabs. Reuse
this browser for the task's later checks. If the Node runtime cannot connect to
loopback, run the task-owned check from the approved shell with an existing
Playwright installation. Do not fall back to `chromium.launch()` in the restricted
Node runtime. Browser startup and local checks remain within the current task's
authorization; this workflow grants no access to accounts or external systems.

For terminal work, verify the installed CLI supports `attach --cdp` with
`"$PWCLI" attach --help`. Use a task-specific session and set `BROWSER_CDP` to
the endpoint printed by the launcher. In the following commands, choose a
unique session name for this task:

```bash
"$PWCLI" --session=web-qa attach --cdp="$BROWSER_CDP"
"$PWCLI" --session=web-qa goto http://127.0.0.1:3000
"$PWCLI" --session=web-qa snapshot
```

Use the actual preview URL in place of the example. The CLI uses the context
of the task's temporary Chrome profile. If the CLI lacks CDP support or the
check requires a separate context, use the Playwright library
with `connectOverCDP` and `browser.newContext()` as above.

## Stop

For library connections, close task-created contexts, then call `browser.close()`
to disconnect Playwright. For the CLI, run `"$PWCLI" --session=web-qa detach`
using the same session name. Then stop the launcher's process session with
Ctrl+C. It closes its Chrome process group, escalates to SIGKILL if helpers
remain after SIGTERM, and removes its temporary profile after the group exits.
Cleanup has bounded waits and reports failure if the group still exists. Verify
process exit.

Do not point this workflow at a personal Chrome profile. If a launch is blocked,
request scoped execution rather than changing Codex's global sandbox mode.

After changing these scripts, run `python3 scripts/test_browser_runtime.py` from
this skill directory in an ordinary terminal or approved shell. The regression
tests use temporary processes and CLI stubs; they do not start Chrome or download
packages.
