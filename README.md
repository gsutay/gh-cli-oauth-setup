# gh-cli-oauth-setup

**Get developers off personal access tokens (PATs). One command per OS installs GitHub CLI and Git,
signs in with expiring OAuth stored in the OS keyring, and proves private-repository access, with
no token ever copied, pasted or logged.**

[![CI](https://github.com/gsutay/gh-cli-oauth-setup/actions/workflows/ci.yml/badge.svg)](https://github.com/gsutay/gh-cli-oauth-setup/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/gsutay/gh-cli-oauth-setup?sort=semver)](https://github.com/gsutay/gh-cli-oauth-setup/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/gsutay/gh-cli-oauth-setup/total)](https://github.com/gsutay/gh-cli-oauth-setup/releases)
[![License: MIT](https://img.shields.io/github/license/gsutay/gh-cli-oauth-setup)](LICENSE)
![Linux | macOS | Windows](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey)
![Runtime deps: none](https://img.shields.io/badge/runtime%20deps-Python%20stdlib%20only-brightgreen)
[![Stars](https://img.shields.io/github/stars/gsutay/gh-cli-oauth-setup?style=social)](https://github.com/gsutay/gh-cli-oauth-setup/stargazers)
[![clones](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/gsutay/repo-stats/main/badges/gh-cli-oauth-setup-clones.json)](https://github.com/gsutay/repo-stats)
[![views](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/gsutay/repo-stats/main/badges/gh-cli-oauth-setup-views.json)](https://github.com/gsutay/repo-stats)

> **Origin:** I built this to move engineers in a large GitHub Enterprise Cloud (GHEC) enterprise that supports five major products, on-premises
> and SaaS, plus many open-source projects, from PATs to expiring OAuth ahead of
> planned organization PAT restrictions. Engineers used it on Linux, macOS and Windows 11
> workstations; it worked in every test case, and feedback was limited to minor suggestions. This
> public version is generalized for any GitHub organization.

## Download

Each ZIP is a complete, standalone package for one OS, with HTML and Markdown guides inside.

| Your OS | Download | Read first | Native status |
|---|---|---|---|
| **Linux** (Ubuntu/Debian, Fedora/RHEL family) | [GH_CLI_Linux.zip](https://github.com/gsutay/gh-cli-oauth-setup/releases/latest/download/GH_CLI_Linux.zip) | [Quick start](docs/Linux/QUICK_START.md) | ✅ Verified |
| **Windows 11** (x64, ARM64) | [GH_CLI_Windows.zip](https://github.com/gsutay/gh-cli-oauth-setup/releases/latest/download/GH_CLI_Windows.zip) | [Quick start](docs/Windows/QUICK_START.md) | ✅ Verified |
| **macOS** (Intel, Apple Silicon) | [GH_CLI_Mac.zip](https://github.com/gsutay/gh-cli-oauth-setup/releases/latest/download/GH_CLI_Mac.zip) | [Quick start](docs/Mac/QUICK_START.md) | ✅ Verified |

Then, from the extracted folder:

```bash
bash ./install-linux.sh --repo acme/private-repo-example --user octocat     # Linux
bash ./install-macos.sh --repo acme/private-repo-example --user octocat     # macOS
```
```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --repo "acme/private-repo-example" --user "octocat"
```

Success looks like `RESULT PASS (exit 0)` with your account and token expiry. After that, plain `gh`
and `git` commands just work; there's nothing to run daily.

Every release is built by GitHub Actions from the tagged commit and carries a signed
[build provenance attestation](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations):
`gh attestation verify GH_CLI_Linux.zip --repo gsutay/gh-cli-oauth-setup`.

## Why

| | Personal access token | This setup |
|---|---|---|
| How the user gets it | Creates it in GitHub settings and copies it around | Signs in once in the browser; nothing to copy |
| Lifetime | Often months or "no expiration" | Short-lived access token, refreshed automatically by GitHub CLI |
| Where it lives | Plaintext in `.git-credentials`, shell profiles, notes | The OS keyring (Keychain, Credential Manager, Secret Service) |
| Proof it works | "It cloned, I think" | Read-only API **and** Git HTTPS checks against a private repository, using only the GitHub CLI credential |
| Works with org PAT restrictions | No | Yes |

## How it works

```mermaid
flowchart TD
  A[Preflight: no sudo/admin, no token env overrides,<br/>no custom API routing, single run lock] --> B{gh ≥ 2.103 and git ≥ 2.46?}
  B -->|No| C[Install or upgrade<br/>APT/DNF with pinned signing key · Homebrew · WinGet]
  B -->|Yes| D{Valid expiring, keyring-stored session?}
  C --> D
  D -->|No| E[Back up current settings, confirm,<br/>browser OAuth with --expiring]
  D -->|Yes| F[Configure gh as Git's HTTPS credential helper]
  E --> G[Validate: refreshable, future expiry,<br/>expected user, tokenSource = keyring]
  G --> F
  F --> H{--repo given?}
  H -->|Yes| I[Private repo API read + git ls-remote<br/>using ONLY the gh credential helper]
  H -->|No| J[Exit 2: setup valid, repository not tested]
  I --> K[RESULT PASS, or an actionable failure.<br/>Never falls back to a PAT]
```

One Python standard-library engine ([src/shared/setup.py](src/shared/setup.py)) does the work on
every OS; thin Bash and PowerShell launchers find or bootstrap Python and pick the mode. The build
copies the engine into three standalone OS packages.

## Engineering highlights

- **Never touches token material.** It never calls `gh auth token`, `--show-token`,
  `--with-token` or `--insecure-storage`, and validates sessions from GitHub CLI's structured
  status metadata only.
- **Proves access honestly.** The Git check resets every credential helper and supplies only the
  resolved `gh` executable, so a cached PAT elsewhere can't produce a false pass. URL rewrites,
  injected auth headers and redirects are rejected or disabled for the probe.
- **Refuses instead of silently "fixing".** Token environment variables, custom API routing,
  `GIT_CONFIG_*` overrides and admin/root shells stop the run, naming the variable but never its value.
- **Supply-chain care.** GitHub CLI's package-signing key is verified by pinned SHA-256 before an
  APT or DNF source is added, and existing sources that disable signature checks are refused.
  Release ZIPs are reproducible and attested.
- **Safe logs by design.** Redaction of token patterns, URL credentials and auth lines; device
  codes stay on the terminal; owner-only log and backup directories (`umask 077`, Windows ACLs);
  bounded retention that never follows symlinks or deletes files it didn't create.
- **Reversible.** Each credential change is preceded by a backup of the GitHub CLI preferences
  and Git helper settings it touches, and `--mode restore` puts them back.
- **Clear exit codes** for automation and support (0 pass, 2 repository not tested, 11 override,
  30 auth, 31 keyring, 40 access, and others), each documented in the package README.

Limits are stated plainly in [security boundaries](docs/shared/security-boundaries.md). For
example, a user can still change their own configuration later, so pair this with organization
PAT policies for enforcement.

## Documentation

| For | Read |
|---|---|
| Users | [Linux](docs/Linux/QUICK_START.md) · [macOS](docs/Mac/QUICK_START.md) · [Windows](docs/Windows/QUICK_START.md) quick starts, and OS manuals in the same folders |
| Help | [Troubleshooting](docs/shared/troubleshooting.md) · login pause: [Linux](docs/Linux/login-hang.md), [macOS](docs/Mac/login-hang.md), [Windows](docs/Windows/login-hang.md) · rollback: [Linux](docs/Linux/rollback.md), [macOS](docs/Mac/rollback.md), [Windows](docs/Windows/rollback.md) |
| Security reviewers | [Security boundaries](docs/shared/security-boundaries.md) · [Engineering design](docs/shared/technical-notes.md) · [Validation status](docs/shared/validation-results.md) · [Acceptance checklist](docs/shared/acceptance-checklist.md) |
| Maintainers | [CONTRIBUTING](CONTRIBUTING.md) · [Repository layout](docs/development/repository-layout.md) · [Build and test](docs/development/build-and-test.md) · [Releasing](docs/development/releasing.md) · [CHANGELOG](CHANGELOG.md) |
| AI agents | [AGENTS.md](AGENTS.md) (also via [CLAUDE.md](CLAUDE.md)) · [Using with AI](docs/using-with-ai.md) · [llms.txt](llms.txt) |

## Built with AI, documented for AI

I built this with an AI coding agent as a pair programmer, and wrote the docs so your agent can pick
it up just as quickly. [AGENTS.md](AGENTS.md) lists the commands, layout and the credential-safety
invariants an agent must never break. [docs/dev/STATUS.md](docs/dev/STATUS.md) records decisions
and gotchas. Clone it and ask your agent to adapt it, for example to add a Linux distribution or
your organization's SSO notes. Prompts are in [docs/using-with-ai.md](docs/using-with-ai.md).

## Usage

Downloads, stars and forks are shown live in the badges above. Clone and view traffic (which GitHub
keeps for only 14 days) is archived daily in **[gsutay/repo-stats](https://github.com/gsutay/repo-stats)**.

## Feedback welcome

Tried it on your platform? Report the outcome with the
[acceptance result](https://github.com/gsutay/gh-cli-oauth-setup/issues/new?template=acceptance_result.md)
issue template; new distributions and edge cases are especially useful.

## Related projects

- **[github-app-ci-auth](https://github.com/gsutay/github-app-ci-auth)**: the same goal for CI. It
  replaces PATs in GitHub Actions with per-team, read-only GitHub Apps.
- **[detect-secrets-enterprise](https://github.com/gsutay/detect-secrets-enterprise)**: roll out
  secret scanning with detect-secrets across an enterprise: a hash-locked developer setup for Linux,
  macOS and Windows, plus the phased rollout playbook.

## Contributing, security and license

Contributions welcome: [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately:
[SECURITY.md](SECURITY.md). [MIT License](LICENSE) © Gene Sutay.
