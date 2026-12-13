# Login appears to hang after choosing the Git credential helper

Reported in 0.1.0: selecting the recommended Git credential helper option is followed by blank output, before a one-time device code appears. The root cause is **not yet confirmed** on the user's laptop.

GitHub CLI v2.103.3 source shows that the helper prompt precedes web authorization. In the device-code display callback, clipboard copying happens before the code is printed. Thus a network request that has not returned or a blocked clipboard operation can both fit the observed symptom. It does not establish that a browser window or SSO page is waiting.

## Changes in 0.1.1

- Confirmation accepts `Y`, `y`, `YES`, `yes`, `Yes` (and any equivalent capitalization), with surrounding spaces ignored. Empty/other answers cancel.
- A bordered ACTION NEEDED block explains the next interactive steps. The arrow-key menu belongs to `gh`; the wrapper does not rewrite it or intercept terminal input.
- Login passes `--clipboard=false` to avoid the optional clipboard operation. Copy the displayed code manually.
- Login has a five-minute default limit, configurable with `--login-timeout 60..1800`. The limit covers the full interactive sign-in, including browser/SSO time.

## Collect evidence while the old run is stuck

In a second terminal, from the extracted package directory:

```bash
bash ./diagnose-login-linux.sh
```

This records CLI version, selected process names (not arguments), and bounded unauthenticated HTTPS checks. It stores a new `logs/login-diagnostic-*.log`. It does not read credentials, send a token, issue a device grant, or dump response bodies. An HTTP error such as 404/405 at the device endpoint can still demonstrate an HTTP response; GET reachability does not prove the actual OAuth POST will work.

| Observation | What it tells us |
|---|---|
| An `xclip`, `xsel` or `wl-copy` child appears during the pause | Clipboard integration warrants investigation; process presence alone is not proof |
| `curl_exit=28`, HTTP 000 | Probe timed out; inspect VPN, DNS, proxy/firewall path |
| `curl_exit=60` | TLS certificate validation problem; fix trusted certificates, do not disable verification |
| HTTP response from both endpoints | Basic HTTPS reachability exists; OAuth POST or clipboard can still fail |
| New run displays code with clipboard disabled | Consistent with clipboard involvement; confirm repeatability before declaring root cause |

## Retry

1. Press Ctrl+C in the stuck installer terminal. Wait for its exit; do not run two sign-ins concurrently.
2. Extract the current Linux package into a fresh directory. Keep the old logs/backups for investigation.
3. Since software installation has already completed, rerun configuration:

```bash
bash ./configure-gh-auth.sh --repo OWNER/PRIVATE_REPO --user YOUR_GITHUB_LOGIN
```

4. Follow the ACTION NEEDED instructions. If no code appears after 30 seconds, collect the diagnostic from another terminal and cancel the waiting sign-in.
5. Share the diagnostic log and the new run's `setup.log`/`result.json`. Do not share device codes, token output, or credential files. Do not enable `GH_DEBUG=api`, shell tracing, or PowerShell transcripts for this investigation.

If five minutes is insufficient for browser/SSO after a code appears, rerun with `--login-timeout 900`.

Sources: [login flow](https://github.com/cli/cli/blob/v2.103.3/pkg/cmd/auth/shared/login_flow.go), [device-code display and clipboard order](https://github.com/cli/cli/blob/v2.103.3/internal/authflow/flow.go), [login flags](https://cli.github.com/manual/gh_auth_login).
