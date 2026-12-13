# macOS user manual

Native macOS setup, sign-in and private-repository verification have passed for several users. The shared engine and shell launchers are also tested in CI on macOS. See the [acceptance checklist](../shared/acceptance-checklist.md).

## Before you start

| Requirement | Details |
|---|---|
| Hardware | Intel or Apple Silicon Mac |
| macOS release | A version supported by your installed Homebrew; no claim of support for obsolete macOS releases |
| Desktop | Signed-in normal user; login Keychain unlocked |
| Package manager | Approved Homebrew installed and available on PATH |
| Runtime | Python 3.9+; Homebrew installs Python if no `python3` is found |
| Access | Browser, GitHub account, SSO/VPN as required, read access to a private repository |

If Homebrew is missing, obtain it through your IT deployment process or follow [Homebrew's official installation instructions](https://brew.sh/). This package does not automatically execute a remote Homebrew installation script. Open a fresh terminal after installation and confirm `brew --version`.

## Install and configure

1. Extract the entire ZIP into your user directory, keeping all subfolders.
2. Open Terminal. Do not use `sudo` to run these scripts.
3. Replace the repository and username and run:

```bash
cd ~/Downloads/gh-cli-oauth-setup
bash ./install-macos.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

4. Allow Homebrew to install/upgrade GitHub CLI and Git as needed.
5. When credential replacement is needed, type `y` or `yes` after reviewing the prompt.
6. Follow the terminal's browser/device-code instructions. Choose the correct GitHub account and complete SSO. Approve legitimate Keychain access prompts from GitHub CLI.
7. Confirm `RESULT PASS (exit 0)`.

If the script still finds Apple's older Git or another older CLI after Homebrew installation, correct your PATH according to Homebrew's instructions, open a new terminal, and rerun. The script does not silently remove other installations. On Apple Silicon, run from a native terminal rather than an unintended Rosetta/Homebrew mix.

## Validate or repair

```bash
bash ./verify-gh-auth.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
echo $?

# Reapply configuration and authenticate only if needed
bash ./configure-gh-auth.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN

# Explicitly request current packages
bash ./install-macos.sh --upgrade --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

A valid expiring session is reused. No repository files or settings are changed. Without `--repo`, exit `2` means repository validation is still outstanding.

## Existing credentials and everyday use

Unset `GH_TOKEN`/`GITHUB_TOKEN` if the script reports them, and remove their persistent exports only after reviewing dependencies. Existing PATs are not revoked by this package. GitHub CLI credentials are stored in the macOS Keychain; a plaintext fallback fails validation.

Use HTTPS URLs for Git operations that should use this OAuth flow. Existing SSH remotes remain unchanged. The setting reduces accidental non-expiring authentication but can be changed by the user.

Logs are under `logs/`; configuration snapshots are under `backups/`. Share only reviewed `setup.log` and `result.json` from the failed run. See [troubleshooting](../shared/troubleshooting.md), [rollback](rollback.md) and the [acceptance checklist](../shared/acceptance-checklist.md).

## Quiet output and retained logs

Routine checks and package output now go only to logs. Instructions, password/browser prompts, errors and the final result remain visible. Errors include the current log path and a local file link. Only the latest installation run and ten most recent combined configure/verify runs are retained in the selected log directory. No normal subsequent gh/Git usage is captured. See README for retention exceptions and backup handling.
