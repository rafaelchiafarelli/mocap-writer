#!/usr/bin/env bash
# One command per version (installer/setup/3): both test suites, the program
# folder, its installer. From WSL, on a clean commit of dev:
#
#   windows/make-setup.sh [folder for the versions]
#
# The version is today's date, <date>.2 for a second one. Each goes to its own
# folder and is never written over, so an older one is always there to go back to.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo_dir="$(dirname "$here")"
versions="${1:-/mnt/g/mocap-studio-downloads/apps/mocap-writer}"

if ! git -C "$repo_dir" merge-base --is-ancestor HEAD dev; then
    echo "not a commit of dev" >&2
    exit 1
fi

mkdir -p "$versions"
version="$(date +%Y.%m.%d)"
n=1
name="$version"
while [ -e "$versions/$name" ]; do
    n=$((n + 1))
    name="$version.$n"
done
version="$name"

"$repo_dir/docker/test.sh" -q -p no:warnings > /tmp/mocap-writer-docker-tests.txt 2>&1 &
docker_tests=$!
"$here/test.sh" -q -p no:warnings || { echo "the tests fail on Windows" >&2; exit 1; }
wait "$docker_tests" || { cat /tmp/mocap-writer-docker-tests.txt; echo "the tests fail in Docker" >&2; exit 1; }
tail -1 /tmp/mocap-writer-docker-tests.txt

program="$("$here/build.sh" "$version")"

# made aside and moved in whole, so a version's folder is never half done
making="$versions/.making"
rm -rf "$making"
mkdir "$making"
"$here/installer.sh" "$program" "$version" "$making/mocap-writer-setup-$version.exe" >/dev/null
(cd "$making" && sha256sum ./*.exe > sha256.txt)
git -C "$repo_dir" rev-parse HEAD > "$making/commit.txt"
mv -T "$making" "$versions/$version"
wslpath -w "$versions/$version/mocap-writer-setup-$version.exe"
