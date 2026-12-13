# Security boundaries and limitations

What this package does and does not guarantee. Read this before presenting it to a security team
or describing it as a control.

## Objective

Replace personal access tokens (PATs) for **interactive** developer access to GitHub with
automatically refreshed, **expiring** GitHub CLI OAuth credentials stored in the operating system's
secure credential store. Organization-level PAT policies (for example, blocking classic PATs or
capping fine-grained PAT lifetimes) are configured separately by organization owners in GitHub.
The scripts don't inspect or change those policies and can't certify that they are enforced.

## The key limitation

**The scripts establish and validate the workstation configuration, but can't prevent users from
later changing it or running authentication commands themselves.** Explicit `--expiring`, a saved
default preference and post-login validation make accidental omission unlikely; they are not
organization-enforced OAuth expiration controls. Pair the package with organization PAT policies
for enforcement.

## Boundaries

| Item | Boundary |
|---|---|
| OAuth expiry | GitHub sets the token lifetime; the scripts can't choose a duration |
| Existing PATs | Migrating a workstation doesn't revoke existing PATs or retire their other consumers |
| Active account only | Validation concerns the active github.com account; switching accounts changes the credential in use |
| Refresh credential | A refresh token stays on the workstation; secure storage and endpoint protection still matter |
| Plaintext fallback | GitHub CLI can fall back to a plaintext file during login; the package detects this, fails, and gives cleanup steps |
| Enforcement | Configuration is user-editable; a result reflects one run, not ongoing compliance |
| Git scope | The global HTTPS helper for github.com is configured; existing SSH remotes and per-repository overrides are unchanged |
| Authorization | A successful repository read doesn't prove least privilege or check every organization or repository |
| Scope of use | Interactive developer workstations only. CI and service identities need a different design, such as GitHub Apps ([github-app-ci-auth](https://github.com/gsutay/github-app-ci-auth)) |
| Evidence | Native results per platform, and observed refresh behavior, must be recorded before claiming rollout readiness ([validation status](validation-results.md)) |

Don't describe this package as enterprise enforcement, or claim that PATs are eliminated everywhere.

## What the package does to protect credentials

- Never calls `gh auth token`, `--show-token`, `--with-token` or `--insecure-storage`.
- Rejects environment overrides (`GH_TOKEN`, `GITHUB_TOKEN`, `GIT_ASKPASS`, `GIT_CONFIG_*` and
  others) by name, without printing their values, instead of silently unsetting them.
- Keeps interactive sign-in output on the terminal only; device codes are never logged.
  Clipboard copying of the device code is disabled.
- Redacts token patterns, URL credentials and authorization lines from captured command output.
- Writes logs and configuration backups to owner-only directories (`umask 077`; restricted ACLs on
  Windows) and refuses to follow symlinks during log cleanup.
- Verifies GitHub CLI's package-signing key by SHA-256 before adding the official APT or DNF
  repository, and refuses existing sources that disable signature checks.
- Proves private access with a read-only API call and `git ls-remote` that uses **only** the GitHub
  CLI credential helper, so a cached PAT in another helper can't produce a false pass.
