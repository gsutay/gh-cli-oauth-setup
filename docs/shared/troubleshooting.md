# Troubleshooting

Always start with the last `ERROR` line and `result.json`. Rerun after fixing the cause. The scripts preserve completed package/configuration changes on failure; they do not claim transactional rollback.

| Symptom / exit | What it means | Action |
|---|---|---|
| 10: root/elevated shell | Credentials would be configured for the wrong security context | Use your normal desktop terminal; allow only package-install escalation |
| 10: Python unavailable/too old | Shared engine cannot run | Install approved Python 3.9+ and correct PATH; Windows launcher tries Python 3.13 if absent |
| 10: WinGet/Homebrew absent | Supported package manager unavailable | Install through IT or the official platform process |
| 11: token environment override | CLI could use a PAT or other unmanaged token | Unset the named variable and review its persistent source; do not print its value |
| 11: debug/routing overrides | Could leak credentials or redirect authentication | Remove the named override for this terminal and review its source; do not disable TLS validation |
| 12: CLI or Git too old | Wrong PATH or repository version below package minimum | Check `gh --version`, `git --version`, `command -v` (Unix) or `Get-Command` (Windows); obtain an approved newer package |
| 20: timeout/network | VPN, proxy, firewall, DNS, or package lock problem | Resolve the underlying condition, wait for another package operation to finish, then rerun; do not delete package-manager lock files |
| 21: key checksum mismatch | Upstream signing key changed or unexpected content downloaded | Stop. Maintainer must verify the current official key before updating the bundled checksum |
| 30: active account mismatch | Browser authorized a different GitHub account | Review `gh auth status --hostname github.com`; select the intended account with `gh auth switch --hostname github.com --user LOGIN`, then rerun |
| 30: non-refreshable credential | Server did not issue expiring credentials, or old auth remains active | Rerun configuration; explicit `--expiring` is used. If still rejected, escalate; no PAT fallback |
| 31: secure storage unconfirmed | Credential came from plaintext or an unknown source | Unlock/configure desktop keyring/Credential Manager/Keychain; follow cleanup below and rerun |
| 32: no terminal/cancelled | Interactive credential replacement not approved | Run directly from an interactive terminal; type `y` or `yes` only for the intended account |
| 40: private repo API failure | Wrong name, wrong account, missing read permission, SSO/IP policy, or rate limit | Confirm private repository access in your browser with the same account; finish SSO, connect required VPN, and rerun. Do not repeatedly retry a policy denial |
| 40: Git routing conflict | URL rewrites, auth headers or scoped helpers may redirect/use other credentials | Ask support to inspect your Git configuration privately. Do not paste full Git config into a ticket |
| 40: Git HTTPS failure | Git cannot access the repo through CLI OAuth | Check SSO/network/TLS configuration and repo permissions; no writes are required |
| Exit 2 / repository not tested | No `--repo` provided | Rerun verification with a private repository |

## Plaintext fallback cleanup

GitHub CLI can fall back to a plaintext credentials file when the OS secure store is unavailable. The package does not request that behavior and refuses to pass it, but cannot prevent the CLI from doing it during login.

1. Review `gh auth status --hostname github.com` **without** `--show-token` to identify the affected account/storage location. Do not share raw credential files.
2. If the just-created credential was stored insecurely, remove that local login intentionally:

```text
gh auth logout --hostname github.com --user YOUR_GITHUB_LOGIN
```

3. Fix/unlock the OS credential store, then rerun configuration. Logout removes local authentication; it does not revoke the server-side OAuth authorization or restore your prior PAT. If you suspect the plaintext file was exposed, ask security to coordinate revocation; revoking the GitHub CLI OAuth app can affect other devices.

## SSO access

OAuth browser authorization and organization SAML authorization are distinct checks. Follow the organization's SSO entry point and any GitHub authorization prompts. Confirm the GitHub CLI app is allowed for your organization. A successful identity login alone does not prove private repository access.

## Safe support bundle

Provide the OS/version/architecture, the run's `setup.log` and `result.json`, and a short description of the failing step. Review logs before sharing: usernames, paths and package/network diagnostics can still be sensitive. Never attach `backups/`, `hosts.yml`, credential-store exports, device codes, PATs, or raw `gh auth token` output.

## Concurrent or interrupted runs

The engine uses `.gh-workstation-setup.lock` in your home directory to avoid concurrent configuration changes across copies of this package. A normal completion removes it. After a force-killed process, a stale lock can remain. Check the PID recorded in that file and confirm that the setup process is no longer running before manually removing the lock. Do not delete it while another setup is active.
