#!/usr/bin/env bash
# Put the storyboarder on the Windows side, from WSL. After this it needs no WSL:
#   %LOCALAPPDATA%\mocap-storyboard-dev\storyboard.bat <film root> [--cena 1 ...] [--tudo]
set -euo pipefail
. "$(dirname "$0")/env.sh"
copy_to app

# %~dp0 is the folder of the .bat itself. Until the writer saves in the
# database (film-database writer-storage), a converted film's database is a
# copy of the writer's files: it is brought up to date before each drawing
# (python -m mocap_contracts.film_convert); a film with no database is left so.
py="%~dp0$(basename "$venv")\\Scripts\\python.exe"
{
    printf '@echo off\r\n'
    printf 'setlocal\r\n'
    printf 'set "PYTHONPATH=%%~dp0app\\mocap-contracts;%%~dp0app\\mocap-contracts\\gen\\python"\r\n'
    printf 'if exist "%%~1\\workflow.sqlite" (\r\n'
    printf '  echo Trazendo o que mudou no writer para o banco...\r\n'
    printf '  "%s" -m mocap_contracts.film_convert "%%~1" --do\r\n' "$py"
    printf ')\r\n'
    printf '"%s" "%%~dp0app\\mocap-storyboard\\scripts\\storyboard.py" %%*\r\n' "$py"
} > "$win_home/storyboard.bat"
echo "$(wslpath -w "$win_home/storyboard.bat")"
