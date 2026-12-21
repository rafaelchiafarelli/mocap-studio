#!/usr/bin/env bash
# Put the storyboarder on the Windows side, from WSL. After this it needs no WSL:
#   %LOCALAPPDATA%\mocap-storyboard-dev\storyboard.bat <film root> [--cena 1 ...] [--tudo]
set -euo pipefail
. "$(dirname "$0")/env.sh"
copy_to app

# %~dp0 is the folder of the .bat itself
printf '@echo off\r\n"%%~dp0%s\\Scripts\\python.exe" "%%~dp0app\\mocap-storyboard\\scripts\\storyboard.py" %%*\r\n' \
    "$(basename "$venv")" > "$win_home/storyboard.bat"
echo "$(wslpath -w "$win_home/storyboard.bat")"
