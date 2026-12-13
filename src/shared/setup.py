#!/usr/bin/env python3
"""Interactive workstation OAuth setup. Python 3.9+, standard library only."""
import argparse
import datetime as dt
import hashlib
import json
import ntpath
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
MIN_GH = (2, 103, 0)
MIN_GIT = (2, 46, 0)
HELPER_KEYS = ['credential.https://github.com.helper',
               'credential.https://gist.github.com.helper']
KEY_HASHES = {
    'gpg': '6084d5d7bd8e288441e0e94fc6275570895da18e6751f70f057485dc2d1a811b',
    'asc': 'cec6e9ed82d3949ca5f4428cc968b41ef5e7416cb3653cdfc2a421977663bbfd',
}
MAX_LOG_BYTES = 2 * 1024 * 1024


def package_version():
    """The VERSION file shipped next to lib/ (or at the repository root), or 'unknown'."""
    for path in (ROOT / 'VERSION', ROOT.parent / 'VERSION'):
        try:
            return path.read_text(encoding='utf-8').strip() or 'unknown'
        except OSError:
            continue
    return 'unknown'


def prune_run_logs(parent, current):
    """Only remove recognized, completed package runs in this log directory."""
    groups = {'install': [], 'connections': [], 'restore': []}
    for path in parent.iterdir():
        if path.is_symlink() or not path.is_dir() or not re.fullmatch(r'\d{8}T\d{6}Z-[a-f0-9]{8}', path.name):
            continue
        result_path = path / 'result.json'
        if result_path.is_symlink():
            continue
        try:
            result = json.loads(result_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not result.get('package_version') or 'exit_code' not in result:
            continue
        mode = result.get('mode')
        group = 'connections' if mode in ('configure', 'verify') else mode
        if group in groups:
            groups[group].append(path)
    removed = 0
    for group, paths in groups.items():
        limit = 10 if group == 'connections' else 1
        paths.sort(key=lambda p: (p == current, p.name), reverse=True)
        for path in paths[limit:]:
            # Refuse a run directory with unexpected files; never recursively
            # delete arbitrary files placed beside these package logs.
            children = list(path.iterdir())
            if any(p.name not in ('setup.log', 'result.json') or p.is_symlink() or not p.is_file() for p in children):
                continue
            for child in children:
                child.unlink()
            path.rmdir()
            removed += 1
    for pattern in (r'bootstrap-[A-Za-z0-9]{8,32}\.log', r'login-diagnostic-[A-Za-z0-9]{8}\.log'):
        files = [p for p in parent.iterdir() if re.fullmatch(pattern, p.name) and not p.is_symlink() and p.is_file()]
        files.sort(key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)
        for path in files[1:]:
            path.unlink()
            removed += 1
        if files and files[0].stat().st_size > MAX_LOG_BYTES:
            path = files[0]
            with open(path, 'rb') as source:
                source.seek(-MAX_LOG_BYTES, os.SEEK_END)
                tail = source.read().decode('utf-8', errors='ignore')
            path.write_text(tail, encoding='utf-8')
    return removed


class Failure(Exception):
    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def redact(text):
    text = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', str(text))
    text = re.sub(r'\b(?:gh[pousr]_[A-Za-z0-9_*]+|github_pat_[A-Za-z0-9_]+)\b', '[REDACTED]', text)
    text = re.sub(r'(?i)(https?://)[^\s/@]+:[^\s/@]+@', r'\1[REDACTED]@', text)
    text = re.sub(r'(?im)^.*(?:authorization:|access_token|refresh_token|oauth_token|client_secret|one.time code).*$','[REDACTED SENSITIVE LINE]', text)
    return text


def version(text):
    match = re.search(r'\b(\d+)\.(\d+)\.(\d+)([^\s]*)', text)
    if not match or match[4].startswith(('-', '+')):
        return (0, 0, 0)
    return tuple(int(match[i]) for i in (1, 2, 3))


def auth_entry(data):
    entries = data.get('hosts', {}).get('github.com', [])
    active = [e for e in entries if e.get('active') is True]
    if len(active) != 1:
        raise Failure('Exactly one active github.com account is required.', 30)
    return active[0]


def validate_entry(entry, expected_user=None):
    if entry.get('state') != 'success':
        raise Failure('Authentication is not successful. Check network, SSO, and account status.', 30)
    if expected_user and entry.get('login', '').lower() != expected_user.lower():
        raise Failure('The active GitHub account does not match --user.', 30)
    if entry.get('refreshable') is not True:
        raise Failure('The active credential is not refreshable. Expiring OAuth is required.', 30)
    for field in ('tokenExpiresAt', 'refreshTokenExpiresAt'):
        value = entry.get(field)
        if field == 'refreshTokenExpiresAt' and not value:
            continue
        try:
            expiry = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
            if expiry.tzinfo is None or expiry <= dt.datetime.now(dt.timezone.utc):
                raise ValueError()
        except (ValueError, TypeError, AttributeError):
            raise Failure('Missing, invalid, or expired ' + field + '.', 30) from None
    if entry.get('tokenSource') != 'keyring':
        raise Failure('Secure OS credential storage was not confirmed. Unlock/configure the OS keyring and reauthenticate; see the manual.', 31)


class Setup:
    def __init__(self, args):
        self.args = args
        self.system = platform.system()
        self.env = os.environ.copy()
        self.run_dir = Path(args.log_dir).resolve() / (dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + os.urandom(4).hex())
        self.run_dir.mkdir(parents=True, mode=0o700)
        if self.system == 'Windows':
            # Restrict inherited ACLs before logs or configuration snapshots exist.
            who = subprocess.check_output(['whoami'], text=True).strip()
            p = subprocess.run(['icacls', str(self.run_dir), '/inheritance:r', '/grant:r', who + ':(OI)(CI)F'], capture_output=True)
            if p.returncode:
                raise Failure('Could not protect the log directory ACL.', 10)
        self.log = open(self.run_dir / 'setup.log', 'x', encoding='utf-8')
        self.result = {'package_version': package_version(), 'status': 'RUNNING', 'mode': args.mode,
                       'platform': self.system, 'architecture': platform.machine(), 'checks': {}}
        self.work = tempfile.TemporaryDirectory(prefix='gh-workstation-')
        self.cwd = self.work.name
        self.gh = None
        self.git = None
        self.lock_path = None
        self.say('Run directory: ' + str(self.run_dir))
        print({'install': 'Checking installation and authentication...',
               'configure': 'Checking authentication setup...',
               'verify': 'Verifying GitHub access...',
               'restore': 'Preparing configuration restore...'}[args.mode], flush=True)

    def say(self, text):
        message = dt.datetime.now(dt.timezone.utc).isoformat() + ' ' + redact(text)
        # Routine command output belongs in the log, not the user's terminal.
        encoded = (message + '\n').encode('utf-8')
        if self.log.tell() + len(encoded) > MAX_LOG_BYTES:
            marker = '[Earlier output trimmed: per-run log limited to 2 MiB.]\n'
            self.log.close()
            path = self.run_dir / 'setup.log'
            tail = (path.read_bytes() + encoded)[-(MAX_LOG_BYTES - len(marker.encode())):]
            path.write_bytes(marker.encode() + tail.decode('utf-8', errors='ignore').encode('utf-8'))
            self.log = open(path, 'a', encoding='utf-8')
            return
        self.log.write(message + '\n')
        self.log.flush()

    def run(self, cmd, label, *, check=True, private=False, interactive=False, timeout=180, env=None):
        self.say('START ' + label)
        try:
            p = subprocess.run([str(c) for c in cmd], cwd=self.cwd, env=env or self.env,
                               text=True, encoding='utf-8', errors='replace',
                               stdout=None if interactive else subprocess.PIPE,
                               stderr=None if interactive else subprocess.PIPE,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            raise Failure(label + ' timed out. Check connectivity; rerun after resolving the cause.', 20) from None
        except OSError:
            raise Failure(label + ' could not start. Check installation and PATH.', 10) from None
        if not interactive and not private:
            for output in (p.stdout, p.stderr):
                if output and output.strip():
                    self.say(output.strip())
        self.say('END ' + label + ' exit=' + str(p.returncode))
        if check and p.returncode:
            raise Failure(label + ' failed. See the OS manual and this run log.', 20)
        return p

    def preflight(self):
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            raise Failure('Run as your normal desktop user, without sudo. Only package installation uses sudo.', 10)
        if self.system == 'Windows':
            import ctypes
            if ctypes.windll.shell32.IsUserAnAdmin():
                raise Failure('Use a non-administrator PowerShell window; approve installer UAC prompts separately.', 10)
        # Do not silently remove overrides and then claim the user's shell is compliant.
        blocked = [k for k, v in self.env.items() if v and
                   (k in ('GH_TOKEN', 'GITHUB_TOKEN', 'GH_ENTERPRISE_TOKEN', 'GITHUB_ENTERPRISE_TOKEN',
                          'GH_DEBUG', 'GH_HOST', 'GH_CONFIG_DIR', 'GH_PROMPT_DISABLED',
                          'GIT_CONFIG', 'GIT_CONFIG_GLOBAL', 'GIT_CONFIG_SYSTEM', 'GIT_CONFIG_NOSYSTEM',
                          'GIT_DIR', 'GIT_WORK_TREE', 'GIT_ASKPASS', 'SSH_ASKPASS', 'GH_BROWSER', 'BROWSER',
                          'GH_HTTP_UNIX_SOCKET') or k.startswith(('GIT_TRACE', 'GIT_CONFIG_', 'GIT_SSL_NO_VERIFY')))]
        if blocked:
            raise Failure('Unset these overrides in this terminal and their persistent source, then rerun: ' + ', '.join(sorted(blocked)), 11)
        self.env.update({'GH_HOST': 'github.com', 'GH_PAGER': 'cat', 'NO_COLOR': '1', 'GH_COLOR_LABELS': '0'})
        if self.system not in ('Linux', 'Darwin', 'Windows') or platform.machine().lower() not in ('x86_64', 'amd64', 'arm64', 'aarch64'):
            raise Failure('Unsupported operating system or architecture. See the platform matrix.', 10)
        lock_path = Path.home() / '.gh-workstation-setup.lock'
        try:
            with open(lock_path, 'x', encoding='utf-8') as lock:
                lock.write(json.dumps({'pid': os.getpid(), 'run': self.run_dir.name}))
        except FileExistsError:
            raise Failure('Another setup run or stale .gh-workstation-setup.lock exists in your home directory. See troubleshooting; do not run concurrently.', 10) from None
        self.lock_path = lock_path

    def locate(self, name):
        path = shutil.which(name, path=self.env.get('PATH'))
        if path:
            return path
        if self.system == 'Windows':
            candidates = {'gh': [('ProgramFiles', 'GitHub CLI/gh.exe'), ('LOCALAPPDATA', 'Programs/GitHub CLI/gh.exe')],
                          'git': [('ProgramFiles', 'Git/cmd/git.exe'), ('LOCALAPPDATA', 'Programs/Git/cmd/git.exe')]}
            for variable, suffix in candidates.get(name, []):
                candidate = Path(os.environ.get(variable, '')) / suffix
                if candidate.is_file():
                    self.env['PATH'] = str(candidate.parent) + os.pathsep + self.env.get('PATH', '')
                    return str(candidate)
        return None

    def good_version(self, name, minimum):
        path = self.locate(name)
        if not path:
            return False
        p = self.run([path, '--version'], name + ' version', check=False)
        return p.returncode == 0 and version(p.stdout) >= minimum

    def admin(self, args, label):
        # sudo password remains on terminal; never pipe a password or log it.
        self.run(['sudo', '-v'], 'Authorize package installation', interactive=True, timeout=300)
        self.run(['sudo', '-n'] + args, label, timeout=1800)

    def fetch_key(self, extension):
        url = 'https://cli.github.com/packages/githubcli-archive-keyring.' + extension
        target = Path(self.cwd) / ('githubcli-key.' + extension)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    content = response.read(1024 * 1024)
                break
            except OSError:
                if attempt == 2:
                    raise Failure('Could not download the official GitHub CLI signing key.', 20) from None
                self.say('Transient key download failure; retrying.')
                time.sleep(2 ** attempt)
        if hashlib.sha256(content).hexdigest() != KEY_HASHES[extension]:
            raise Failure('Signing-key checksum changed. Stop and have the package maintainer verify official key rotation.', 21)
        target.write_bytes(content)
        return target

    def existing_cli_source(self, family):
        if family == 'apt':
            paths = [Path('/etc/apt/sources.list')] + list(Path('/etc/apt/sources.list.d').glob('*.list')) + list(Path('/etc/apt/sources.list.d').glob('*.sources'))
        else:
            paths = list(Path('/etc/yum.repos.d').glob('*.repo'))
        for path in paths:
            if not path.is_file():
                continue
            content = '\n'.join(line for line in path.read_text(encoding='utf-8', errors='replace').splitlines() if not line.lstrip().startswith('#'))
            if 'https://cli.github.com/packages' in content:
                if re.search(r'(?i)trusted\s*=\s*yes|gpgcheck\s*=\s*0', content):
                    raise Failure('Existing CLI package source disables signature validation. Have IT repair the source configuration.', 21)
                self.say('Reusing existing official CLI package source; no duplicate source added.')
                return True
        return False

    def install(self):
        gh_needed = not self.good_version('gh', MIN_GH)
        git_needed = not self.good_version('git', MIN_GIT)
        if not gh_needed and not git_needed and not self.args.upgrade:
            self.say('Existing CLI and Git satisfy version requirements; installation skipped.')
            return
        print('Installing or updating required software. This may take several minutes.', flush=True)
        if self.system == 'Linux':
            release = {}
            for line in Path('/etc/os-release').read_text(encoding='utf-8', errors='replace').splitlines():
                if '=' in line:
                    k, v = line.split('=', 1)
                    release[k] = v.strip('"')
            distro = release.get('ID', '')
            if distro in ('ubuntu', 'debian'):
                if (gh_needed or self.args.upgrade) and not self.existing_cli_source('apt'):
                    key = self.fetch_key('gpg')
                    self.admin(['install', '-D', '-m', '644', str(key), '/etc/apt/keyrings/gh-workstation.gpg'], 'Install verified CLI key')
                    source = Path(self.cwd) / 'gh-workstation.list'
                    source.write_text(encoding='utf-8', data='deb [signed-by=/etc/apt/keyrings/gh-workstation.gpg] https://cli.github.com/packages stable main\n')
                    self.admin(['install', '-m', '644', str(source), '/etc/apt/sources.list.d/gh-workstation.list'], 'Configure official CLI repository')
                self.admin(['apt-get', '-o', 'Acquire::Retries=3', 'update'], 'Refresh package metadata')
                packages = (['gh'] if gh_needed or self.args.upgrade else []) + (['git'] if git_needed or self.args.upgrade else [])
                self.admin(['apt-get', 'install', '-y'] + packages, 'Install or upgrade CLI and Git')
            elif distro in ('fedora', 'rhel', 'rocky', 'almalinux', 'centos') and self.locate('dnf'):
                if (gh_needed or self.args.upgrade) and not self.existing_cli_source('rpm'):
                    key = self.fetch_key('asc')
                    self.admin(['install', '-D', '-m', '644', str(key), '/etc/pki/rpm-gpg/gh-workstation.asc'], 'Install verified CLI key')
                    source = Path(self.cwd) / 'gh-workstation.repo'
                    source.write_text(encoding='utf-8', data='[gh-workstation]\nname=GitHub CLI official\nbaseurl=https://cli.github.com/packages/rpm\nenabled=1\ngpgcheck=1\ngpgkey=file:///etc/pki/rpm-gpg/gh-workstation.asc\n')
                    self.admin(['install', '-m', '644', str(source), '/etc/yum.repos.d/gh-workstation.repo'], 'Configure official CLI repository')
                packages = (['gh'] if gh_needed or self.args.upgrade else []) + (['git'] if git_needed or self.args.upgrade else [])
                self.admin(['dnf', '-y', 'install'] + packages, 'Install CLI and Git')
                self.admin(['dnf', '-y', 'upgrade'] + packages, 'Upgrade CLI and Git')
            else:
                raise Failure('Automatic Linux installation supports Debian/Ubuntu and DNF-based RHEL/Fedora families only.', 10)
        elif self.system == 'Darwin':
            brew = self.locate('brew')
            if not brew:
                raise Failure('Install approved Homebrew first; see the macOS manual.', 10)
            self.run([brew, 'update'], 'Update Homebrew metadata', timeout=1800)
            for name, needed in [('gh', gh_needed), ('git', git_needed)]:
                if needed or self.args.upgrade:
                    installed = self.run([brew, 'list', '--versions', name], 'Check Homebrew ' + name, check=False)
                    self.run([brew, 'upgrade' if installed.returncode == 0 and installed.stdout.strip() else 'install', name], 'Install/upgrade ' + name, timeout=1800)
        else:
            winget = self.locate('winget')
            if not winget:
                raise Failure('Install/update Microsoft App Installer to provide WinGet.', 10)
            for name, package, needed in [('gh', 'GitHub.cli', gh_needed), ('git', 'Git.Git', git_needed)]:
                if needed or self.args.upgrade:
                    install_result = self.run([winget, 'install', '--id', package, '--exact', '--source', 'winget',
                              '--accept-source-agreements', '--accept-package-agreements', '--silent', '--disable-interactivity'],
                             'WinGet install/upgrade ' + name, check=False, timeout=1800)
                    # WinGet APPINSTALLER_CLI_ERROR_UPDATE_NOT_APPLICABLE is nonzero.
                    if install_result.returncode & 0xffffffff not in (0, 0x8a15002b):
                        raise Failure('WinGet installation failed; review package output before rerunning.', 20)

    def prerequisites(self):
        for name, minimum in [('gh', MIN_GH), ('git', MIN_GIT)]:
            if not self.good_version(name, minimum):
                raise Failure(name + ' must be >= ' + '.'.join(map(str, minimum)) + '. Check PATH; Linux may need an IT-approved newer Git package. See the manual.', 12)
        self.gh, self.git = self.locate('gh'), self.locate('git')
        self.result['executables'] = {'gh': self.gh, 'git': self.git}
        help_text = self.run([self.gh, 'auth', 'login', '--help'], 'Check expiring feature', private=True).stdout
        if '--expiring' not in help_text:
            raise Failure('This CLI does not advertise --expiring.', 12)
        self.result['checks']['versions'] = 'PASS'
        for key in ('api_host', 'http_unix_socket'):
            p = self.run([self.gh, 'config', 'get', key, '--host', 'github.com'], 'Check custom API routing', private=True, check=False)
            if p.returncode == 0 and p.stdout.strip():
                raise Failure('Custom gh API routing is configured. Remove it before workstation OAuth setup.', 11)

    def status(self):
        p = self.run([self.gh, 'auth', 'status', '--hostname', 'github.com', '--json', 'hosts'],
                     'Check authentication metadata', check=False, private=True)
        if p.returncode not in (0, 1):
            raise Failure('Unable to read authentication status.', 30)
        try:
            data = json.loads(p.stdout)
        except ValueError:
            if p.returncode == 1 and not p.stdout.strip():
                return None  # gh reports no configured hosts on stderr
            raise Failure('Authentication status returned unexpected output.', 30) from None
        if not data.get('hosts', {}).get('github.com'):
            return None
        entry = auth_entry(data)
        # Allow-list metadata: never persist token, error response body, or raw status.
        self.result['authentication'] = {k: entry.get(k) for k in
            ('state', 'login', 'active', 'refreshable', 'tokenExpiresAt', 'refreshTokenExpiresAt', 'gitProtocol')}
        self.result['authentication']['secure_storage'] = entry.get('tokenSource') == 'keyring'
        self.say('Authentication metadata captured; credential material excluded.')
        return entry

    def confirm(self, message):
        if not sys.stdin.isatty():
            raise Failure('Interactive terminal required for credential changes.', 32)
        self.action_needed(message)
        if input('Continue? [y/yes or N to cancel]: ').strip().lower() not in ('y', 'yes'):
            raise Failure('Cancelled; no reauthentication was attempted.', 32)

    def action_needed(self, message):
        self.say('ACTION NEEDED: ' + message)
        print('\n' + '=' * 78 + '\nACTION NEEDED\n' + '-' * 78 + '\n' + message + '\n' + '=' * 78 + '\n', flush=True)

    def snapshot(self):
        data = {'created_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'gh': {}, 'git': {}}
        for key in ('expiring_credentials', 'git_protocol'):
            p = self.run([self.gh, 'config', 'get', key, '--host', 'github.com'], 'Read previous CLI preference', private=True, check=False)
            data['gh'][key] = p.stdout.strip() if p.returncode == 0 else None
        for key in HELPER_KEYS:
            p = self.run([self.git, 'config', '--global', '--null', '--get-all', key], 'Read previous Git helper configuration', private=True, check=False)
            if p.returncode not in (0, 1):
                raise Failure('Could not snapshot Git helper configuration.', 20)
            data['git'][key] = p.stdout.split('\0')[:-1] if p.returncode == 0 else []
        # Keep outside shareable logs: helper definitions may embed sensitive information.
        backups = ROOT / 'backups'
        backups.mkdir(mode=0o700, exist_ok=True)
        target = backups / (self.run_dir.name + '.json')
        if self.system == 'Windows':
            who = subprocess.check_output(['whoami'], text=True).strip()
            p = subprocess.run(['icacls', str(backups), '/inheritance:r', '/grant:r', who + ':(OI)(CI)F'], capture_output=True)
            if p.returncode:
                raise Failure('Could not protect configuration backups.', 10)
        with open(target, 'x', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        self.say('Previous configuration saved in backups/' + target.name + '; do not share this file.')
        self.result['backup'] = target.name

    def configure(self):
        entry = self.status()
        if entry and (entry.get('state') == 'timeout' or re.search(r'(?i)timeout|connection|dial tcp|lookup |network', entry.get('error', ''))):
            raise Failure('Network error while checking existing credentials. Resolve connectivity before reauthentication.', 20)
        compliant = False
        if entry:
            try:
                validate_entry(entry, self.args.user)
                compliant = True
            except Failure:
                pass
        if not compliant:
            self.confirm('Expiring OAuth sign-in is needed. This can replace the local credential for the account you choose; no logout or server-side revocation is performed.')
        self.snapshot()
        self.run([self.gh, 'config', 'set', 'expiring_credentials', 'enabled', '--host', 'github.com'], 'Prefer expiring OAuth')
        self.run([self.gh, 'config', 'set', 'git_protocol', 'https', '--host', 'github.com'], 'Set HTTPS protocol')
        if not compliant:
            self.action_needed('Follow the GitHub CLI prompts below. If asked, choose "Set up gh as your Git credential helper (recommended)" with the arrow keys and Enter.\nNext, expect a one-time code and browser instructions. Copy the code manually; automatic clipboard copying is disabled.\nComplete sign-in and SSO in your browser. Live authentication output is not logged.\nIf no code appears within 30 seconds, press Ctrl+C and follow docs/login-hang.md.\nLogin timeout: ' + str(self.args.login_timeout) + ' seconds.')
            self.run([self.gh, 'auth', 'login', '--hostname', 'github.com', '--web', '--git-protocol', 'https', '--expiring', '--skip-ssh-key', '--clipboard=false'],
                     'Interactive OAuth login (terminal only)', interactive=True, timeout=self.args.login_timeout)
        entry = self.status()
        validate_entry(entry or {}, self.args.user)
        self.run([self.gh, 'auth', 'setup-git', '--hostname', 'github.com'], 'Configure GitHub CLI Git helper')

    def restore(self):
        if not self.args.backup:
            raise Failure('--backup is required for restore mode.', 10)
        try:
            data = json.loads(Path(self.args.backup).read_text(encoding='utf-8'))
            if set(data['gh']) != {'expiring_credentials', 'git_protocol'} or set(data['git']) != set(HELPER_KEYS):
                raise ValueError()
            if data['gh']['expiring_credentials'] not in (None, 'enabled', 'disabled') or data['gh']['git_protocol'] not in (None, 'https', 'ssh'):
                raise ValueError()
            if any(not isinstance(v, list) or any(not isinstance(x, str) or '\0' in x for x in v) for v in data['git'].values()):
                raise ValueError()
        except (OSError, ValueError, KeyError, TypeError):
            raise Failure('Invalid configuration backup. Use an original backup produced by this package.', 10) from None
        self.confirm('Restore previous CLI preferences and GitHub/Gist helper settings? Later edits to those settings will be overwritten. Installed packages and OAuth credentials will remain.')
        for key, values in data['git'].items():
            p = self.run([self.git, 'config', '--global', '--unset-all', key], 'Remove current helper setting', private=True, check=False)
            if p.returncode not in (0, 5):
                raise Failure('Could not clear a Git helper setting; restore stopped.', 20)
            for value in values:
                self.run([self.git, 'config', '--global', '--add', key, value], 'Restore previous helper setting', private=True)
        for key, value in data['gh'].items():
            self.run([self.gh, 'config', 'set', key, value or ('disabled' if key == 'expiring_credentials' else 'https'), '--host', 'github.com'],
                     'Restore previous CLI preference', private=True)
        self.result['status'] = 'CONFIGURATION_RESTORED'

    def verify(self):
        entry = self.status()
        validate_entry(entry or {}, self.args.user)
        self.result['checks']['expiring_oauth_and_keyring'] = 'PASS'
        for key, required in [('expiring_credentials', 'enabled'), ('git_protocol', 'https')]:
            p = self.run([self.gh, 'config', 'get', key, '--host', 'github.com'], 'Validate CLI ' + key, private=True)
            if p.stdout.strip() != required:
                raise Failure('Required CLI preference is missing: ' + key, 30)
        helpers = self.run([self.git, 'config', '--global', '--null', '--get-all', HELPER_KEYS[0]], 'Validate Git helper', private=True, check=False)
        values = helpers.stdout.rstrip('\0').split('\0')
        try:
            helper_words = shlex.split(values[-1][1:]) if values[-1].startswith('!') else []
        except ValueError:
            helper_words = []
        # GitHub CLI can write quoted Windows backslashes and uppercase .EXE.
        # Compare only the executable using Windows path rules; keep arguments exact.
        helper_matches = len(helper_words) == 3 and helper_words[1:] == ['auth', 'git-credential']
        if helper_matches:
            if self.system == 'Windows':
                helper_matches = (ntpath.isabs(helper_words[0]) and
                                  ntpath.normcase(ntpath.normpath(helper_words[0])) ==
                                  ntpath.normcase(ntpath.normpath(self.gh)))
            else:
                helper_matches = helper_words[0] == self.gh
        if helpers.returncode or len(values) < 2 or values[-2] != '' or not helper_matches:
            raise Failure('Expected GitHub CLI HTTPS helper configuration was not found.', 30)
        self.result['checks']['configuration'] = 'PASS'
        if not self.args.repo:
            self.result['checks']['private_repository'] = 'NOT_TESTED'
            self.result['status'] = 'SETUP_VALID_REPOSITORY_NOT_TESTED'
            return 2
        repo = self.args.repo
        p = self.run([self.gh, 'api', '--hostname', 'github.com', '--method', 'GET', 'repos/' + repo,
                      '--jq', '{private: .private, full_name: .full_name, pull: .permissions.pull}'],
                     'Read private repository metadata', private=True, check=False)
        if p.returncode:
            raise Failure('Repository API read failed. Check the name, account access, SSO authorization, VPN/IP policy, or rate limit; no PAT fallback.', 40)
        try:
            metadata = json.loads(p.stdout)
        except ValueError:
            raise Failure('Unexpected repository response.', 40) from None
        if metadata.get('private') is not True or metadata.get('pull') is not True or metadata.get('full_name', '').lower() != repo.lower():
            raise Failure('Validation requires the specified private repository with read access; redirects/renames must be supplied explicitly.', 40)
        # Reject routing and injected auth config. Never log their values.
        p = self.run([self.git, 'config', '--name-only', '--get-regexp', r'^(url\..*\.(insteadof|pushinsteadof)|http\..*extraheader|http\.extraheader|credential\..*helper)$'],
                     'Inspect Git routing and credential overrides', private=True, check=False)
        if p.returncode not in (0, 1):
            raise Failure('Unable to inspect Git routing configuration.', 40)
        # The generic helper is normal and is explicitly reset for the HTTPS
        # probe below. Reject other scoped helpers/routing overrides, not it.
        allowed_helper_keys = {'credential.helper', *(k.lower() for k in HELPER_KEYS)}
        unexpected = [key for key in p.stdout.splitlines() if key.lower() not in allowed_helper_keys]
        if unexpected:
            raise Failure('Git URL rewrites, HTTP auth headers, or additional scoped helpers require review before validation. Values were not logged.', 40)
        # Supply only gh for this probe; do not let another cached PAT satisfy the test.
        helper = '!' + shlex.quote(self.gh.replace('\\', '/')) + ' auth git-credential'
        env = self.env.copy()
        env['GIT_TERMINAL_PROMPT'] = '0'
        p = self.run([self.git, '-c', 'credential.helper=', '-c', 'credential.https://github.com.helper=',
                      '-c', 'credential.https://github.com.helper=' + helper,
                      '-c', 'http.followRedirects=false', 'ls-remote', 'https://github.com/' + repo + '.git'],
                     'Read-only Git HTTPS probe (references omitted)', env=env, private=True, check=False)
        if p.returncode:
            raise Failure('Git HTTPS read failed. Check SSO, proxy, VPN and repository access. See troubleshooting.', 40)
        self.result['checks']['private_repository_api'] = 'PASS'
        self.result['checks']['private_repository_git_https'] = 'PASS'
        self.result['status'] = 'PASS'
        return 0

    def finish(self, code):
        self.result['exit_code'] = code
        self.result['completed_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        (self.run_dir / 'result.json').write_text(json.dumps(self.result, indent=2) + '\n', encoding='utf-8')
        self.say('RESULT ' + self.result['status'] + ' (exit ' + str(code) + ')')
        if self.lock_path:
            try:
                removed = prune_run_logs(self.run_dir.parent, self.run_dir)
                self.say('Log retention: removed ' + str(removed) + ' older completed runs.')
            except OSError:
                self.say('WARNING Log retention cleanup could not complete.')
                print('Note: old-log cleanup could not complete. Log: ' + (self.run_dir / 'setup.log').as_uri(), flush=True)
        if code == 0:
            print('RESULT ' + self.result['status'] + ' (exit 0)', flush=True)
            auth = self.result.get('authentication', {})
            if auth.get('login') and auth.get('tokenExpiresAt'):
                print('Account: ' + auth['login'] + ' | Access token expires: ' + auth['tokenExpiresAt'], flush=True)
        elif self.result['status'] == 'SETUP_VALID_REPOSITORY_NOT_TESTED':
            print('Setup validated. Repository access was not tested; rerun with --repo OWNER/REPO (exit 2).', flush=True)
        else:
            print('ERROR: ' + redact(self.result.get('reason', 'Run cancelled.' if code == 130 else 'Setup did not complete.')) + '\nExit code: ' + str(code), flush=True)
            print('Log: ' + str(self.run_dir / 'setup.log') + '\nOpen log: ' + (self.run_dir / 'setup.log').as_uri(), flush=True)
        self.log.close()
        self.work.cleanup()
        if self.lock_path:
            self.lock_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['install', 'configure', 'verify', 'restore'], default='install')
    parser.add_argument('--repo', help='Private OWNER/REPO for read-only API and HTTPS validation')
    parser.add_argument('--user', help='Expected GitHub username')
    parser.add_argument('--upgrade', action='store_true', help='Request current packages even if minimum versions are met')
    parser.add_argument('--log-dir', default=str(ROOT / 'logs'))
    parser.add_argument('--backup', help='Configuration backup JSON for --mode restore')
    parser.add_argument('--login-timeout', type=int, default=300, help='Browser login timeout in seconds (60-1800; default 300)')
    args = parser.parse_args()
    if not 60 <= args.login_timeout <= 1800:
        parser.error('--login-timeout must be between 60 and 1800 seconds')
    if args.repo and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+', args.repo):
        parser.error('--repo must be OWNER/REPO, not a URL')
    if args.user and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*', args.user):
        parser.error('--user must be a GitHub username')
    os.umask(0o077)
    app = None
    code = 1
    try:
        app = Setup(args)
        app.preflight()
        if args.mode == 'install':
            app.install()
        app.prerequisites()
        if args.mode == 'restore':
            app.restore()
            code = 0
        else:
            if args.mode != 'verify':
                app.configure()
            code = app.verify()
    except Failure as exc:
        code = exc.code
        if app:
            app.result['status'] = 'FAILED'
            app.result['reason'] = str(exc)
            app.say('ERROR ' + str(exc))
        else:
            print(str(exc), file=sys.stderr)
    except KeyboardInterrupt:
        code = 130
        if app:
            app.result['status'] = 'CANCELLED'
            app.result['reason'] = 'Cancelled by user. Completed changes remain; rerun when ready.'
            app.say('Cancelled by user. Completed package/configuration changes remain; rerun safely.')
    except Exception as exc:
        code = 1
        # No raw exception text: it may contain credentials, URLs, or response bodies.
        if app:
            app.result['status'] = 'FAILED'
            app.result['reason'] = 'Unexpected ' + type(exc).__name__ + '. See the log and troubleshooting guide.'
            app.say('Unexpected ' + type(exc).__name__ + '. See troubleshooting; no credential details logged.')
        else:
            print('Cannot initialize setup: ' + type(exc).__name__, file=sys.stderr)
    finally:
        if app:
            app.finish(code)
    return code


if __name__ == '__main__':
    sys.exit(main())
