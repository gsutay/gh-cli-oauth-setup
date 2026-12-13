# Acceptance checklist

Native checks that need a real workstation and a real person signing in. The offline tests and CI
(see [validation status](validation-results.md)) are not substitutes for these. Contributions of
results, especially from macOS, are welcome: open an issue with the case, platform and outcome.

| Platform | Current status |
|---|---|
| Linux laptops (Ubuntu/Fedora) | Setup and repeated access verification passed; other cases pending |
| Windows 11 | OAuth sign-in, keyring storage and access verification passed; other cases pending |
| macOS | Setup, sign-in and access verification passed for several users; other cases pending |

Record the OS release, architecture, shell, Python/Git/CLI versions, package manager, run ID and result for each case. Do not record credential values or device codes. Use an existing private repo with read permission; no special content is required.

| Case | Expected outcome | Record |
|---|---|---|
| New installation or below-minimum CLI | Installs through intended manager; actual PATH version passes | Pending |
| Already compatible installation | No unnecessary reinstall; same executable path reported | Pending |
| Git version below 2.46 | Upgrade if available, otherwise actionable failure | Pending |
| Existing non-expiring OAuth or PAT-based CLI login | Confirmation before replacement; explicit expiring OAuth login | Pending |
| Existing valid expiring session | No login prompt; retained active identity | Pending |
| Wrong expected `--user` | No PASS; account mismatch explained | Pending |
| `GH_TOKEN`/`GITHUB_TOKEN` override | Stops, names variable only, never prints value | Pending |
| Unlocked OS keyring | Secure storage reported; no plaintext credential location | Pending |
| Keyring unavailable (controlled disposable profile only) | Exit 31; cleanup instructions followed | Pending |
| Organization SSO required | Browser SSO completed; private API and Git checks pass | Pending |
| Repository read allowed | API GET and Git `ls-remote` pass; repo unchanged | Pending |
| Public repository specified | Rejected; cannot stand in for private-access test | Pending |
| Private repository access denied | Exit 40; no PAT fallback or write attempt | Pending |
| Git URL rewrite or scoped alternate helper | Review required; no misleading HTTPS result | Pending |
| Network interrupted | Actionable error/timeout; no false success | Pending |
| User cancels browser sign-in | Nonzero result; existing completed changes documented | Pending |
| No `--repo` | Exit 2, repository explicitly NOT_TESTED | Pending |
| Run verification after access-token expiry | CLI refresh succeeds and reports a new future expiry | Pending |
| Configuration restore | Only scoped helper/preferences restored; OAuth session/packages remain | Pending |
| Logs | Expected output captured; no tokens/device codes/refs; permissions appropriate | Pending |

For auto-refresh, record expiry metadata before and after a normal verification run when the access token is due for refresh. Do not edit credential files, artificially manipulate the system clock, or expose tokens to force this test.

## Suggested sequence

1. Start on one Linux laptop with an existing private repository and `--user` specified.
2. Review `setup.log` and `result.json`; fix any prerequisite issues.
3. Re-run verification to confirm repeatability.
4. Repeat on Windows 11, including a new PowerShell session after installation.
5. Repeat on macOS (Intel and Apple Silicon where available).
6. Record outcomes against the [security boundaries](security-boundaries.md) before describing a platform as ready.

A platform is rollout-ready only after its required native cases pass and remaining exceptions have an owner. Do not infer all platforms are ready from one Linux pass.
