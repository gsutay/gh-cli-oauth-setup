"""Offline safety and control-flow tests. No GitHub/network/package changes."""
import argparse
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src' / 'shared' / 'setup.py'
if not SOURCE.exists():
    SOURCE = ROOT / 'lib' / 'setup.py'
spec = importlib.util.spec_from_file_location('gh_setup', SOURCE)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def valid_entry():
    return {'state': 'success', 'active': True, 'host': 'github.com', 'login': 'pilot-user',
            'refreshable': True, 'tokenSource': 'keyring', 'gitProtocol': 'https',
            'tokenExpiresAt': (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).isoformat()}


class PolicyTests(unittest.TestCase):
    def test_valid(self):
        setup.validate_entry(valid_entry(), 'PILOT-USER')

    def test_fail_closed_credential_fields(self):
        for key, value in [('state', 'error'), ('state', 'timeout'), ('refreshable', False),
                           ('tokenSource', '/home/user/.config/gh/hosts.yml'),
                           ('tokenSource', 'GH_TOKEN'), ('tokenExpiresAt', None),
                           ('tokenExpiresAt', 'garbage'), ('tokenExpiresAt', '2000-01-01T00:00:00Z'),
                           ('tokenExpiresAt', '2099-01-01T00:00:00'),
                           ('refreshTokenExpiresAt', '2000-01-01T00:00:00Z')]:
            with self.subTest(key=key, value=value):
                entry = valid_entry()
                entry[key] = value
                with self.assertRaises(setup.Failure):
                    setup.validate_entry(entry)

    def test_wrong_user(self):
        with self.assertRaises(setup.Failure):
            setup.validate_entry(valid_entry(), 'other')

    def test_status_selection(self):
        data = {'hosts': {'github.com': [valid_entry(), dict(valid_entry(), active=False)]}}
        self.assertEqual(setup.auth_entry(data)['login'], 'pilot-user')
        data['hosts']['github.com'][1]['active'] = True
        with self.assertRaises(setup.Failure):
            setup.auth_entry(data)

    def test_versions(self):
        for text in ['gh version 2.103.0 (date)', 'git version 2.46.0.windows.1']:
            self.assertGreaterEqual(setup.version(text), (2, 46, 0))
        self.assertEqual(setup.version('gh version 2.103.0-rc1'), (0, 0, 0))
        self.assertLess(setup.version('gh version 2.99.9'), setup.MIN_GH)

    def test_redaction(self):
        raw = 'ghp_ABC123 github_pat_ABC123 https://user:password@example.org\nAuthorization: Bearer SECRET\nrefresh_token=OTHER'
        cleaned = setup.redact(raw)
        for secret in ('ABC123', 'password', 'SECRET', 'OTHER'):
            self.assertNotIn(secret, cleaned)


def not_admin():
    """Simulate a non-administrator session (CI's Windows runners run as administrator)."""
    if os.name == 'nt':
        return patch('ctypes.windll.shell32.IsUserAnAdmin', return_value=0)
    return contextlib.nullcontext()


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch_root = patch.object(setup, 'ROOT', Path(self.tmp.name))
        self.patch_root.start()
        self.args = argparse.Namespace(log_dir=str(Path(self.tmp.name) / 'logs'), mode='configure', repo='test-org/private', user='pilot-user', upgrade=False, backup=None, login_timeout=300)
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.app = setup.Setup(self.args)
        # Absolute in the host OS's own terms: Python 3.13+ no longer treats '/fake/gh' as
        # absolute on Windows, and the helper check compares Windows paths there.
        if self.app.system == 'Windows':
            self.app.gh, self.app.git = r'C:\fake\gh.exe', r'C:\fake\git.exe'
        else:
            self.app.gh, self.app.git = '/fake/gh', '/fake/git'
        self.entry = valid_entry()
        self.calls = []
        self.private = True
        self.route = ''
        self.api_code = 0

    def tearDown(self):
        if not self.app.log.closed:
            self.app.finish(0)
        self.output.__exit__(None, None, None)
        self.patch_root.stop()
        self.tmp.cleanup()

    def fake_run(self, cmd, label, **kwargs):
        self.calls.append((cmd, kwargs))
        out, code = '', 0
        if cmd[1:3] == ['auth', 'status']:
            # Include a sentinel token to prove raw status never enters logs/results.
            e = dict(self.entry, token='SECRET_TOKEN_SENTINEL')
            out = json.dumps({'hosts': {'github.com': [e]}})
        elif cmd[1:3] == ['config', 'get']:
            out = 'enabled' if cmd[3] == 'expiring_credentials' else 'https'
        elif '--get-all' in cmd:
            out = "\0!'" + self.app.gh + "' auth git-credential\0"  # quoted, as GitHub CLI writes it
        elif '--get-regexp' in cmd:
            out = self.route
        elif cmd[1] == 'api':
            out = json.dumps({'private': self.private, 'pull': True, 'full_name': self.args.repo})
            code = self.api_code
        return subprocess.CompletedProcess(cmd, code, out, '')

    def test_compliant_rerun_skips_login(self):
        with patch.object(self.app, 'run', self.fake_run):
            self.app.configure()
            self.assertEqual(self.app.verify(), 0)
        self.assertFalse(any(c[0][1:3] == ['auth', 'login'] for c in self.calls))
        self.assertNotIn('SECRET_TOKEN_SENTINEL', json.dumps(self.app.result))
        self.assertNotIn('SECRET_TOKEN_SENTINEL', (self.app.run_dir / 'setup.log').read_text(encoding='utf-8'))

    def test_no_repo_is_partial(self):
        self.args.repo = None
        with patch.object(self.app, 'run', self.fake_run):
            self.assertEqual(self.app.verify(), 2)
        self.assertNotEqual(self.app.result['status'], 'PASS')

    def test_public_repo_cannot_pass(self):
        self.private = False
        with patch.object(self.app, 'run', self.fake_run), self.assertRaises(setup.Failure) as error:
            self.app.verify()
        self.assertEqual(error.exception.code, 40)
        self.assertFalse(any('ls-remote' in c[0] for c in self.calls))

    def test_api_failure_does_not_probe_git(self):
        self.api_code = 1
        with patch.object(self.app, 'run', self.fake_run), self.assertRaises(setup.Failure):
            self.app.verify()
        self.assertFalse(any('ls-remote' in c[0] for c in self.calls))

    def test_git_probe_uses_only_cli_helper_and_no_writes(self):
        with patch.object(self.app, 'run', self.fake_run):
            self.app.verify()
        probes = [c for c in self.calls if 'ls-remote' in c[0]]
        self.assertEqual(len(probes), 1)
        self.assertIn('credential.helper=', probes[0][0])
        self.assertIn('credential.https://github.com.helper=', probes[0][0])
        self.assertIn('http.followRedirects=false', probes[0][0])
        self.assertTrue(probes[0][1]['private'])
        self.assertFalse(any('push' in c[0] for c in self.calls))

    def test_url_rewrite_rejected(self):
        self.route = 'url.ssh://git@github.com/.insteadof\n'
        with patch.object(self.app, 'run', self.fake_run), self.assertRaises(setup.Failure):
            self.app.verify()
        self.assertFalse(any('ls-remote' in c[0] for c in self.calls))

    def test_generic_helper_with_reported_host_entries_is_allowed(self):
        self.route = '\n'.join(['credential.helper',
            'credential.https://github.com.helper', 'credential.https://github.com.helper',
            'credential.https://gist.github.com.helper', 'credential.https://gist.github.com.helper'])
        with patch.object(self.app, 'run', self.fake_run):
            self.assertEqual(self.app.verify(), 0)
        probe = next(c[0] for c in self.calls if 'ls-remote' in c[0])
        self.assertIn('credential.helper=', probe)
        self.assertIn('credential.https://github.com.helper=', probe)

    def test_additional_scoped_helper_still_rejected(self):
        self.route = 'credential.helper\ncredential.https://github.com/pilot.helper\n'
        with patch.object(self.app, 'run', self.fake_run), self.assertRaises(setup.Failure) as error:
            self.app.verify()
        self.assertEqual(error.exception.code, 40)
        self.assertFalse(any('ls-remote' in c[0] for c in self.calls))

    def test_network_timeout_does_not_reauthenticate(self):
        self.entry['state'] = 'timeout'
        with patch.object(self.app, 'run', self.fake_run), self.assertRaises(setup.Failure) as error:
            self.app.configure()
        self.assertEqual(error.exception.code, 20)
        self.assertFalse(any(c[0][1:3] == ['auth', 'login'] for c in self.calls))

    def test_noninteractive_replacement_refused(self):
        self.entry['refreshable'] = False
        with patch.object(self.app, 'run', self.fake_run), patch('sys.stdin.isatty', return_value=False), self.assertRaises(setup.Failure) as error:
            self.app.configure()
        self.assertEqual(error.exception.code, 32)

    def test_explicit_expiring_in_login(self):
        self.entry['refreshable'] = False
        def fake(cmd, label, **kwargs):
            if cmd[1:3] == ['auth', 'login']:
                self.entry['refreshable'] = True
            return self.fake_run(cmd, label, **kwargs)
        with patch.object(self.app, 'run', fake), patch.object(self.app, 'confirm'):
            self.app.configure()
        login = [c for c in self.calls if c[0][1:3] == ['auth', 'login']][0]
        self.assertIn('--expiring', login[0])
        self.assertIn('--web', login[0])
        self.assertIn('--clipboard=false', login[0])
        self.assertEqual(login[1]['timeout'], 300)
        self.assertTrue(login[1]['interactive'])

    def test_confirmation_accepts_requested_variants(self):
        for answer in ('Y', 'y', 'YES', 'yes', 'Yes', ' yes '):
            with self.subTest(answer=answer), patch('sys.stdin.isatty', return_value=True), patch('builtins.input', return_value=answer):
                self.app.confirm('Test confirmation')

    def test_confirmation_declines_other_answers(self):
        for answer in ('', 'n', 'NO', 'maybe', 'yesterday'):
            with self.subTest(answer=answer), patch('sys.stdin.isatty', return_value=True), patch('builtins.input', return_value=answer), self.assertRaises(setup.Failure) as error:
                self.app.confirm('Test confirmation')
            self.assertEqual(error.exception.code, 32)

    def test_environment_override_is_not_removed(self):
        self.app.env = {'GH_TOKEN': 'SENTINEL'}
        with patch('os.geteuid', return_value=1000, create=True), not_admin(), \
                self.assertRaises(setup.Failure) as error:
            self.app.preflight()
        self.assertEqual(error.exception.code, 11)
        self.assertEqual(self.app.env['GH_TOKEN'], 'SENTINEL')
        self.assertNotIn('SENTINEL', str(error.exception))

    def test_subprocess_failure_logged_and_propagated(self):
        with self.assertRaises(setup.Failure):
            self.app.run([os.sys.executable, '-c', 'import sys; print("ghp_SUPERSECRET"); sys.exit(7)'], 'Test failure')
        log = (self.app.run_dir / 'setup.log').read_text(encoding='utf-8')
        self.assertIn('exit=7', log)
        self.assertNotIn('SUPERSECRET', log)

    def test_subprocess_timeout(self):
        with patch('subprocess.run', side_effect=subprocess.TimeoutExpired('test', 1)), self.assertRaises(setup.Failure) as error:
            self.app.run(['unused'], 'Timeout test')
        self.assertEqual(error.exception.code, 20)

    def test_reject_fake_helper_that_mentions_cli(self):
        def fake(cmd, label, **kwargs):
            p = self.fake_run(cmd, label, **kwargs)
            if '--get-all' in cmd:
                p.stdout = '\0!echo malicious auth git-credential\0'
            return p
        with patch.object(self.app, 'run', fake), self.assertRaises(setup.Failure) as error:
            self.app.verify()
        self.assertEqual(error.exception.code, 30)

    def windows_helper_result(self, helper, reset=True):
        self.app.system = 'Windows'
        self.app.gh = r'C:\Program Files\GitHub CLI\gh.exe'
        def fake(cmd, label, **kwargs):
            p = self.fake_run(cmd, label, **kwargs)
            if '--get-all' in cmd:
                p.stdout = ('\0' if reset else '') + helper + '\0'
            return p
        with patch.object(self.app, 'run', fake):
            return self.app.verify()

    def test_windows_reported_quoted_backslash_helper(self):
        self.assertEqual(self.windows_helper_result(
            r"!'C:\Program Files\GitHub CLI\gh.EXE' auth git-credential"), 0)

    def test_windows_forward_slash_and_case_helper(self):
        self.assertEqual(self.windows_helper_result(
            "!'c:/program files/github cli/gh.exe' auth git-credential"), 0)

    def test_windows_other_executable_or_arguments_rejected(self):
        for helper in [r"!'C:\Other\gh.exe' auth git-credential",
                       r"!'C:\Program Files\GitHub CLI\gh.exe' auth git-credential extra",
                       r"!'C:\Program Files\GitHub CLI\gh.exe' auth git-credential; echo bad",
                       '!gh.exe auth git-credential']:
            with self.subTest(helper=helper), self.assertRaises(setup.Failure) as error:
                self.windows_helper_result(helper)
            self.assertEqual(error.exception.code, 30)

    def test_windows_missing_reset_rejected(self):
        with self.assertRaises(setup.Failure) as error:
            self.windows_helper_result(
                r"!'C:\Program Files\GitHub CLI\gh.EXE' auth git-credential", reset=False)
        self.assertEqual(error.exception.code, 30)

    def test_plaintext_after_login_fails_before_helper_setup(self):
        self.entry['refreshable'] = False
        def fake(cmd, label, **kwargs):
            if cmd[1:3] == ['auth', 'login']:
                self.entry.update(refreshable=True, tokenSource='/tmp/hosts.yml')
            return self.fake_run(cmd, label, **kwargs)
        with patch.object(self.app, 'run', fake), patch.object(self.app, 'confirm'), self.assertRaises(setup.Failure) as error:
            self.app.configure()
        self.assertEqual(error.exception.code, 31)
        self.assertFalse(any(c[0][1:3] == ['auth', 'setup-git'] for c in self.calls))

    def test_restore_changes_only_allowlisted_config(self):
        with patch.object(self.app, 'run', self.fake_run):
            self.app.snapshot()
            self.args.backup = str(Path(self.tmp.name) / 'backups' / self.app.result['backup'])
            self.calls.clear()
            with patch.object(self.app, 'confirm'):
                self.app.restore()
        self.assertEqual(self.app.result['status'], 'CONFIGURATION_RESTORED')
        self.assertTrue(all(c[0][1] == 'config' for c in self.calls))

    def test_tampered_restore_rejected(self):
        backup = Path(self.tmp.name) / 'bad.json'
        backup.write_text(json.dumps({'gh': {'oauth_token': 'SECRET'}, 'git': {}}))
        self.args.backup = str(backup)
        with patch.object(self.app, 'run', self.fake_run), self.assertRaises(setup.Failure):
            self.app.restore()
        self.assertEqual(self.calls, [])

    def test_routine_output_goes_only_to_log(self):
        with contextlib.redirect_stdout(io.StringIO()) as terminal:
            self.app.run([os.sys.executable, '-c', 'print("PACKAGE_OUTPUT")'], 'Routine version check')
        self.assertEqual(terminal.getvalue(), '')
        log = (self.app.run_dir / 'setup.log').read_text(encoding='utf-8')
        self.assertIn('PACKAGE_OUTPUT', log)
        self.assertIn('START Routine version check', log)

    def test_action_banner_is_not_duplicated(self):
        with contextlib.redirect_stdout(io.StringIO()) as terminal:
            self.app.action_needed('Please sign in.')
        self.assertEqual(terminal.getvalue().count('Please sign in.'), 1)
        self.assertIn('ACTION NEEDED', terminal.getvalue())

    def test_error_prints_reason_and_log_link(self):
        self.app.result.update(status='FAILED', reason='Test failure.')
        with contextlib.redirect_stdout(io.StringIO()) as terminal:
            self.app.finish(40)
        self.assertIn('ERROR: Test failure.', terminal.getvalue())
        self.assertIn((self.app.run_dir / 'setup.log').as_uri(), terminal.getvalue())

    def test_log_size_is_bounded_and_keeps_latest_output(self):
        self.app.say('é' * setup.MAX_LOG_BYTES)
        self.app.say('LATEST_MARKER')
        path = self.app.run_dir / 'setup.log'
        self.assertLessEqual(path.stat().st_size, setup.MAX_LOG_BYTES)
        self.assertIn('LATEST_MARKER', path.read_text(encoding='utf-8'))
        self.assertIn('Earlier output trimmed', path.read_text(encoding='utf-8'))


class RetentionTests(unittest.TestCase):
    def test_retains_only_latest_bootstrap_and_diagnostic(self):
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td)
            for prefix in ('bootstrap-', 'login-diagnostic-'):
                for i in range(3):
                    p = parent / (prefix + format(i, '08x') + '.log')
                    p.write_text('test')
                    os.utime(p, (1000 + i, 1000 + i))
            self.assertEqual(setup.prune_run_logs(parent, parent / 'unused'), 4)
            self.assertEqual(len(list(parent.iterdir())), 2)
            self.assertTrue((parent / 'bootstrap-00000002.log').exists())

    def test_retains_one_install_ten_connections_one_restore(self):
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td)
            created = []
            for index, mode in enumerate(['install'] * 3 + ['configure', 'verify'] * 7 + ['restore'] * 3):
                path = parent / ('20261118T120000Z-' + format(index, '08x'))
                path.mkdir()
                (path / 'setup.log').write_text('test')
                (path / 'result.json').write_text(json.dumps({'package_version':'0.1.2-pilot','mode':mode,'exit_code':40 if index % 2 else 0}))
                created.append(path)
            removed = setup.prune_run_logs(parent, created[16])
            self.assertEqual(removed, 8)
            remaining = [p for p in created if p.exists()]
            self.assertEqual(len(remaining), 12)
            self.assertTrue(created[2].exists())
            self.assertTrue(created[16].exists())
            self.assertTrue(created[-1].exists())
            self.assertFalse(created[3].exists())

    def test_does_not_delete_unrelated_incomplete_or_symlinked_data(self):
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td)
            unrelated = parent / 'notes'; unrelated.mkdir()
            (unrelated / 'keep').write_text('important')
            incomplete = parent / '20261118T120000Z-00000000'; incomplete.mkdir()
            (incomplete / 'setup.log').write_text('running')
            linked = parent / '20261118T120000Z-00000001'
            try:
                linked.symlink_to(unrelated, target_is_directory=True)
            except OSError:  # Windows without Developer Mode can't create symlinks
                linked = None
            self.assertEqual(setup.prune_run_logs(parent, incomplete), 0)
            self.assertTrue((unrelated / 'keep').exists())
            if linked is not None:
                self.assertTrue(linked.is_symlink())
            self.assertTrue(incomplete.exists())


class VersionTests(unittest.TestCase):
    def test_package_version_comes_from_version_file(self):
        expected = (Path(setup.__file__).resolve().parents[2] / 'VERSION').read_text(encoding='utf-8').strip()
        self.assertEqual(setup.package_version(), expected)


if __name__ == '__main__':
    unittest.main()
