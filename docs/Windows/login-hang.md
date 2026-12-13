# Sign-in or installation appears to pause — Windows

Check for a hidden installer approval window, browser window or SSO prompt. A reported Windows pause was a hidden approval window, not a confirmed authentication hang.

During sign-in, follow the terminal prompts and press Enter to open the browser when requested. Copy the device code manually; clipboard integration is disabled. Never share the code or credential files.

If no code appears within 30 seconds, cancel with Ctrl+C and review connectivity and the current setup log. Confirm no previous installer or login is still running before retrying. Browser sign-in has a default 300-second timeout, adjustable using `--login-timeout 900` when needed.

After resolving the cause, rerun configuration from this folder:

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\configure-gh-auth.ps1 --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

See [troubleshooting](../shared/troubleshooting.md) and [Windows instructions](windows.md). Live authentication output is intentionally excluded from package logs.
