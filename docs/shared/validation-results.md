# Validation status

| Area | Evidence | Remaining work |
|---|---|---|
| Linux | Native setup and repeated API and Git HTTPS verification passed on real workstations | Remaining [acceptance cases](acceptance-checklist.md) |
| Windows 11 | Native OAuth sign-in, keyring storage and full verification passed (after the v0.1.4 helper-path fix) | Simplified launch command; remaining acceptance cases |
| macOS | Native setup, sign-in and access verification passed for several users, with only minor suggestions in feedback; engine tests and launcher smoke tests also run in CI on macOS | Remaining acceptance cases |
| Automatic renewal | Expiring, refreshable credentials confirmed | Observe a renewal after a real access-token expiry |
| Offline suite | Unit tests run in CI on Linux, macOS and Windows (Python 3.9 and 3.13) | Not a substitute for native tests |
| Packaging | Reproducible build; link, shell-syntax, version and checksum checks on every CI run; release assets carry build provenance attestations | None |

A platform counts as ready only after its native cases pass. Don't infer that all platforms are
ready from one platform's pass.
