#!/usr/bin/env bash
# Put the storyboarder on the Windows side, from WSL. After this it needs no WSL:
#   %LOCALAPPDATA%\mocap-storyboard-dev\storyboard.bat <film root> [--cena 1 ...] [--tudo]
#   %LOCALAPPDATA%\mocap-storyboard-dev\storyboarder.bat [<film root> [--cena 1]]   (the window)
set -euo pipefail
. "$(dirname "$0")/env.sh"
copy_to app

# %~dp0 is the folder of the .bat itself. The film's database is the only
# copy of its records: the writer saves there (film-database writer-storage),
# so nothing is converted before drawing.
py="%~dp0$(basename "$venv")\\Scripts\\python.exe"
{
    printf '@echo off\r\n'
    printf 'setlocal\r\n'
    printf 'set "PYTHONPATH=%%~dp0app\\mocap-contracts;%%~dp0app\\mocap-contracts\\gen\\python"\r\n'
    printf '"%s" "%%~dp0app\\mocap-storyboard\\scripts\\storyboard.py" %%*\r\n' "$py"
} > "$win_home/storyboard.bat"
echo "$(wslpath -w "$win_home/storyboard.bat")"

# The window (storyboarder-ui shell): pythonw, so no console, started with
# "start" so the .bat returns at once (the writer's "Open in the storyboarder"
# does not wait for it).
pyw="%~dp0$(basename "$venv")\\Scripts\\pythonw.exe"
{
    printf '@echo off\r\n'
    printf 'setlocal\r\n'
    printf 'set "PYTHONPATH=%%~dp0app\\mocap-storyboard;%%~dp0app\\mocap-contracts;%%~dp0app\\mocap-contracts\\gen\\python"\r\n'
    printf 'start "" "%s" -m storyboarder %%*\r\n' "$pyw"
} > "$win_home/storyboarder.bat"
echo "$(wslpath -w "$win_home/storyboarder.bat")"
