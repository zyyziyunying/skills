"""Run an isolated Chrome CDP session for local Web tests.

Run this launcher in an ordinary terminal or an approved unsandboxed Codex
command. It does not remove the calling process's OS sandbox restrictions.
Keep it running while tests connect to the printed loopback CDP URL; Ctrl+C
stops only this browser and removes its temporary profile.
"""

import argparse
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time


def _wait_for_group_exit(process, timeout):
    deadline = time.monotonic() + timeout
    while True:
        # Reap the leader before checking the group so it cannot keep an empty
        # group visible as a zombie. Helpers may outlive the leader.
        process.poll()
        try:
            os.killpg(process.pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            # macOS may report EPERM while the last member becomes a zombie.
            # Keep waiting and reaping; this is not proof that the group exited.
            pass
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)


def stop_browser(process):
    # The launcher owns this group, including helpers that outlive Chrome.
    for shutdown_signal in (signal.SIGTERM, signal.SIGKILL):
        process.poll()
        try:
            os.killpg(process.pid, shutdown_signal)
        except ProcessLookupError:
            process.poll()
            return
        except PermissionError:
            # The group may have become zombie-only since the poll above.
            pass
        if _wait_for_group_exit(process, timeout=5):
            return
    raise RuntimeError('Browser process group ' + str(process.pid) + ' did not exit after SIGKILL.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--executable',
        default=os.environ.get('CHROME_EXECUTABLE')
        or shutil.which('google-chrome')
        or shutil.which('chromium')
        or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        help='Installed Chrome/Chromium executable; no browser is downloaded.',
    )
    parser.add_argument('--headed', action='store_true', help='Show the test browser window.')
    parser.add_argument('--check-permissions', action='store_true',
                        help='Check launch permissions without starting Chrome.')
    args = parser.parse_args()
    if os.name != 'posix':
        parser.error('This launcher requires macOS or Linux; use the available browser tool.')
    if sys.platform == 'darwin' and os.environ.get('CODEX_SANDBOX') == 'seatbelt':
        parser.error('Chrome was not started: the caller is in the macOS sandbox. '
                     'Re-run this exact command through scoped approved shell execution '
                     '(sandbox_permissions=require_escalated), or use an ordinary terminal.')
    try:
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
    except OSError as error:
        parser.error('Chrome was not started: loopback listening is blocked. '
                     'Use scoped approved shell execution or an ordinary terminal. '
                     + str(error))
    if args.check_permissions:
        print('Browser launch permissions passed.', flush=True)
        return
    if not Path(args.executable).is_file():
        parser.error('Chrome executable not found; supply --executable PATH.')

    def interrupted(_signal, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    with tempfile.TemporaryDirectory(prefix='flutter-web-test-browser-') as folder:
        profile = Path(folder) / 'profile'
        with (Path(folder) / 'chrome.log').open('w+') as log:
            process = subprocess.Popen(
                [
                    args.executable,
                    *([] if args.headed else ['--headless']),
                    '--no-first-run',
                    '--no-default-browser-check',
                    '--disable-background-networking',
                    '--disable-component-update',
                    '--disable-sync',
                    '--remote-debugging-address=127.0.0.1',
                    '--remote-debugging-port=0',
                    '--user-data-dir=' + str(profile),
                    'about:blank',
                ],
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
            try:
                active_port = profile / 'DevToolsActivePort'
                deadline = time.monotonic() + 15
                while process.poll() is None and time.monotonic() < deadline:
                    if active_port.exists():
                        lines = active_port.read_text().splitlines()
                        if lines and lines[0].isdigit():
                            print('BROWSER_CDP=http://127.0.0.1:' + lines[0], flush=True)
                            print('Browser PID: ' + str(process.pid), flush=True)
                            print('Keep this session running; Ctrl+C to stop.', flush=True)
                            code = process.wait()
                            if code:
                                raise RuntimeError('Chrome exited with code ' + str(code))
                            return
                    time.sleep(0.1)
                raise RuntimeError('Chrome did not start its CDP listener within 15 seconds.')
            except KeyboardInterrupt:
                print('\nStopping test browser.', flush=True)
            except RuntimeError as error:
                log.seek(0)
                details = '\n'.join(log.read().splitlines()[-20:])
                raise SystemExit(
                    str(error)
                    + '\nUse an ordinary terminal or an approved unsandboxed command; '
                    'do not retry Chrome from a restricted Node REPL.\n'
                    + details
                ) from error
            finally:
                signal.signal(signal.SIGINT, signal.SIG_IGN)
                signal.signal(signal.SIGTERM, signal.SIG_IGN)
                stop_browser(process)


if __name__ == '__main__':
    main()
