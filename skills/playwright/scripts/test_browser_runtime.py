"""Run browser-runtime regressions without starting Chrome or downloading npm packages."""

import importlib.util
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock


SCRIPTS = Path(os.environ.get('BROWSER_RUNTIME_TEST_SCRIPTS', Path(__file__).resolve().parent))
spec = importlib.util.spec_from_file_location('browser_runtime', SCRIPTS / 'start_web_test_browser.py')
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class CliDispatchTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='browser-cli-regression-')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.arguments = self.root / 'arguments'
        self.preflight = self.root / 'preflight'
        stubs = {
            'uname': '#!/bin/sh\nprintf "Darwin\\n"\n',
            'python3': '#!/bin/sh\nprintf checked > "$PW_TEST_PREFLIGHT"\nexit "$PW_TEST_PREFLIGHT_EXIT"\n',
            'npx': '#!/bin/sh\nprintf "%s\\n" "$@" > "$PW_TEST_ARGUMENTS"\n',
        }
        for name, source in stubs.items():
            p = self.root / name
            p.write_text(source)
            p.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ['PATH'],
                        PW_TEST_PREFLIGHT=str(self.preflight), PW_TEST_ARGUMENTS=str(self.arguments),
                        PW_TEST_PREFLIGHT_EXIT='23')
        self.env.pop('PLAYWRIGHT_CLI_SESSION', None)

    def run_cli(self, arguments):
        self.preflight.unlink(missing_ok=True)
        self.arguments.unlink(missing_ok=True)
        return subprocess.run([shutil.which('bash'), str(SCRIPTS / 'playwright_cli.sh'), *arguments],
                              env=self.env, cwd=self.root, capture_output=True, text=True, timeout=10)

    def test_nonlaunch_commands_bypass_launch_preflight(self):
        cases = [[], ['-v'], ['--version'], ['-h'], ['--help'], ['list'], ['close'],
                 ['close-all'], ['detach'], ['delete-data'], ['snapshot'],
                 ['attach', '--cdp=http://127.0.0.1:9229'], ['fill', 'e1', 'open'],
                 ['--session', 'open', 'close'], ['-s', 'open', 'list'],
                 ['--json', 'list'], ['--session=notes', 'close'],
                 ['open', '--help'], ['--help', 'open'], ['open', '-h'], ['open', '-v'],
                 ['--help', 'true', 'open'], ['--version', 'open'],
                 ['--help', '-v', '--no-help', 'open'], ['open', '-hv'],
                 ['open', '-v=true'], ['open', '--h=true'], ['open', '-shv'],
                 ['open', '-h=false'], ['open', '--v=0'],
                 ['open', '--h=true', '--no-h'], ['open', '--v=0', '--v='],
                 ['--h', 'true', '--no-h', 'open'], ['open', '-h=', '-h='],
                 ['open', '-h', ''], ['open', '-v', ''], ['', 'open'],
                 ['-s', '', 'open'], ['open', '--help', 'false'],
                 # False/empty information keys are CLI errors before launch.
                 ['--version', 'false', 'open'], ['--help', '--no-help', 'open'],
                 ['open', '-h='], ['open', '--v='],
                 ['open', '-hv', '--no-h', '--no-v'], ['open', '-h', '--no-h']]
        cases += [['-ss', 'open'], ['-sss', '', 'open'], ['--s', 'open'],
                  ['--filename', 'open', 'snapshot'], ['--filename', 'open', 'screenshot'],
                  ['--domain', 'open', 'cookie-list'], ['--submit', 'type', 'open'],
                  ['--submit', 'false', 'type', 'open'],
                  ['--httpOnly', 'cookie-set', 'open', 'value'],
                  ['--no-shell', 'install-browser', 'open']]
        for arguments in cases:
            with self.subTest(arguments=arguments):
                result = self.run_cli(arguments)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(self.preflight.exists())
                self.assertEqual(self.arguments.read_text().splitlines(),
                                 ['--yes', '--package', '@playwright/cli', 'playwright-cli', *arguments])

    def test_browser_open_retains_launch_preflight(self):
        cases = [['open'], ['open', 'about:blank'], ['--session', 'notes', 'open'],
                 ['--session=notes', 'open'], ['-s', 'notes', 'open'],
                 ['--json', 'open'], ['--raw', 'open'], ['--browser', 'chrome', 'open'],
                 ['--config', 'settings.json', 'open'], ['--headed', 'open'],
                 ['open', '--', '--help'], ['--', 'open'],
                 ['--json', 'false', 'open'], ['--headed', 'false', 'open'],
                 ['open', '-sh4'], ['open', '-s=hv'], ['--session', '-', 'open'],
                 ['--profile', 'open', 'open'], ['--session', '', 'open'],
                 ['open', '-1h'], ['open', '-1v'], ['open', '-_v'],
                 ['open', '-séh'], ['open', '-s中h'], ['open', '-évh'],
                 ['open', '-.h'], ['-ss', 'notes', 'open'], ['-sss', 'notes', 'open'],
                 ['--s', 'notes', 'open']]
        for arguments in cases:
            with self.subTest(arguments=arguments):
                result = self.run_cli(arguments)
                self.assertEqual(result.returncode, 23, result.stderr)
                self.assertTrue(self.preflight.exists())
                self.assertFalse(self.arguments.exists())

    def test_approved_open_preserves_session_arguments(self):
        self.env['PW_TEST_PREFLIGHT_EXIT'] = '0'
        self.env['PLAYWRIGHT_CLI_SESSION'] = 'default-check'
        for arguments, inserted in [(['open', 'about:blank'], ['--session=default-check']),
                                    (['--session', 'explicit check', 'open'], [])]:
            with self.subTest(arguments=arguments):
                result = self.run_cli(arguments)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(self.preflight.exists())
                self.assertEqual(self.arguments.read_text().splitlines(),
                                 ['--yes', '--package', '@playwright/cli', 'playwright-cli',
                                  *inserted, *arguments])

    def test_named_cdp_session_attaches_and_detaches_without_launch_preflight(self):
        self.env['PLAYWRIGHT_CLI_SESSION'] = 'unrelated-session'
        commands = [
            ['attach', '--cdp=http://127.0.0.1:9229'],
            ['goto', 'http://127.0.0.1:3000'],
            ['detach'],
        ]
        for command in commands:
            with self.subTest(command=command):
                arguments = ['--session=web-qa', *command]
                result = self.run_cli(arguments)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(self.preflight.exists())
                self.assertEqual(self.arguments.read_text().splitlines(),
                                 ['--yes', '--package', '@playwright/cli', 'playwright-cli', *arguments])

    def test_default_session_is_an_opaque_argument(self):
        for session in ('--', '--help', 'two words'):
            with self.subTest(session=session):
                self.env['PLAYWRIGHT_CLI_SESSION'] = session
                result = self.run_cli(['open', '--help'])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(self.preflight.exists())
                self.assertEqual(self.arguments.read_text().splitlines(),
                                 ['--yes', '--package', '@playwright/cli', 'playwright-cli',
                                  '--session=' + session, 'open', '--help'])

    def test_reserved_command_injection_is_rejected(self):
        for arguments in (['--_=open'], ['--_', 'open'], ['--no-_', 'open'],
                          ['-s_', 'open'], ['-s_s', 'open'], ['-s__', 'open']):
            with self.subTest(arguments=arguments):
                result = self.run_cli(arguments)
                self.assertEqual(result.returncode, 2)
                self.assertIn('reserved CLI option', result.stderr)
                self.assertFalse(self.preflight.exists())
                self.assertFalse(self.arguments.exists())


@unittest.skipUnless(os.name == 'posix', 'POSIX process-group cleanup')
class ProcessGroupTests(unittest.TestCase):
    def setUp(self):
        self.processes = []
        self.reapers = []
        self.group = None
        self.addCleanup(self.cleanup_group)

    def start_process(self, ignore_term=False, group=None):
        code = ('import signal,time;'
                + ('signal.signal(signal.SIGTERM,signal.SIG_IGN);' if ignore_term else '')
                + 'print("ready",flush=True);time.sleep(60)')
        prepare = os.setpgrp if group is None else lambda: os.setpgid(0, group)
        process = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE,
                                   text=True, preexec_fn=prepare)
        self.processes.append(process)
        if self.group is None:
            self.group = process.pid
        readable, _, _ = select.select([process.stdout], [], [], 5)
        self.assertTrue(readable, 'fixture process did not become ready')
        self.assertEqual(process.stdout.readline().strip(), 'ready')
        return process

    def cleanup_group(self):
        if self.group:
            try:
                os.killpg(self.group, signal.SIGKILL)
            except ProcessLookupError:
                pass
        for reaper in self.reapers:
            reaper.join(timeout=5)
            self.assertFalse(reaper.is_alive(), 'fixture reaper did not exit')
        for process in self.processes:
            process.wait(timeout=5)
            process.stdout.close()

    def assert_group_exited(self):
        with self.assertRaises(ProcessLookupError):
            os.killpg(self.group, 0)

    def test_graceful_group_exit(self):
        leader = self.start_process()
        runtime.stop_browser(leader)
        self.assert_group_exited()

    def test_transient_permission_error_does_not_abort_cleanup(self):
        leader = self.start_process()
        killpg = os.killpg
        first_probe = True

        def probe(group, signum):
            nonlocal first_probe
            if signum == 0 and first_probe:
                first_probe = False
                raise PermissionError('macOS zombie-only group race')
            return killpg(group, signum)

        with mock.patch.object(runtime.os, 'killpg', side_effect=probe):
            runtime.stop_browser(leader)
        self.assert_group_exited()

    def test_already_exited_leader_is_reaped(self):
        leader = self.start_process()
        leader.terminate()
        self.assertEqual(leader.stdout.read(), '')
        runtime.stop_browser(leader)
        self.assert_group_exited()

    def test_helper_outliving_leader_is_killed_and_reaped(self):
        leader = self.start_process()
        helper = self.start_process(ignore_term=True, group=leader.pid)
        # Reap this direct child as soon as it exits, as launchd/init does for
        # orphan Chrome helpers. Its zombie must not keep the group visible.
        reaper = threading.Thread(target=helper.wait, daemon=True)
        self.reapers.append(reaper)
        reaper.start()
        runtime.stop_browser(leader)
        self.assertIsNotNone(helper.poll(), 'helper survived browser cleanup')
        self.assert_group_exited()

    def test_unresponsive_leader_still_escalates(self):
        leader = self.start_process(ignore_term=True)
        runtime.stop_browser(leader)
        self.assert_group_exited()


if __name__ == '__main__':
    unittest.main(verbosity=2)
