#!/usr/bin/env bash
# The proof of installer/windows-app/1 as something to click, from WSL: a
# frozen copy of the program and a Windows shortcut that opens it.
#
#   windows/proof.sh <folder for the shortcut> [film-root]
#
# Later runs of test.sh do not change the frozen copy; this script does.
# Windows' own Python runs it, so WSL and Docker can be off.
set -euo pipefail
folder="$(cd "$1" && pwd)"
film="${2:+$(cd "$2" && pwd)}"
. "$(dirname "$0")/env.sh"

frozen="$win_home/proof"
mkdir -p "$frozen"
rsync -rt --delete "$win_src/" "$frozen/src/"
rsync -rt --delete "$enchant/" "$frozen/enchant/"

args="\"$(wslpath -w "$frozen/src/windows/proof.py")\""
[ -z "$film" ] || args="$args \"$(wslpath -w "$film")\""
docker run --rm --user "$(id -u):$(id -g)" -v "$repo":/app:ro -v "$frozen":/out \
    mocap-writer:dev /opt/venv/bin/python -c "from PIL import Image; Image.open('/app/trelby/resources/icon256.png').save('/out/writer.ico', sizes=[(n,n) for n in (16,32,48,64,128,256)])"

cd /mnt/c
LNK="$(wslpath -w "$folder")\\mocap-writer (prova Windows).lnk" \
TARGET="$(wslpath -w "$venv/Scripts/pythonw.exe")" ARGS="$args" \
DIR="$(wslpath -w "$frozen")" WSLENV=LNK:TARGET:ARGS:DIR \
powershell.exe -NoProfile -Command '
    $s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK)
    $s.TargetPath = $env:TARGET; $s.Arguments = $env:ARGS
    $s.WorkingDirectory = $env:DIR; $s.IconLocation = "$env:DIR\writer.ico"
    $s.Description = "mocap-writer on Windows, proof"; $s.Save(); $env:LNK' | tr -d '\r'
