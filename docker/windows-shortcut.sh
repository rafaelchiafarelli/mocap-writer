#!/usr/bin/env bash
# Put a "mocap-writer" shortcut on the Windows desktop and in the Start menu,
# so the editor opens with a click. Run once from WSL; run again after moving
# the repository or to change the work dir.
#
#   docker/windows-shortcut.sh [work-dir]
#
# work-dir (default /mnt/g) is the WSL path the file dialogs start in.
# The shortcut runs wsl.exe (this distro) → docker/run.sh work-dir in a
# minimized console; the editor's window comes up through WSLg. The console
# output of the last start goes to ~/.cache/mocap-writer/launch.log.
# Needs: WSL2 on Windows 11 with WSLg, Docker in this distro (started by
# systemd), powershell.exe reachable from WSL (interop on).
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(cd "${1:-/mnt/g}" && pwd)"
distro="${WSL_DISTRO_NAME:?run this from inside WSL}"
ps=powershell.exe

# the icon: Trelby's PNGs packed into one .ico by Pillow from the image
appdata_win="$($ps -NoProfile -Command '[Environment]::GetFolderPath("LocalApplicationData")' | tr -d '\r')"
icon_dir="$(wslpath "$appdata_win")/mocap-writer"
mkdir -p "$icon_dir"
docker build -q -t mocap-writer:dev -f "$repo/docker/Dockerfile" "$repo/docker" >/dev/null
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$repo":/app:ro -v "$icon_dir":/out mocap-writer:dev \
    /opt/venv/bin/python -c "from PIL import Image; Image.open('/app/trelby/resources/icon256.png').save('/out/mocap-writer.ico', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])"
icon_win="$appdata_win\\mocap-writer\\mocap-writer.ico"

log_dir="$HOME/.cache/mocap-writer"
mkdir -p "$log_dir"
# what the shortcut runs inside WSL (single-quoted paths: spaces are fine)
inner="'$repo/docker/run.sh' '$work' > '$log_dir/launch.log' 2>&1"
args="-d $distro --cd ~ -- bash -lc \"$inner\""

for where in Desktop StartMenu; do
    $ps -NoProfile -Command "
        \$dir = [Environment]::GetFolderPath('$where')
        if ('$where' -eq 'StartMenu') { \$dir = Join-Path \$dir 'Programs' }
        \$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path \$dir 'mocap-writer.lnk'))
        \$s.TargetPath = \"\$env:WINDIR\\System32\\wsl.exe\"
        \$s.Arguments = '${args//\'/\'\'}'
        \$s.IconLocation = '$icon_win'
        \$s.WindowStyle = 7
        \$s.Description = 'mocap-writer (roteiros)'
        \$s.Save()
        Write-Output (Join-Path \$dir 'mocap-writer.lnk')
    " | tr -d '\r'
done
echo "work dir: $work   log: $log_dir/launch.log"
