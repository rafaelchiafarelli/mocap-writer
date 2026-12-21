#!/usr/bin/env bash
# Make the installer from a program folder (build.sh), from WSL.
#
#   windows/installer.sh <program folder> <version> <setup.exe>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
program="$(cd "$1" && pwd)"
version="$2"
out="$(cd "$(dirname "$3")" && pwd)/$(basename "$3")"

docker build -q -t mocap-writer-nsis:dev - < "$here/Dockerfile" >/dev/null

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# the uninstaller's list: each file, then each folder if it is empty by then,
# the deepest first
(cd "$program"
 find . -type f -printf '%P\n' | sort | tr / '\\' | sed 's/.*/Delete "$INSTDIR\\&"/'
 find . -mindepth 1 -type d -printf '%P\n' | sort -r | tr / '\\' | sed 's/.*/RMDir "$INSTDIR\\&"/'
) > "$work/files.nsh"
cp "$here/installer.nsi" "$work/"
docker run --rm --user "$(id -u):$(id -g)" -v "$here/..":/app:ro -v "$work":/out \
    mocap-writer:dev /opt/venv/bin/python -c "from PIL import Image; Image.open('/app/trelby/resources/icon256.png').save('/out/writer.ico', sizes=[(n,n) for n in (16,32,48,64,128,256)])"

docker run --rm --user "$(id -u):$(id -g)" -v "$program":/program:ro -v "$work":/work \
    mocap-writer-nsis:dev makensis -V2 -DVERSION="$version" -DPROGRAM=/program \
    -DFILES=/work/files.nsh -DICON=/work/writer.ico \
    -DSIZE="$(du -sk "$program" | cut -f1)" -DOUT=/work/mocap-writer-setup.exe /work/installer.nsi >&2
cp "$work/mocap-writer-setup.exe" "$out"
echo "$out"
