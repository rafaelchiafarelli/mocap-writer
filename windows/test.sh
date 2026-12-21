#!/usr/bin/env bash
# Run the full test suite with the Windows Python, from WSL.
#   windows/test.sh [pytest args]
set -euo pipefail
. "$(dirname "$0")/env.sh"

cd "$win_src"
export PYTHONPATH="$win_path" PYTHONDONTWRITEBYTECODE=1
export ENCHANT_CONFIG_DIR="$(wslpath -w "$enchant")"
export WSLENV="PYTHONPATH:PYTHONDONTWRITEBYTECODE:ENCHANT_CONFIG_DIR"
exec "$win_python" -m pytest -p no:cacheprovider "$@"
