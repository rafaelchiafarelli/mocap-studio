# Sourced by the scripts here, from WSL: the Windows Python and its venv.
# Nothing is written inside the repository or installed into Windows itself.
#
#   win_home     the storyboarder's folder on the Windows side (WSL path)
#   win_python   the venv's python.exe (WSL path)
#   copy_to DIR  copies the storyboarder and mocap-contracts to win_home/DIR
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
contracts="${MOCAP_CONTRACTS:-$repo/../mocap-contracts}"
[ -e "$contracts/mocap_contracts/film_tables.py" ] ||
    { echo "no mocap-contracts with the film's tables at $contracts: set MOCAP_CONTRACTS" >&2; exit 1; }

# Python 3.12.10 from python.org's NuGet package, unpacked, not installed
# (DEPENDENCIES.md, C)
base_python="${MOCAP_WIN_PYTHON:-/mnt/g/mocap-studio-downloads/apps/python/3.12.10/tools/python.exe}"
[ -x "$base_python" ] || { echo "no Windows Python at $base_python" >&2; exit 1; }

local_win="$(cd /mnt/c && powershell.exe -NoProfile -Command \
    '[Environment]::GetFolderPath("LocalApplicationData")' | tr -d '\r')"
win_home="$(wslpath "$local_win")/mocap-storyboard-dev"
mkdir -p "$win_home"

# one venv per lockfile: a changed lock makes a new one
lock="$repo/requirements.lock"
venv="$win_home/venv-$(sha256sum "$lock" | cut -c1-12)"
win_python="$venv/Scripts/python.exe"
if [ ! -e "$venv/ready" ]; then
    (cd /mnt/c && "$base_python" -m venv --clear "$(wslpath -w "$venv")" &&
     "$win_python" -m pip install --quiet --disable-pip-version-check \
        --require-hashes --only-binary :all: -r "$(wslpath -w "$lock")")
    touch "$venv/ready"
fi

copy_to() {
    mkdir -p "$win_home/$1/mocap-storyboard" "$win_home/$1/mocap-contracts/gen"
    rsync -rt --delete --exclude=__pycache__ "$repo/scripts" "$repo/storyboarder" "$repo/tests" "$win_home/$1/mocap-storyboard/"
    rsync -rt --delete --exclude=__pycache__ "$contracts/mocap_contracts" "$win_home/$1/mocap-contracts/"
    rsync -rt --delete --exclude=__pycache__ "$contracts/gen/python" "$win_home/$1/mocap-contracts/gen/"
}
