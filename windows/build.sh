#!/usr/bin/env bash
# Build the program folder for Windows, from WSL.
#
#   windows/build.sh <version>
#
# Prints the folder's WSL path. Only from a clean commit, so a version is
# always a commit; the built program is checked in its real window first.
set -euo pipefail
version="${1:?usage: windows/build.sh <version>}"
here="$(cd "$(dirname "$0")" && pwd)"

if [ -n "$(git -C "$here" status --porcelain)" ]; then
    echo "the working tree has changes that are not committed" >&2
    exit 1
fi
commit="$(git -C "$here" rev-parse --short=10 HEAD)"

. "$here/env.sh"
printf '%s\n%s\n' "$version" "$commit" > "$win_src/version.txt"
docker run --rm --user "$(id -u):$(id -g)" -v "$repo":/app:ro -v "$win_src":/out \
    mocap-writer:dev /opt/venv/bin/python -c "from PIL import Image; Image.open('/app/trelby/resources/icon256.png').save('/out/writer.ico', sizes=[(n,n) for n in (16,32,48,64,128,256)])"

build="$win_home/build"
rm -rf "$build"
mkdir -p "$build"
cd "$win_src"
"$win_python" windows/licenses.py licenses
"$win_python" -m PyInstaller --noconfirm --log-level WARN \
    --distpath "$(wslpath -w "$build/dist")" --workpath "$(wslpath -w "$build/work")" \
    windows/writer.spec >&2

# checked from a path with a space and an accent
checked="$build/verificação do programa"
mv "$build/dist" "$checked"
mkdir "$build/check"
cd "$checked"
if ! ./mocap-writer/check.exe "$(wslpath -w "$build/check")" >&2; then
    echo "the built program does not work" >&2
    exit 1
fi
# Windows may hold check.exe for a moment after it exits
for _ in 1 2 3 4 5 6 7 8 9 10; do
    rm -f mocap-writer/check.exe 2>/dev/null && [ ! -e mocap-writer/check.exe ] && break
    sleep 1
done
[ ! -e mocap-writer/check.exe ] || { echo "check.exe is still held by Windows" >&2; exit 1; }
mv "$checked" "$build/dist"
echo "$build/dist/mocap-writer"
