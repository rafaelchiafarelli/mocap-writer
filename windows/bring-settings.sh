#!/usr/bin/env bash
# Bring the Docker writer's settings to the installed one, once, from WSL,
# with both closed (installer/setup/2).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

if [ -n "$(docker ps -q --filter ancestor=mocap-writer:dev)" ]; then
    echo "nothing done: the Docker writer is open" >&2
    exit 1
fi
cd /mnt/c
if tasklist.exe | grep -qi '^mocap-writer.exe'; then
    echo "nothing done: the installed writer is open" >&2
    exit 1
fi
{ read -r appdata; read -r dpi; } < <(powershell.exe -NoProfile -Command \
    '[Environment]::GetFolderPath("ApplicationData"); (Get-ItemProperty "HKCU:\Control Panel\Desktop\WindowMetrics").AppliedDPI' | tr -d '\r')
python3 "$here/bring_settings.py" "$HOME/.config/mocap-writer/trelby" \
    "$(wslpath "$appdata")/mocap-writer" "$(python3 -c "print(${dpi:-96} / 96)")"
