# Development status

Current state, decisions and gotchas for whoever works on this repository next, person or AI
agent. Read before starting; update before stopping. History lives in Git and the
[CHANGELOG](../../CHANGELOG.md).

## Current state

- **0.2.0 is the first public release.** Authentication behavior is unchanged since 0.1.4.
- **Native validation** (from private pilots): Linux and Windows 11 setup, sign-in and repeated
  access verification passed on real workstations. macOS has CI coverage with mocked tools only.
  Details: [validation status](../shared/validation-results.md).
- **Pending:** native macOS acceptance; observing a real automatic token renewal; a simpler Windows
  launch command (today it needs `powershell.exe -ExecutionPolicy Bypass -File ...`).

## Decisions

- **Python engine, thin launchers.** One standard-library engine keeps the security checks
  identical on every OS; launchers only find or bootstrap Python. Python 3.9+ because macOS ships 3.9.
- **Expiring OAuth via GitHub CLI, not a custom OAuth app.** GitHub CLI already does device/web
  flow, refresh and keyring storage; the package configures and verifies it instead of
  reimplementing any of it.
- **Validate from metadata, never tokens.** `gh auth status --json hosts` provides state, login,
  `refreshable`, expiry and `tokenSource`; that is enough to prove the required properties.
- **Prove access with the gh helper only.** The Git probe resets all helpers so a cached PAT can't
  produce a false pass.
- **Refuse, don't repair, conflicting configuration.** Silently unsetting `GH_TOKEN` and similar
  would make the run pass while the user's real shell stays non-compliant.
- **Backups before credential changes; restore mode** puts back only the preferences and Git
  helper keys the package touches.
- **Standalone OS packages from one source.** Users download one ZIP and never need the repository.
  Asset names are fixed so `releases/latest/download/...` links never break.
- **Releases are built and attested in GitHub Actions** from the tagged commit; nothing is uploaded
  by hand.
- **Signing-key pinning.** The official GitHub CLI APT/RPM signing keys are verified by SHA-256
  (`KEY_HASHES` in the engine). If GitHub rotates them, installation stops with exit 21 until a
  maintainer verifies the rotation and updates the hashes.

## Roadmap

- Native macOS acceptance (help wanted).
- A simpler Windows launcher (for example a signed `.cmd` wrapper).
- GitHub Enterprise Server support (today the host is fixed to `github.com`).
- Optional organization policy check after setup, read-only, for administrators.

## Gotchas

- The engine runs from an empty temporary directory so repository-local Git config can't affect
  the probe.
- `gh auth status --json` can exit 0 despite authentication errors; never trust the exit code alone.
- On Ubuntu 24.04 and older enterprise distributions, the distro Git can be below 2.46; the
  installer stops rather than adding third-party sources.
- WinGet returns a nonzero "update not applicable" code (`0x8A15002B`) when nothing needs
  upgrading; it is treated as success.
- In the repository (not a package), `src/shared/setup.py` reads `VERSION` from the repository
  root; in a package, from next to `lib/`.
- The launcher smoke test uses executable shims with a shebang, so it runs on Linux and macOS only.
- Creating symlinks on Windows needs Developer Mode or admin rights; the retention test skips its
  symlink assertion when it can't create one.
