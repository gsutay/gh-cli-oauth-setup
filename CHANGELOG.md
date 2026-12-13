# Changelog

All notable changes. Versions before 0.2.0 were pilot builds used inside a private GitHub Enterprise
Cloud enterprise; 0.2.0 is the first public release.

## 0.2.0: first public release

The authentication behavior is unchanged from 0.1.4.

- **Public, MIT-licensed** at `gsutay/gh-cli-oauth-setup`. README download links use
  `releases/latest/download/...`, so they always serve the newest stable release.
- **Automated, attested releases:** pushing a version tag builds the packages in GitHub Actions,
  runs every check, creates build provenance attestations and publishes the release.
  Pre-release versions (with a hyphen) are marked as such.
- **CI:** unit tests on Linux, macOS and Windows (Python 3.9 and 3.13); build, package checks,
  launcher smoke tests and a reproducible-build check on Linux and macOS; `ruff`, `shellcheck`,
  `actionlint` and PowerShell parsing.
- **Fixes:** `result.json` now reports the real package version (it was fixed at `0.1.3-pilot`).
  The build, package checks and engine read and write text as UTF-8 with LF line endings, so they
  work on Windows and a Windows build matches a Linux build. Two tests that failed on Windows (a
  POSIX-only patch and symlink creation without privileges) now run there.
- **Docs:** README for new readers, security boundaries, acceptance checklist and validation status
  for public use, AGENTS.md, CLAUDE.md, llms.txt, docs/using-with-ai.md, docs/dev/STATUS.md, issue
  templates (including one for native acceptance results), and a private vulnerability reporting policy.
- Example placeholders use obviously fake names (`acme`, `private-repo-example`, `octocat`).

## 0.1.7-pilot

- Establish user-first repository landing page and platform quick starts.
- Maintain shared runtime and POSIX launchers once; build standalone OS packages.
- Add build validation, CI, contribution guidance and release checklist.
- No authentication runtime changes from v0.1.4.


## 0.1.6 pilot

- Add OS-specific QUICK START in HTML and Markdown, with placeholder legends and full lifecycle commands.
- Link each README to its quick start; no runtime changes.

## 0.1.5 pilot

- Split deliverables into standalone Linux, Mac and Windows folders and individual ZIPs.
- Replicate shared engine, tests and support documentation in each folder.
- Include only the intended OS installer, launcher and user manual.
- Tailor entry pages and recovery commands; retain v0.1.4 runtime behavior.
- Update evidence to include the reported successful Linux and Windows pilots.

## 0.1.4 pilot

Fix Windows helper validation for quoted backslash paths and case differences such as gh.EXE. Still require the expected executable, exact arguments, and the helper reset. All 37 automated tests and shell launcher smoke tests pass. Native Windows full verification remains pending. No launcher changes are included in this focused patch.

## 0.1.3 pilot

- Send routine step output to logs only; keep essential instructions and final results visible.
- Show the error reason and a local log link on failure.
- Retain one installation run, ten combined configure/verify runs and one restore run; include failed completed attempts.
- Keep latest-only bootstrap and login diagnostics; cap setup.log at 2 MiB.
- Preserve unrelated/incomplete data, symlinks, configuration backups and other extracted folders.
- Add quiet-output, redaction-compatible log-size and retention regression tests.


## 0.1.2 pilot

- Fix a false positive: allow the generic credential.helper entry, which the HTTPS probe explicitly resets.
- Preserve rejection of other scoped helper and routing overrides.
- Add regression tests using the five setting names reported from a pilot workstation.
- 26 offline tests and launcher smoke tests pass; native HTTPS verification still requires rerun.


## 0.1.1 pilot

- Accept case-insensitive y/yes confirmations, with whitespace trimmed.
- Add bordered ACTION NEEDED instructions before confirmation and browser login.
- Disable automatic clipboard copying during OAuth login; retain explicit --expiring.
- Set a configurable five-minute login timeout.
- Add read-only Linux login-hang diagnostics and a triage guide.
- 24 offline tests and launcher smoke tests pass. Native hang root cause remains unconfirmed.
