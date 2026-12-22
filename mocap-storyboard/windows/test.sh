#!/usr/bin/env bash
# Run the storyboarder's tests with the Windows Python, from WSL.
#   windows/test.sh [pytest args]
set -euo pipefail
. "$(dirname "$0")/env.sh"
copy_to src

cd "$win_home/src/mocap-storyboard"
unset MOCAP_CONTRACTS  # the copy beside it
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 WSLENV="PYTHONDONTWRITEBYTECODE:PYTHONUTF8"
exec "$win_python" -m pytest -p no:cacheprovider "$@"
