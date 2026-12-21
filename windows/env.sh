# Sourced by the scripts here, from WSL: the Windows Python, its venv and a
# copy of this repository on the Windows side. Nothing is written inside the
# repository, and nothing is installed into Windows itself.
#
#   win_python   the venv's python.exe (WSL path)
#   win_src      the copy of the repository (WSL path)
#   win_path     the PYTHONPATH the program needs (Windows paths)
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Python 3.12.10 from python.org's NuGet package, unpacked, not installed
# (mocap-studio DEPENDENCIES.md, C)
base_python="${MOCAP_WRITER_WIN_PYTHON:-/mnt/g/mocap-studio-downloads/apps/python/3.12.10/tools/python.exe}"
[ -x "$base_python" ] || { echo "no Windows Python at $base_python" >&2; exit 1; }

local_win="$(cd /mnt/c && powershell.exe -NoProfile -Command \
    '[Environment]::GetFolderPath("LocalApplicationData")' | tr -d '\r')"
win_home="$(wslpath "$local_win")/mocap-writer-dev"
mkdir -p "$win_home"

# one venv per lockfile: a changed lock makes a new one
lock="$repo/windows/requirements.lock"
venv="$win_home/venv-$(sha256sum "$lock" | cut -c1-12)"
win_python="$venv/Scripts/python.exe"
if [ ! -e "$venv/ready" ]; then
    (cd /mnt/c && "$base_python" -m venv --clear "$(wslpath -w "$venv")" &&
     "$win_python" -m pip install --quiet --disable-pip-version-check \
        --require-hashes --only-binary :all: -r "$(wslpath -w "$lock")")
    touch "$venv/ready"
fi

# the program runs from a copy: \\wsl.localhost needs WSL up and is slow
win_src="$win_home/src"
mkdir -p "$win_src"
rsync -rt --delete --exclude=.git --exclude=__pycache__ --exclude=.trelby \
    --exclude=/dictionaries --exclude=/trelby/manual.html \
    "$repo/" "$win_src/"
src_win="$(wslpath -w "$win_src")"
win_path="$src_win;$src_win\\third_party\\mocap-contracts;$src_win\\third_party\\mocap-contracts\\gen\\python"

# what the program takes from the Docker image, taken from it: VERO's pt-BR
# dictionary, unmodified, and the manual as one HTML page
dictionaries="$win_home/dictionaries"
if [ ! -e "$dictionaries/hunspell/pt_BR.dic" ]; then
    docker build -q -t mocap-writer:dev -f "$repo/docker/Dockerfile" "$repo/docker" >/dev/null
    mkdir -p "$dictionaries/hunspell"
    docker run --rm mocap-writer:dev tar -C /usr/share/hunspell -ch pt_BR.aff pt_BR.dic |
        tar -C "$dictionaries/hunspell" -x
    docker run --rm mocap-writer:dev cat /usr/share/doc/hunspell-pt-br/copyright \
        > "$dictionaries/hunspell/LICENSE-pt_BR.txt"
fi
if [ ! -e "$win_home/manual.html" ] || [ "$repo/doc/manual.xml" -nt "$win_home/manual.html" ]; then
    docker run --rm -v "$repo":/app:ro -w /app mocap-writer:dev /opt/venv/bin/python -c "
import builtins, sys
builtins._ = str
import trelby.manual as m
sys.stdout.write(m.build('', 'doc'))" > "$win_home/manual.html"
fi
cp "$win_home/manual.html" "$win_src/trelby/manual.html"
rsync -rt "$dictionaries/" "$win_src/dictionaries/"
