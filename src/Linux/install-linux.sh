#!/usr/bin/env bash
set -euo pipefail
[[ $(uname -s) == Linux ]] || { echo 'Use this script on Linux.' >&2; exit 10; }
source "$(cd -- "$(dirname -- "$0")" && pwd)/lib/launch.sh" --mode install "$@"
