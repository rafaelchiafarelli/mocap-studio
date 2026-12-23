# 6 — From the writer

**Repositories:** `mocap-studio` (`mocap-storyboard/windows/install.sh`) and `mocap-writer` · **Needs:** 2

**Out:**
- `install.sh` writes `storyboarder.bat` beside `storyboard.bat`: `pythonw -m storyboarder %*` from the installed copy.
- In the writer, Script → Open in the storyboarder (enabled for a film): starts `%LOCALAPPDATA%\mocap-storyboard-dev\storyboarder.bat <film root> --cena <cursor's scene>`, without waiting; if it is not installed, says where it comes from. The storyboarder, given `--cena`, shows that scene's row.
- If the storyboarder is already open on that film, a second start brings it to the front at that scene (a local single-instance check per film, `QLocalServer`), instead of opening two.

**Done when:** the writer's test checks the command it starts (no real start); the storyboarder's test checks `--cena` and the second start; checked by hand from the installed writer.

## Done (2026-12-22)

- `windows/install.sh` writes `storyboarder.bat`: `start "" pythonw -m storyboarder %*` from the installed copy (returns at once, no console). Reinstalled on this machine, so the installed engine now also has fast-preview.
- Writer: `fixes/000116/open-in-storyboarder`, merged into the writer's `dev` (not pushed): `trelby/storyboarder.py` and Script → Open in the storyboarder. The item is always enabled, like the other film commands of the Script menu, and says so when the tab's script is not a film's; a storyboarder not installed is said, with where it comes from.
- `storyboarder/single.py`: a `QLocalServer` per film (name from the folder's real path). The second start sends the scene and waits for the window's `ok`: on Windows a message left before the window reads it was lost (found by the Windows tests; the in-process test passed on Linux). The tests start the second start as a real second process.
- Checked on Windows: the writer's `storyboarder.start` opened one window on a neutral film; a second start was answered in 0.0 s and no second window opened. The window did not come in front of the editor there, since the test process was not the foreground program; when the writer itself is clicked, Windows normally allows it (`AllowSetForegroundWindow`). That, and the menu item from the installed writer, are checked at the gate (task 7), with a writer installer built from `dev`.
- Tests: Linux 106 passed; Windows 105 passed, 1 skipped; writer Docker 514, Windows 513 + 1 skipped.
