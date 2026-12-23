# storyboarder-ui — the storyboard as a program

**Status:** Planned 2026-12-21, epics outlined; decisions taken 2026-12-22; `fast-preview` done 2026-12-22 (`epics/README.md`); `shell` done 2026-12-22; `panel`, `open-in-blender` and `output` built, their gates wait for Rafael; `elements` and `poses` outlined, they need his decisions. In `dev` since 2026-12-23 at Rafael's request, before the initiative is finished. Its needs are done: `film-database` epics 1-4, `film-migration/real-film` and `writer-storage` 1-7 (the writer saves in the database).

**Goal:** Rafael works on the storyboard alone, without touching the text: sees the whole board, changes every input of every panel and sees the result (Rafael, 2026-12-21).

**Repository:** `mocap-studio`, folder `mocap-storyboard/`, on top of its engine (`planos.py`, `monta_quadro.py`, `traco_blender.py`, `traco_svg.py`).

**Runs:** native Windows Python, like the writer, and later in its installer as an option. The writer opens it on the film and the cursor's scene; it also opens alone.

## Screens (proposed)

1. **Board** — the panels by scene, in order; drag to reorder; a mark on what is out of date.
2. **Panel** — the drawing large, the script's passage beside it (read only), and the parameters: framing, camera, light, who and what is in it, pose, emotion, movement.
3. **Elements** — each character, set and prop of the film: its piece, its variations (with or without a hat), its materials, its marks. Where a piece is missing, the ways to get one.
4. **Output** — the board as a page or PDF.

"All parameters" means the ones the engine reads, not only the 34 of the Shot catalog: some of those it doesn't use yet, and pose, emotion, order and element variations aren't among them. A control that changes nothing in the drawing isn't shown.

## Epics (outlined)

1. `fast-preview` — proof first: a Blender kept open so that a change shows in about a second. Today a panel takes about 5 s, most of it starting Blender twice.
2. `shell` — the program, the film, the board.
3. `panel` — the parameters and the drawing.
4. `elements` — pieces per bible item, variations, marks and light states.
5. `poses` — a list of poses and expressions the figures can take. Needs a base body: today a character is a plain mannequin.
6. `open-in-blender` — by-hand editing and its way back; already protected in the engine.
7. `output` — page and PDF.

## Decided by Rafael, 2026-12-22

1. **Screens with PySide6 (Qt)**: Python only, native, shows SVG; LGPL-3.0, commercial use allowed.
2. **English on screen with a pt-BR translation**, as in the writer.
3. **Stays in `mocap-studio`**, in `mocap-storyboard/`: no repository of its own.
4. **The panel redraws by itself** after every change, with a "drawing…" mark; quick changes in a row are drawn once. A change takes 3-4 s with Blender kept open (`fast-preview`).

**Gate:** Rafael makes the storyboard of one real scene without editing the script and without a `.bat`.
