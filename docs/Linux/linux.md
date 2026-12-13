# Linux user manual

## Before you start

| Requirement | Details |
|---|---|
| Platform | Ubuntu/Debian or Fedora/RHEL/Rocky/AlmaLinux/CentOS with DNF; x86_64 or ARM64 |
| Desktop | Normal signed-in desktop user with an unlocked Secret Service-compatible keyring (for example GNOME Keyring or a compatible KWallet service) |
| Permissions | `sudo` for package changes; never launch the entire script with sudo |
| Network | HTTPS to GitHub.com, API, official CLI packages and OS package mirrors; follow your org VPN/IP requirements |
| Test repository | Existing private `OWNER/REPO`; your account needs read access |
| Runtime | Python 3.9+; script installs Python if absent, but cannot automatically replace an existing older Python |
| Git | >=2.46.0 required by this package |

**Ubuntu 24.04 and older enterprise distributions may offer Git below 2.46.** The installer tries the approved distribution package and then stops if it remains too old. Obtain an IT-approved newer Git package or supported OS upgrade before continuing. The scripts do not add a third-party Git PPA, build Git from source, or replace system libraries.

WSL, containers and headless SSH sessions are not covered by this desktop package. Their browser and secure-storage requirements differ. macOS uses its own installer.

## Install and configure

1. Download and extract the entire ZIP into a folder you own, such as `~/Downloads/gh-cli-oauth-setup`. Do not execute from inside the archive.
2. Open a terminal and enter the extracted directory.
3. Replace the example repository and username below, then run:

```bash
cd ~/Downloads/gh-cli-oauth-setup
bash ./install-linux.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

4. Enter your `sudo` password if package installation requests it. It is not logged.
5. If an existing credential must be replaced, review the message and type `y` or `yes`. A valid expiring session is retained without prompting.
6. Follow GitHub CLI's terminal instructions: press Enter when requested, open the browser, enter the displayed device code, and choose the expected GitHub account. Complete organization SSO if required. Never paste a PAT into this flow.
7. Confirm the terminal finishes with `RESULT PASS (exit 0)`.

The installer adds a dedicated official CLI APT or RPM repository if installation/upgrade is needed, using a checksum-verified signing key. It installs signed packages through APT/DNF. Browser login may prompt you to confirm HTTPS credential-helper integration.

## Confirm or repeat

```bash
bash ./verify-gh-auth.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
echo $?
```

Expected exit: `0`. If no repository was supplied, exit `2` explicitly indicates incomplete repository validation.

```bash
# Configure an existing compatible installation
bash ./configure-gh-auth.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN

# Ask the supported package manager for upgrades, then validate
bash ./install-linux.sh --upgrade --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

Do not use a pipe such as `... | tee` without accounting for pipeline exit codes. The package already records logs.

## Existing PAT variables

If the script names `GH_TOKEN` or `GITHUB_TOKEN`, it stops without printing their values or changing your shell. Remove the relevant export from your shell startup file or environment manager, and unset it in the current terminal:

```bash
unset GH_TOKEN GITHUB_TOKEN
```

Then rerun. Use `vim` to edit your startup file if needed. Do not remove tokens used by unrelated automation without reviewing the dependency. The package does not revoke existing PATs on GitHub.

## Daily use

```bash
gh repo view OWNER/PRIVATE_REPO
git clone https://github.com/OWNER/PRIVATE_REPO.git
```

The clone command is an example for your own normal work; the validation script itself only uses `git ls-remote`. Existing SSH remotes are unchanged and still use SSH. Existing repository-specific credential settings may override global settings and need separate review.

## Logs and help

Look in `logs/` beside the scripts for the latest run directory. `result.json` summarizes checks and the active account; `setup.log` provides stage output. Share these two files after reviewing them for organizational metadata; do not share `backups/` or GitHub credential files. See [troubleshooting](../shared/troubleshooting.md) and [rollback](rollback.md).

## Quiet output and retained logs

Routine checks and package output now go only to logs. Instructions, password/browser prompts, errors and the final result remain visible. Errors include the current log path and a local file link. Only the latest installation run and ten most recent combined configure/verify runs are retained in the selected log directory. No normal subsequent gh/Git usage is captured. See README for retention exceptions and backup handling.
