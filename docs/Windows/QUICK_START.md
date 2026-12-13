# QUICK START — Windows

This package installs or upgrades GitHub CLI and Git, configures expiring OAuth authentication, and verifies private-repository access without asking you to create a PAT. It checks credential expiry, secure OS storage, and Git HTTPS integration, with concise results and limited diagnostic logs.

**Replace every `<variable_name>` with your value, including removing the angle brackets, before running a command.** Keep the surrounding quotes. Run only the entry for the action you need; do not execute this document from top to bottom.

## Placeholder legend

| Placeholder | Meaning | Example |
|---|---|---|
| `<package_dir>` | Extracted Windows folder containing the installer | `C:\Users\you\Downloads\Windows` |
| `<owner>` | GitHub organization or repository owner | `acme` |
| `<repo>` | Private repository name, as in its GitHub URL | `private-repo-example` |
| `<github_login>` | Your GitHub username, not email | `octocat` |
| `<local_repo_dir>` | Local checkout folder; a new destination for clone | `private-repo-example-work` |
| `<backup_file>` | Exact existing configuration-backup JSON to restore | `.\backups\20261119T120000Z-example.json` |

## 1. Open the package folder

Extract the entire ZIP first. Use a normal, non-administrator **Command Prompt** for the commands below. WinGet is required. The launcher sets execution policy only in its child PowerShell process; it does not change persistent policy or override organization-managed policy. Simplified Windows launching remains pending.

```cmd
cd /d "<package_dir>"
```

The path must be the actual extracted folder, not the ZIP file. On Windows, you can instead open the Windows folder in File Explorer, type `cmd` in its address bar, and press Enter.

## 2. Install and set up

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --repo "<owner>/<repo>" --user "<github_login>"
```

Approve any package-install prompt, including a window hidden behind the terminal. If requested, enter `y`, choose the recommended Git credential helper, and complete the device-code/browser/SSO prompts. Success is `RESULT PASS (exit 0)` plus your account and expiry; the repository test is read-only. Existing compatible software and valid sessions are reused.

## 3. Update installed software

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --upgrade --repo "<owner>/<repo>" --user "<github_login>"
```

Requests the latest GitHub CLI and Git available through the supported configured package channel, then configures and verifies access. This does not download a new version of these setup scripts; extract the newer OS package separately when one is distributed.

## 4. Configure or repair authentication

Use when compatible CLI/Git are already installed, or to sign in again after logout.

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\configure-gh-auth.ps1 --repo "<owner>/<repo>" --user "<github_login>"
```

Valid sessions are reused. If sign-in is needed, the script includes `--expiring`; it does not ask for a PAT.

## 5. Verify the complete setup

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify-gh-auth.ps1 --repo "<owner>/<repo>" --user "<github_login>"
```

Checks the expected account, expiring/keyring credentials, Git helper, and private API/HTTPS access. It does not start browser login; it can renew credentials automatically when due. On failure, follow the error and log link.

## 6. Check connection status and expiry

Inspect stored expiry without triggering renewal:

```cmd
gh auth status --hostname github.com --no-refresh
```

Check status normally, allowing renewal when needed:

```cmd
gh auth status --hostname github.com
```

Confirm which account is used for API requests:

```cmd
gh api --hostname github.com user --jq .login
```

## 7. Daily use — no launch or login required

Open a terminal and run ordinary `gh` or Git HTTPS commands. After installation, open a fresh terminal if `gh` is not found; the installer can locate software even when the original terminal still has its old PATH.

View a repository and its open pull requests:

```cmd
gh repo view "<owner>/<repo>"
gh pr list --repo "<owner>/<repo>"
```

Optional: clone over HTTPS into a new local folder (writes a local checkout, not the remote repository):

```cmd
git clone "https://github.com/<owner>/<repo>.git" "<local_repo_dir>"
```

From an existing checkout, inspect local status or fetch remote updates:

```cmd
git -C "<local_repo_dir>" status
git -C "<local_repo_dir>" fetch
```

Fetch updates local remote-tracking references. Existing SSH remotes continue using SSH; this package does not convert them. `gh` renews expiring credentials when needed; no daily refresh script is required.

## 8. Finish work / exit

Each command exits on completion. Close the terminal, or run:

```cmd
exit
```

This closes the shell, not your GitHub authentication. Press `q` to leave a pager, or Ctrl+C to interrupt a running command. Completed installation/configuration changes remain after cancellation.

## 9. Sign out locally / sign in again

Only when you intentionally want to remove this account's saved local sign-in:

```cmd
gh auth logout --hostname github.com --user "<github_login>"
```

Logout does not revoke the server-side credential. To reconnect, return to the package folder and run the **Configure** command in step 4; complete browser authorization if requested.

## 10. Expire authentication / revoke access

There is no supported `gh` command in this workflow to shorten the issued token lifetime or force natural expiry immediately. Expiry is controlled by GitHub; logout and revocation are different actions.

For an intentional server-side revocation, open [GitHub application settings](https://github.com/settings/applications), select **GitHub CLI**, and choose **Revoke Access**. This affects GitHub CLI authorizations across your devices; it is not a routine daily step or an automatic-renewal test. Afterward, use step 4 to reauthenticate as needed.

To test normal renewal later, note the expiry from step 6, then run step 5 after that time and check that access passes with a later expiry and no browser sign-in. Do not change the system clock or credential files. `gh auth refresh` manages authorization scopes; it is not a force-expiry command.

## 11. Restore previous configuration

Optional recovery: choose the backup from **before** the change you want to undo. This overwrites the relevant CLI preferences/Git helper settings, but does not restore old credentials, revoke OAuth access, or uninstall software. It may restore a non-expiring preference; review the confirmation.

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\lib\Launch-GhSetup.ps1 --mode restore --backup "<backup_file>"
```

See [recovery details](rollback.md). Do not share backup files; helper definitions can contain sensitive information.

## 12. Retire / uninstall

If retiring the setup, restore the intended prior helper configuration (step 11) while `gh` is still installed, then sign out locally if desired (step 9). Uninstalling the CLI alone does not revoke its credentials or safely clean up Git helper configuration.

For the WinGet installation:

```cmd
winget uninstall --id GitHub.cli --exact
```

These commands remove GitHub CLI only. Retain Git/Python if other tools use them. Follow your IT deployment process for managed installations; see the recovery guide for package-source cleanup. The extracted package can be removed after retaining any needed logs/backups.

## Help and diagnostics

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --help
```

Errors include a log path. Logs exist only during package runs; normal daily GitHub activity is not recorded. Keep device codes, tokens, credential files and backups out of support messages.

See [user guide](windows.md), [troubleshooting](../shared/troubleshooting.md), and [validation status](../shared/validation-results.md).

Reference: [GitHub authentication](https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli), [logout and revocation](https://cli.github.com/manual/gh_auth_logout), [scope refresh](https://cli.github.com/manual/gh_auth_refresh). Commands and package behavior reviewed 2026-11-19.
