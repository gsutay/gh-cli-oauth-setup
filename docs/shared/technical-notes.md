# Engineering notes

## Design

One Python 3.9+ standard-library engine implements authentication, validation, process execution, logs and result reporting. Thin Bash and PowerShell launchers locate/bootstrap Python and select the operation. Python is an explicit additional dependency chosen to keep security checks consistent across OSes; no pip packages are needed at runtime.

![Setup and validation flow](setup-flow.svg)

```mermaid
flowchart TD
  A[Check workstation] --> B{Compatible tools?}
  B -->|No| C[Install or upgrade]
  B -->|Yes| D{Valid expiring session?}
  C --> D
  D -->|No| E[Confirm browser OAuth]
  D -->|Yes| F[Configure Git helper]
  E --> G[Validate expiry and keyring]
  G --> F
  F --> H{Private repository supplied?}
  H -->|Yes| I[API and HTTPS read checks]
  H -->|No| J[Partial result]
  I --> K[Pass or actionable failure]
```

## Authentication controls

- Host fixed to `github.com`; custom API routing, auth-token environment overrides and diagnostic tracing are rejected before CLI authentication.
- Login always includes `--web --expiring --git-protocol https --skip-ssh-key`.
- Set `expiring_credentials=enabled` for `github.com`; subsequent logins for that host prefer expiring credentials.
- No token extraction or token prefix inference. Validate the active account using the CLI's structured `hosts` response: success state, active account uniqueness, expected username when supplied, `refreshable=true`, a future timezone-aware access-token expiration, and `tokenSource=keyring`. If refresh-token expiry is supplied, require that it is also in the future.
- JSON-mode auth status can exit 0 despite authentication errors, so exit status alone is insufficient.
- Read-only repository test first checks private metadata and pull access, then runs `git ls-remote` with the credential-helper list reset to the resolved CLI executable. Git redirects are disabled for this test. URL rewrites, HTTP auth headers and extra scoped helper definitions are rejected conservatively. Generic cached PAT helpers cannot satisfy the explicit CLI-only probe.
- Verification runs from an empty temporary working directory, so the caller's repository-local config does not affect the probe. Existing repository-local configuration/remotes require separate review. The configured global helper is checked, but this does not audit every Git repository on the workstation.

## Software installation

| Platform | Channel | Notes |
|---|---|---|
| Debian/Ubuntu | Official CLI APT repository; distro Git/Python | Pinned signing-key SHA256; APT signature verification; retry metadata downloads |
| Fedora/RHEL family | Official CLI RPM repository; distro Git/Python | Pinned key SHA256; `gpgcheck=1`; DNF handles architecture |
| macOS | Homebrew `gh`, `git`, optional `python` | Homebrew must already be installed/approved |
| Windows | WinGet IDs `GitHub.cli`, `Git.Git`, optional `Python.Python.3.13` | Exact IDs/source; no hash-verification bypass; detect versions after installation |

Current compatible installations are reused. Explicit upgrades are opt-in. Package operations have a 30-minute timeout, normal checks 180 seconds, and browser sign-in five minutes. Timeouts stop the requested subprocess; an installer service or child may continue independently, so verify no installation is still running before retrying. Interactive login is never blindly retried. Signing-key download has at most three attempts; API policy/authorization failures are not repeatedly retried.

The installer reuses an existing official CLI package source when detected, preventing duplicate signed-by conflicts. It rejects an existing source with an explicit signature-verification bypass. Existing source health and unrelated package-source reconciliation remain with IT. If no official source is found, it adds package-owned Linux source files. A changed official signing key requires maintainer verification and a package update. The fixed hash is intentional fail-closed behavior, not an evergreen key rotation service.

## Logging and recovery

Routine terminal output is suppressed; logs store timestamped stage labels, safe captured output and exit codes. Only essential progress, action prompts and the final result are printed. Errors show the log path and local file URI. Authentication output stays on the terminal; structured responses are allow-listed into the result, rather than logged raw. Patterns for GitHub tokens, authorization lines and URL user/password pairs are redacted from ordinary captured output. This is not a general-purpose guarantee that arbitrary external package output can never contain sensitive data; reviewers should still inspect logs before sharing.

Unix creates private files under umask 077; Windows restricts engine run-directory and backup ACLs. Bootstrap logs contain package output only. Configuration snapshots are separate from shareable logs because helper definitions may embed secrets. No full `hosts.yml`, token or keyring backup is created. Failed setup does not automatically remove an account or revoke an OAuth app.

## Sources verified 2026-11-18

- [GitHub CLI expiring OAuth announcement](https://github.blog/changelog/2026-10-21-github-cli-opt-in-to-expiring-auto-refreshing-oauth-tokens/)
- [GitHub CLI authentication documentation](https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli)
- [Login command](https://cli.github.com/manual/gh_auth_login)
- [Status command and JSON behavior](https://cli.github.com/manual/gh_auth_status)
- [Config command](https://cli.github.com/manual/gh_config)
- [Official Linux installation instructions and key checksums](https://github.com/cli/cli/blob/trunk/docs/install_linux.md)
- [CLI installation channels](https://github.com/cli/cli#installation)
- [Status schema at minimum supported version](https://github.com/cli/cli/blob/v2.103.0/pkg/cmd/auth/status/status.go)
- [Status schema at v2.103.3](https://github.com/cli/cli/blob/v2.103.3/pkg/cmd/auth/status/status.go)
- [CLI secure/refreshable credential implementation](https://github.com/cli/cli/blob/v2.103.3/internal/config/refreshable.go)
- [WinGet installation options](https://learn.microsoft.com/en-us/windows/package-manager/winget/install)

GitHub controls the issued OAuth lifetimes. This package requests and validates expiring credentials; it does not set an arbitrary expiration duration. Future CLI schema/config changes require compatibility review and tests.

## Log lifecycle (0.1.3)

Only script invocations are logged; there is no daemon, shell hook, Git tracing, or ongoing usage recorder. Retain one completed installation run, ten combined configure/verify runs, and one restore run. Failed completed attempts count toward these limits. Keep only the latest package bootstrap and explicit login diagnostic. Cap setup.log at 2 MiB with a tail-preserving trim. Retention is local to the selected log directory, skips incomplete/unrecognized data and symlinks, and requires the engine run lock. Configuration backups remain separate. See README for full retention behavior.
