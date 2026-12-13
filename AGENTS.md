# AGENTS.md

Instructions for AI coding agents (Claude Code, Copilot, Codex, Cursor and others) and for people
working in this repository. `CLAUDE.md` points here, so this is the single source of truth.

## Purpose

Cross-platform workstation setup that moves developers from personal access tokens (PATs) to
expiring GitHub CLI OAuth stored in the OS keyring, then proves private-repository access. One
Python engine, thin Bash/PowerShell launchers, and a build that produces standalone Linux, macOS and
Windows packages. Overview: [README](README.md). Design: [technical notes](docs/shared/technical-notes.md).
Limits: [security boundaries](docs/shared/security-boundaries.md).

## Before you start

1. Read [docs/dev/STATUS.md](docs/dev/STATUS.md) for current state, decisions and gotchas.
2. Update it before you stop or when a unit of work is done.

## Layout

See [docs/development/repository-layout.md](docs/development/repository-layout.md). The essentials:

| Path | Purpose |
|---|---|
| `src/shared/setup.py` | The engine: preflight, install, configure, verify, restore, logging, retention |
| `src/posix/`, `src/Linux/`, `src/Mac/`, `src/Windows/` | Launchers; `launch.sh` and `Launch-GhSetup.ps1` bootstrap Python |
| `scripts/build.py`, `scripts/check.py` | Build standalone OS packages into `build/` and `dist/`; validate them |
| `tests/test_setup.py` | Engine regression tests (mocked `gh`/`git`, no network) |
| `tests/smoke_launchers.py` | Bash-to-engine smoke test with mock executables (Linux/macOS) |
| `docs/<OS>/` | User quick starts and manuals; `docs/shared/` is copied into every package |
| `packaging/templates/` | Per-OS package README templates (`{{VERSION}}` replaced at build) |

## Commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v   # engine tests (any OS)
python3 -m pip install -r requirements-build.txt           # once, for building
python3 scripts/build.py && python3 scripts/check.py       # build and validate packages
python3 tests/smoke_launchers.py build/Linux                # Linux/macOS only
ruff check src scripts tests                                # lint (config: ruff.toml)
shellcheck --severity=warning src/posix/*.sh src/Linux/*.sh src/Mac/*.sh
actionlint                                                  # workflow changes
```

**Never run the installers or `src/shared/setup.py` itself from an agent.** They install software,
change global Git and GitHub CLI configuration, and start a real browser sign-in. Use the unit
tests, which mock all of that.

## Invariants: never break these

- Never read, print, log or store token material. No `gh auth token`, `--show-token`,
  `--with-token` or `--insecure-storage`. Validate from `gh auth status --json hosts` metadata only.
- Login always uses `--web --expiring --git-protocol https --skip-ssh-key --clipboard=false`.
- Interactive sign-in output stays on the terminal (never captured, never logged). No shell
  tracing or PowerShell transcripts around sign-in.
- Captured output goes through `redact()` before it reaches a log. Add a test with a sentinel value
  for any new captured output.
- Conflicting environment overrides are refused by name, never silently removed, and their values
  are never shown.
- The repository probe uses only the GitHub CLI credential helper and is read-only.
- No PAT fallback, no credential revocation, no organization policy changes.
- Log retention only deletes recognized, completed run directories it created; never follows symlinks.
- The runtime uses only the Python standard library and supports Python 3.9+ (macOS's built-in
  `python3` is 3.9).
- Shared docs in `docs/shared/` are copied into packages: their links must work both in the
  repository and inside a package (`scripts/check.py` checks both).
- Read and write text with `encoding='utf-8'`; generated files use LF line endings.
- Every GitHub Action is pinned to a full commit SHA with a version comment.

## Conventions

- Branch and open a pull request; CI must pass on all three OSes.
- Be honest about validation: mocked or CI results are never described as native acceptance.
- User-facing errors say what happened, why, and the next step; exit codes are documented in the
  package README templates.
- Example names are obviously fake: `acme`, `private-repo-example`, `octocat`.
