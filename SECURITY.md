# Security policy

## Report a vulnerability

Please **don't open a public issue**. Use GitHub's private reporting:
**[Report a vulnerability](https://github.com/gsutay/gh-cli-oauth-setup/security/advisories/new)**
(repository **Security** tab → **Report a vulnerability**).

Include the package version, OS, the step that misbehaved, and how to reproduce it. You'll get an
acknowledgement within a few days. Fixes ship as a new release, with a GitHub security advisory when
users need to act.

In scope: the engine, launchers and build scripts, the release packages, and the security guidance
in the documentation. The package covers interactive workstation access, not CI or service
identities: see [security boundaries](docs/shared/security-boundaries.md).

## Never share

Tokens, device codes, private repository content, full credential configuration, files from
`backups/`, or unredacted `setup.log` / `result.json`. Logs are redacted, but check them before
attaching them anywhere.

## Supported versions

Only the latest release is supported.
