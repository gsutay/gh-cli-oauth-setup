# Contributing

Thanks for helping. Users should start at the [README](README.md) download table; this page is for
changes to the package. AI coding agents: read [AGENTS.md](AGENTS.md) first.

1. Fork and branch. Keep installation, authentication and documentation changes focused.
2. Edit the sources under `src/`, `docs/` or `packaging/`. Never edit the generated `build/` or `dist/`.
3. Follow [build and test](docs/development/build-and-test.md). Add regression tests for changed
   behavior. Don't present mocked checks as native acceptance.
4. Update `CHANGELOG.md` and the affected user guides. Record native results in the
   [acceptance checklist](docs/shared/acceptance-checklist.md) and
   [validation status](docs/shared/validation-results.md).
5. Open a pull request describing the user-visible result, how you validated it, and remaining
   limitations.

**Preserve these behaviors:** explicit `--expiring` sign-in, keyring checks, token-redacted
logging, read-only repository verification, and refusal (not silent removal) of conflicting
overrides. Don't introduce a PAT fallback, automatic credential revocation, or organization policy
changes.

Releases are cut by maintainers with a version tag; see [releasing](docs/development/releasing.md).

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
