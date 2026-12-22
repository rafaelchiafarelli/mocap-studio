# 1 — PySide6 and an empty window

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** nothing

**In:** `requirements.in` / `requirements.lock` (hashed, Windows and WSL venvs).

**Out:**
- PySide6 (LGPL-3.0: commercial use allowed) in `requirements.in` and the hashed lock; the licence in `DEPENDENCIES.md` with the version; only the Qt modules used (`QtWidgets`, `QtGui`, `QtCore`, `QtSvg`).
- `storyboarder/` package: `python -m storyboarder` opens the main window: menu File (Open film…, recent, Quit), Help (About); tabs Board, Panel, Elements, Output (empty but for one line each); status bar. Window size and place kept between runs.
- `storyboarder/i18n.py`: `_()` from `gettext`, language from the system or a setting; `locale/pt_BR/LC_MESSAGES/storyboarder.po` and its `.mo`, made by a script in `windows/`.

**Done when:** the window opens on Windows by hand; tests with `QT_QPA_PLATFORM=offscreen` (window made, tabs, menus, pt-BR texts) pass on Linux and Windows; the lock installs with `--require-hashes`.
