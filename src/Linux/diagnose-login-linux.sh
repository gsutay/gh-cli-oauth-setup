#!/usr/bin/env bash
# Read-only diagnostics: no tokens, response bodies, process arguments, or config dumps.
set -uo pipefail
set +x
umask 077
package_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$package_dir/logs" || exit 10
for old_log in "$package_dir"/logs/login-diagnostic-*.log; do
  [[ -f "$old_log" && ! -L "$old_log" && $(basename "$old_log") =~ ^login-diagnostic-[A-Za-z0-9]{8}\.log$ ]] && rm -- "$old_log"
done
diagnostic_log="$(mktemp "$package_dir/logs/login-diagnostic-XXXXXXXX.log")" || exit 10
{
  date -u '+UTC %Y-%m-%dT%H:%M:%SZ'
  printf '\nGitHub CLI version:\n'
  gh --version
  printf '\nRelevant processes (names only; no command arguments):\n'
  ps -u "$(id -u)" -o pid,ppid,stat,etime,comm | awk 'NR==1 || $NF ~ /^(gh|xclip|xsel|wl-copy|gnome-keyring-d)$/ {print}'
  printf '\nUnauthenticated HTTPS reachability checks (GET; not an OAuth success test):\n'
  for endpoint in https://github.com/login/device/code https://api.github.com/; do
    printf '%s\n' "$endpoint"
    curl -q -sS --connect-timeout 10 --max-time 20 --output /dev/null \
      --write-out 'HTTP=%{http_code} connect=%{time_connect}s TLS=%{time_appconnect}s total=%{time_total}s\n' \
      "$endpoint" 2>/dev/null
    printf 'curl_exit=%s\n' "$?"
  done
} 2>&1 | tee "$diagnostic_log"
printf '\nDiagnostic log: %s\n' "$diagnostic_log"
