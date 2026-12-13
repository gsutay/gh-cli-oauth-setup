# Windows user manual

## Before you start

| Requirement | Details |
|---|---|
| Target | Windows 11; x64 or ARM64 where package publishers provide compatible installers |
| Other Windows | Windows 10 only where your organization still supports it and current WinGet/Python/Git packages support the installation; not yet tested |
| Shell | Windows PowerShell 5.1+ or PowerShell 7 |
| User | Normal desktop account, non-administrator PowerShell; allow separate installer UAC prompts |
| Package manager | Microsoft App Installer provides WinGet |
| Runtime | Python 3.9+; if absent, launcher installs Python 3.13 through WinGet in user scope |
| Access | Browser and private repository read access; SSO/VPN as required |

Check `winget --version`. If unavailable, install/update **App Installer** through your organization's approved Microsoft Store/endpoint deployment process. If your device policy prevents script execution or software installation, contact IT; do not disable machine security policy.

## Extract and open

Extract the ZIP and open the Windows folder containing install-windows.ps1. In File Explorer, type `cmd` in the address bar and press Enter to open a normal Command Prompt in that exact folder. Do not run as administrator.

The command below sets execution policy only for the child PowerShell process; it does not change persistent settings or override managed policy. A simplified Windows entry point is still pending.

## Install and configure

Replace both placeholders:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
echo %ERRORLEVEL%
```

1. WinGet installs/upgrades GitHub CLI and Git when required. Approve the installer UAC prompt if shown. The command accepts the package/source agreements as part of installation.
2. If an existing credential needs replacement, review the prompt and type `y` or `yes`.
3. Follow GitHub CLI's device-code/browser instructions. Press Enter when prompted; sign in as the expected GitHub account and complete SSO.
4. Confirm `RESULT PASS (exit 0)` and `%ERRORLEVEL%` equals `0`.

No PAT should be requested. Authentication codes appear only in the terminal and browser. Do not enable `Start-Transcript` or external session recording during sign-in.

The engine discovers standard Git/CLI installation paths when PATH has not refreshed. Open a fresh PowerShell window after installation for day-to-day use. A custom installation path may require your PATH to be corrected manually.

## Recheck or repair

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify-gh-auth.ps1 --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
echo %ERRORLEVEL%

powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\configure-gh-auth.ps1 --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN

powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1 --upgrade --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

Without `--repo`, exit `2` means workstation validation passed but repository access was not tested.

## PAT environment variables

If named by the error message, remove the variable from the current PowerShell session:

```powershell
Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
Remove-Item Env:GITHUB_TOKEN -ErrorAction SilentlyContinue
```

Review **Edit environment variables for your account** for persistent definitions and remove only those you intend to retire. Restart terminals afterward. The script does not delete persistent variables or revoke tokens; coordinate other tools that depend on them.

## Results and support

Each run has a timestamped directory under `logs\` containing `setup.log` and `result.json`. Run-directory ACLs are restricted to the current user. Configuration backups are separately protected in `backups\`; do not share them. See [troubleshooting](../shared/troubleshooting.md) and [rollback](rollback.md).

Windows Credential Manager/keyring storage must be confirmed by the CLI. If it falls back to a plaintext file, setup fails and the manual's cleanup steps apply. Native Windows 11 sign-in and full access verification have passed; see [validation status](../shared/validation-results.md) for remaining cases.

## Quiet output and retained logs

Routine checks and package output now go only to logs. Instructions, password/browser prompts, errors and the final result remain visible. Errors include the current log path and a local file link. Only the latest installation run and ten most recent combined configure/verify runs are retained in the selected log directory. No normal subsequent gh/Git usage is captured. See README for retention exceptions and backup handling.

