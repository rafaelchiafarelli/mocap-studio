# 6 — From the writer

**Repositories:** `mocap-studio` (`mocap-storyboard/windows/install.sh`) and `mocap-writer` · **Needs:** 2

**Out:**
- `install.sh` writes `storyboarder.bat` beside `storyboard.bat`: `pythonw -m storyboarder %*` from the installed copy.
- In the writer, Script → Open in the storyboarder (enabled for a film): starts `%LOCALAPPDATA%\mocap-storyboard-dev\storyboarder.bat <film root> --cena <cursor's scene>`, without waiting; if it is not installed, says where it comes from. The storyboarder, given `--cena`, shows that scene's row.
- If the storyboarder is already open on that film, a second start brings it to the front at that scene (a local single-instance check per film, `QLocalServer`), instead of opening two.

**Done when:** the writer's test checks the command it starts (no real start); the storyboarder's test checks `--cena` and the second start; checked by hand from the installed writer.
