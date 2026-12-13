#!/usr/bin/env bash
# Source from an OS entry point. Never run the whole installer using sudo.
set -euo pipefail
set +x
umask 077
sanitize_bootstrap() {
  sed -E 's/(gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+)/[REDACTED]/g; s#(https?://)[^ /@:]+:[^ /@]+@#\1[REDACTED]@#g; /[Aa]uthorization:|access_token|refresh_token|oauth_token|client_secret/s/.*/[REDACTED SENSITIVE LINE]/'
}
PACKAGE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ ${EUID} -eq 0 ]]; then
  echo 'Run as your normal desktop user, without sudo.' >&2
  exit 10
fi
if ! command -v python3 >/dev/null 2>&1; then
  mkdir -p "$PACKAGE_DIR/logs"
  for old_log in "$PACKAGE_DIR"/logs/bootstrap-*.log; do
    if [[ -f "$old_log" && ! -L "$old_log" && $(basename "$old_log") =~ ^bootstrap-[A-Za-z0-9]{8,32}\.log$ ]]; then rm -- "$old_log"; fi
  done
  bootstrap_log="$(mktemp "$PACKAGE_DIR/logs/bootstrap-XXXXXXXX.log")"
  trap 'echo "Python setup failed. Log: $bootstrap_log" >&2' ERR
  echo 'Installing required Python runtime. This may take several minutes.'
  case "$(uname -s)" in
    Linux)
      sudo -v
      if command -v apt-get >/dev/null 2>&1; then
        sudo -n apt-get -o Acquire::Retries=3 update 2>&1 | sanitize_bootstrap >> "$bootstrap_log"
        sudo -n apt-get install -y python3 ca-certificates 2>&1 | sanitize_bootstrap >> "$bootstrap_log"
      elif command -v dnf >/dev/null 2>&1; then
        sudo -n dnf install -y python3 ca-certificates 2>&1 | sanitize_bootstrap >> "$bootstrap_log"
      else
        echo 'Install Python 3.9+ using your approved package manager, then rerun.' >&2
        exit 10
      fi
      ;;
    Darwin)
      if ! command -v brew >/dev/null 2>&1; then
        echo 'Install approved Homebrew and Python 3.9+ first; see docs/macos.md.' >&2
        exit 10
      fi
      brew install python 2>&1 | sanitize_bootstrap >> "$bootstrap_log"
      ;;
    *) echo 'Unsupported OS.' >&2; exit 10 ;;
  esac
  trap - ERR
fi
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)'; then
  echo 'Python 3.9+ is required. Install an approved newer Python and correct PATH.' >&2
  exit 10
fi
exec python3 "$PACKAGE_DIR/lib/setup.py" "$@"
