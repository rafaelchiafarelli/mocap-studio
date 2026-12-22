# shell — the program, the film, the board

**Goal:** a window Rafael opens on a film (alone, or from the writer at the cursor's scene) that shows the board: every shot by scene in story order, its drawing, what is out of date, drawn again by itself in the background. No editing of a shot's parameters yet: that is `panel`.

**Repository:** `mocap-studio`, `mocap-storyboard/` (decided 2026-12-22). Native Windows Python, PySide6, Blender kept open (`fast-preview`).

**Decided:** PySide6; English on screen with a pt-BR translation, as in the writer; the panel redraws by itself with a "drawing…" mark, quick changes in a row drawn once (Rafael, 2026-12-22).

**Proposed here (say if not):**
- The translation uses `gettext` `.po`/`.mo` files, as the writer does (`mocap-writer/trelby/translations.py`), not Qt's `.ts`: one way for both programs, no Qt tool to build it.
- The program is `mocap-storyboard/storyboarder/` (a package beside `scripts/`, which stays the engine), started by `storyboarder.bat` made by `windows/install.sh`, like `storyboard.bat`.
- The writer opens it by starting `storyboarder.bat <film> --cena <n>`: a program started with arguments, not a message between apps, so no Harpia message.

## Tasks, in order

1. **pyside6**: PySide6 in the lockfile, its licence recorded; an empty main window (menus, tabs Board / Panel / Elements / Output, status bar) in English and pt-BR; tested off screen.
2. **open-film**: File → Open film…, recent films, a film on the command line; the database opened as the storyboarder; every refusal said in words.
3. **drawing-queue**: one Blender kept open in a background thread; shots queued, the newest change of a shot replacing an older one waiting; "drawing…" per shot; what is out of date found without drawing.
4. **board**: the Board tab: scenes in story order, each shot's drawing, name, size/angle/movement, warnings and out-of-date mark; double-click opens it in the Panel tab (empty for now); drag a shot to change its order inside its scene.
5. **live**: every 2 s, what the writer saved shows: new, removed, renumbered or changed shots, their drawings queued again.
6. **from-the-writer**: the writer's Script → Open in the storyboarder (`mocap-writer`), at the cursor's scene; `install.sh` makes `storyboarder.bat`.
7. **gate**: Rafael opens Yara from the writer, sees its board, reorders a shot, changes a shot in the writer and sees it drawn again by itself.
