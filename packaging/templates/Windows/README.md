# GitHub CLI OAuth setup — Windows — {{VERSION}}

**Start with [QUICK START](QUICK_START.html)** ([Markdown](QUICK_START.md)): setup, daily use, expiry, sign-out and recovery commands.


This folder is a complete standalone package. Copy or distribute the entire **Windows** folder; no sibling OS folder or external shared folder is required. GitHub CLI, Git, Python and supported package-manager downloads still require the documented prerequisites and network access.

## Start here

1. Extract the ZIP fully and open this Windows folder.
2. Read the [Windows user guide](docs/windows.html) ([Markdown](docs/windows.md)).
3. Open a terminal in this folder and run the command below, replacing both placeholders.

Use a normal, non-administrator Command Prompt or PowerShell. WinGet is required. The launch command uses a process-only execution-policy setting; organization-managed policy still takes precedence. Simplified Windows launching remains pending.

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

`OWNER/PRIVATE_REPO` is an existing private repository the user can read. `YOUR_GITHUB_LOGIN` is the expected GitHub username. The test does not write repository data. Complete any installer approval and browser/SSO prompts; check for a hidden approval window if installation appears to pause.

## Verify an existing setup

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify-gh-auth.ps1 --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

Verification does not initiate browser sign-in. A successful result reports `RESULT PASS (exit 0)`, the account and access-token expiry.

## Package contents

| Location | Contents |
|---|---|
| Top level | This OS's installation, configuration and verification entry points; README; changelog; checksums |
| lib/ | Local copy of the shared Python engine and this OS's bootstrap launcher |
| docs/ | This OS's user manual, shared troubleshooting, recovery, engineering and security boundaries, validation status and flow diagram |
| tests/ | Shared offline regression tests and applicable launcher smoke test |
| logs/ and backups/ | Created locally when scripts run; not included in the distributed ZIP |

## Status

Native Windows 11 OAuth sign-in, keyring storage and full access verification have passed on real workstations. Observing automatic renewal after a real token expiry, and some edge-case acceptance checks, are still pending. See [validation status](docs/validation-results.md).

## Options

All entry points accept these options after the script name:

| Option | Meaning |
|---|---|
| `--repo OWNER/REPO` | Private repository for read-only verification; strongly recommended |
| `--user LOGIN` | Require this active GitHub username; recommended |
| `--upgrade` | Request software upgrades in install mode, even when minimums are met |
| `--log-dir PATH` | Parent for a unique run subdirectory; defaults to `logs/` next to the scripts |
| `--login-timeout SECONDS` | Total interactive login limit, 60–1800 seconds; default 300 |
| `--help` | Show engine options |

Without `--repo`, successful workstation validation returns **exit 2**, `SETUP_VALID_REPOSITORY_NOT_TESTED`, not full success. No server-side policy enforcement is implied by `PASS`.

## Results and logs

Routine command output, timestamps, START/END records, versions and successful intermediate checks go only to the log. The terminal shows a short start message, installation progress notices when necessary, action prompts, and the final result/account/expiry. The native GitHub CLI login prompts stay live; they are not captured or rewritten.

On failure, the terminal shows the reason, exit code, full log path and a local `file:///` link. Successful runs do not print log paths. Each run still has `setup.log` and `result.json` in a unique timestamped directory under `logs/` (or `--log-dir`).

| Data | Retention |
|---|---|
| Installation runs | Latest completed run only, including a failed attempt |
| Configure and verify runs | Latest 10 completed runs combined, including failed attempts |
| Restore runs | Latest completed run only |
| Python bootstrap diagnostics | Latest file only |
| Explicit Linux login diagnostics | Latest file only |
| Per-run setup.log | Maximum 2 MiB; oldest text trimmed if needed |
| Configuration backups | Separate under `backups/`; not logs and not automatically deleted |

Cleanup runs at completion while the package owns its run lock. It recognizes legacy timestamped package runs in the same log directory. Incomplete/unrecognized directories, symlinks, files placed there by the user, and sibling extracted package folders are not deleted. Bootstrap/diagnostic launchers also replace their own older logs when invoked. If the lock cannot be acquired, no engine log cleanup is attempted. Cleanup failures show a warning and log link without changing authentication results.

**There is no background logging.** Logging exists only while an installer, configure, verify, restore or explicit diagnostic script runs. Normal later `gh`, Git, browser and repository activity are not monitored. A “connection” here means a configure/verify script invocation, not every GitHub request or token refresh.

Logs contain script steps, redacted noninteractive command output, exit codes and selected validation metadata. Raw authentication output, tokens, refresh tokens, device codes, raw repository responses, Git reference lists and helper values are excluded. The scripts never invoke `gh auth token`, `--show-token`, `--with-token`, or `--insecure-storage`. Do not enable shell tracing, PowerShell transcripts or external terminal recording during sign-in.

| Exit | Meaning |
|---|---|
| 0 | Full validation passed, or explicitly requested configuration restore completed |
| 1 | Unexpected failure; consult log |
| 2 | Workstation checks passed; repository not tested (or invalid command arguments; read console) |
| 10 | Prerequisite, platform, privilege or launcher problem |
| 11 | Conflicting environment/configuration override |
| 12 | Software version or feature requirement unmet |
| 20 | Command, network or timeout failure |
| 21 | Downloaded signing-key checksum mismatch; maintainer review required |
| 30 | Authentication, expiration, account or helper validation failed |
| 31 | OS secure credential storage not confirmed |
| 32 | Credential change cancelled or interactive terminal missing |
| 40 | Repository API/HTTPS access or Git routing validation failed |
| 130 | User interrupted the run |

See [troubleshooting](docs/troubleshooting.md), [rollback](docs/rollback.md), and [local validation results](docs/validation-results.md).

For a pause before the device code appears, see [login-hang triage](docs/login-hang.md) and run `bash ./diagnose-login-linux.sh`.
