# mocap-storyboard — comic panels and storyboard frames without drawing by hand

The storyboard line of Mocap Studio (second after the writer, Rafael,
2026-12-20). A dedicated folder for now; if it gets really good it becomes
its own repository. It replaced, on 2026-12-20, the parked SDXL + ComfyUI
attempt that was here (it never rendered; in git history:
`git log -- mocap-storyboard`), and took over storyboard generation from
`mocap-previz`, where the first test was made (`yara/`, 2026-12-20).

**How it works:** a 3D scene built by script in Blender from the MPFB2 base
mesh, rendered, then inked by a script (line, tones, hatching). No
AI-generated images.

**Where the outputs go:** to the film root, never here. The first test's
scene, renders, inked version and page draft are in `G:\Yara\storyboard\`
(`/mnt/g/Yara/storyboard/`: `cenas/`, `imagens/`).

## Files

- `scripts/close_cena.py` — builds the close-up scene from scratch (MPFB2
  base mesh, helmet, lights, camera), renders it with Cycles and writes,
  beside the render, a `_pontos.json` with where the eyes and mouth are in
  the image; saves the `.blend` if a fifth argument is given.
  `python3 close_cena.py <width> <height> <samples> <out.png> [scene.blend]`
- `scripts/tinta.py` — inks a render: line, tones, hatching; the points
  file keeps eyes and mouth closer to the render.
  `python3 tinta.py <render.png> <pontos.json> <out.png>`
- `scripts/rascunho_pagina.py` — 2D draft of a five-panel page as SVG.
  `python3 rascunho_pagina.py [out.svg]`

### The line engine (first version, 2026-12-20)

Any panel's `.blend` → layered, editable SVG. No AI in this step, nothing
about a film in the code; the pieces and the script that first made them stay
in the film root (`storyboard/pecas/`, `cenas/`, `scripts/`).

- `scripts/traco_blender.py` — runs inside Blender 5.2.2: Line Art strokes,
  material ids and the light on a white surface, from the panel's camera.
  Pieces linked as collection instances are made real in memory; no `.blend`
  is written. The light pass is denoised on the GPU (on the CPU it was 2.5 s
  of a panel): so two drawings of one shot are never the same pixels, about
  0.01% of them differ.
- `scripts/traco_svg.py` — turns that into the SVG: flat colours, shadows,
  lights (warm and cold apart), hatching, one line layer per collection, and
  motion marks with `--tremor <layer>`. Needs `opencv-python-headless`, `numpy`.
  `main(argv)` can be called again in one process: its randomness starts over
  each time.
- `scripts/blender_vivo.py` — a Blender kept open (storyboarder-ui
  fast-preview/2): reads one JSON request per line on stdin (a script of
  these, its arguments, the `.blend` to open first) and answers each with a
  line starting with `\x1eANSWER` on stdout; runs each script as it runs
  alone. `storyboard.py`'s `Vivo` starts it, sends one request at a time, and
  starts it again if it died, asking once more. The scene `monta_quadro.py`
  just saved stays open and is drawn as it is, not read again (known by the
  file's size and time, which the engine's rename keeps; `TRACO_FONTE` gives
  `traco_blender.py` the file's name), and `monta_quadro.py` keeps each
  mannequin's shape by where it stands, its height and reach (fast-preview/3).

```bash
blender -b panel.blend --factory-startup --python traco_blender.py -- <folder>
python3 traco_svg.py <folder> panel.svg [--tremor <collection>]
```

What the `.blend` must have: one top-level collection per drawing layer, a
camera, lights; each material's viewport colour is its ink colour, and a
material named `*_luz` is drawn as lit. About 8 s per panel on the RTX 4080 before the GPU denoiser (fast-preview/1).

### From the writer's shots to the storyboard (2026-12-20)

On Windows, `storyboard.bat <film root> [--cena 1 ...] [--tudo] [--vivo]` (made by
`windows/install.sh`, see "Windows") draws every Shot annotation of the film.
No AI, no tokens; about 3 s per panel, three at a time. It writes only under
`<film root>/storyboard/`; with `--vivo`, one Blender kept open for the whole run
and the ink in the same process (a panel 4.4 s instead of 8.3 s, alone, on the
neutral film): `cenas/<scene>_S<n>.blend`,
`quadros/<scene>_S<n>.svg` and `.png`, `storyboard.html`; and the drawings'
records, in the film's database (`drawings`) or, for a film that has none, in
`estado.json`. Only what changed is redone, a `.blend` edited by hand or with
no record is never rebuilt, and a run cut short is finished by the next one.

- `scripts/planos.py` — reads the shots, bible, scenes and pieces from the film's
  database, or from its files while it has no database, through
  `mocap_contracts` (never writes), and resolves each shot. The same shots come
  out of both. Only the database has the storyboard's own order, camera side,
  subject, light state and variation. From WSL it refuses a database on a
  Windows drive. A Set direction
  whose text names a light state changes the light from there to the end of
  the scene.
- `scripts/monta_quadro.py` — in Blender: links the pieces, places the camera
  from size, angle, position ("in front of", "behind", "left of" + a
  character, prop or mark of the set; Portuguese or English), point of view
  and lens. What has no piece enters as a mannequin or a labelled box.
- `scripts/storyboard.py` — runs both and the line engine, and writes the page.
  `inputs(shot, board)` is what a drawing is made from; `stale(shot, board,
  state)` says what would make `draw` do something, without drawing (empty:
  up to date), with `draw`'s rules for a scene edited by hand.
- `scripts/filme_neutro.py <empty folder> [--tres]` — a neutral film in its database,
  marked as kept there (`film.json` storage):
  one scene, one shot of a character (a mannequin) with a prop (a box);
  `--tres` three shots in two scenes. For
  measuring and trying the engine; nothing of a real film
  (`tests/test_filme_neutro.py`).
- `scripts/medir.py <film root> | --neutro <empty folder> [--vezes 5] [--vivo]`
  — where a panel's time goes: the film's first shot built and drawn N times,
  the seconds of each step (Blender's start measured alone, building, lines
  and passes, ink, PNG, the rest) and the medians (storyboarder-ui
  fast-preview/1); `--vivo` with one Blender kept open. `--comparar`: every
  shot drawn both ways, the same drawing within `TOLERANCE` (0.1% of the
  pixels, almost none by more than 64 of 255). `--mudancas [--vezes 10]
  [--saida <folder>]`: the first shot's camera changed N times with Blender
  kept open, each step timed, the first three compared with a new Blender's
  drawing; `--saida` keeps every drawing for looking at.
- `scripts/migrar.py <film root> [--fazer]` — once per film, after the
  writer's files were converted (`python -m mocap_contracts.film_convert`):
  `pecas.json` to the pieces, light states and settings, `estado.json` to the
  drawings, only into empty tables; then renames them `*.migrado`. Without
  `--fazer`, what it would bring. Until then the engine, reading the database,
  says that the pieces are missing.
- `scripts/pecas_banco.py` — `pecas.json` to the storyboard's tables of the film
  database and back, nothing dropped in silence; the engine reads the pieces
  from the database through it.
- `<film root>/storyboard/pecas.json` — the film's own table: which `.blend`
  is which bible item, the set's marks and light states, the film's defaults.

Not used yet: composition, grouping, focus, contrast, key direction, colour
temperature, practicals, support, speed, path. Pose and emotion are not in
the Shot form. A character with no `marca` stands at the set's first mark.

Tests: `<venv>/bin/python -m pytest mocap-storyboard/tests` in WSL and
`windows/test.sh` on Windows, with `MOCAP_CONTRACTS` naming a `mocap-contracts`
checkout that has the film's tables if the submodule is empty.

### The storyboarder's window (storyboarder-ui shell)

`python -m storyboarder [<film root>] [--cena <n>]` from `mocap-storyboard/`:
a PySide6 window over the engine (`scripts/`, which stays the one place that
reads and draws shots). English in the code, Brazilian Portuguese from
`storyboarder/locale/pt_BR/LC_MESSAGES/storyboarder.po` (gettext, read and
compiled in memory; `STORYBOARDER_LANG` or the system's language).

- `storyboarder/__init__.py` — puts `scripts/` and `mocap-contracts` on the path.
- `storyboarder/app.py` — `MainWindow`: File (Open film…, Recent films,
  Film problems…, Quit), Help (About); tabs Board, Panel, Elements, Output;
  status bar; the window's place kept. `open_film(root, scene)` shows a film
  or says why not; its problems in a dialog. `parse`, `main` (a film on the
  command line is opened, at `--cena`'s row; if a window already shows that
  film, it is handed the scene and no second window opens).
  `come_forward(scene)`: to the front, on the Board at that scene.
  `open_shot(sid)` (a double click on a card) shows it on the Panel;
  `edit_shot(sid, new)` writes it (`shot.change`), reads the film again,
  marks it out of date and queues it first; `step_shot`; the live timer
  refreshes the panel's shot or clears the panel when it is gone.
- `storyboarder/single.py` — one window per film (shell/6): `name(root)`, a
  local socket name from the film folder's real path (any spelling, the
  case on Windows ignored); `hand_over(root, scene)` sends `{"cena": …}` to
  the window listening there and waits for its `ok` (Windows' pipes lose a
  message left before it is read), False when none listens; `Listener`
  (`listen(root)`, `stop()`, signal `asked(scene)`) is the window's side;
  it leaves the name to another window already on that film. The writer's
  Script → Open in the storyboarder starts `storyboarder.bat`, so a second
  click comes here.
- `storyboarder/film.py` — `open_film(root)`: the engine's Film read from its
  database, or `Refused` with the reason in words: no or unreadable
  `film.json`, a film still in files, a Windows disk from WSL, a busy
  database (tried once more after `BUSY_WAIT`), a newer one, no script yet.
  `reorder(film, ids)`: one scene's shots in this order on the board
  (`ShotPicture.order` 1, 2, 3…, one group, as the storyboarder; a record the
  writer changed meanwhile raises `StaleRecord` and nothing is written).
- `storyboarder/board.py` — the Board tab: `Board.show_film(film, shots)`, one
  row (`SceneRow`, a `QListWidget` in icon mode) per scene in story order,
  headed "Scene n — INT. PLACE - TIME", a hint where a scene has no shot;
  a card is the drawing (or a blank "no drawing yet"), name, size · angle ·
  movement · lens, its mark (`mark(sid, "drawing" | "drawn" | "out of date" |
  "failed", why)`) and its first warnings; a size slider; `show_scene(n)`.
  Dropping a card emits `reordered(scene, ids)`; the window writes the order
  and reads the board again (a stale record: says so, and reads it again).
  Double-click: `open_shot(sid)`, the Panel tab. `show_film` keeps the
  scroll, the marks and the selected card (`selected()`).
- Live (`MainWindow.check_live`, shell/5): every `LIVE_MS` (2 s) a connection
  kept only for it asks the database `changed()`; then the film is read again
  and, if its shots or scenes differ, the board is rebuilt and every shot
  that changed or came is marked out of date and queued. Drawings' records
  alone (the queue's own writes) change nothing on the board.
- `storyboarder/drawqueue.py` — `DrawQueue(board, state)`: a background thread
  that draws shot after shot with one Blender kept open (the engine's `Vivo`,
  set as `storyboard.VIVO` only while it draws); `want(shot, first=False)` (a
  newer version of a shot still waiting takes its place; `first` puts it
  before all the others, the panel's shot), `pending()`, `idle()`, `close()`
  (closes Blender); signals `drawing`, `drawn`, `failed`, in the window's
  thread. A shot up to date (`storyboard.stale`) is only reported drawn.
  Opening a film queues all its shots in story order; the status bar says
  "Drawing <shot>… (n waiting)".
- `storyboarder/handwork.py` — a scene edited by hand (open-in-blender/1),
  no Qt: `scene_file(board_dir, shot)`, `command` / `start_blender(path)`
  (Blender's own window, not waited for), `by_hand(state, sid)` (the
  drawing's `edited_by_hand`), `Watcher` (each scene file's size and time:
  `changed(board_dir, shots)` gives the ones saved since the last look, the
  first look only records; `note` after a drawing); `keep_aside(path)`
  (open-in-blender/2: the hand-made scene renamed
  `<shot>.a-mao-<yyyymmdd-hhmmss>.blend` beside it, never deleted; an
  `OSError`, a scene open in Blender on Windows, changes nothing). The window looks every
  live tick, so a save in Blender is queued (first, for the panel's shot)
  and the engine draws it again without rebuilding it.
- `storyboarder/i18n.py` — `_()`, `install(lang)`, `language()`, `read_po`,
  `to_mo`.
- `storyboarder/shot.py` — a shot's parameters for the panel (panel/1), no
  Qt: `FIELDS`, what the engine draws from (size, angle, dutch tilt, POV and
  seen by, camera side, looking at, lens, aspect ratio, movement, the set's
  light, key, characters with their variation, props), each with its
  `ShotPicture` column, group, label, unit and options; `choices(film, sid)`
  (the catalog's options, the bible's characters and props, the set's marks
  and light states, each character's variations); `values(picture)`;
  `change(film, sid, {field: value})` writes them in one group as the
  storyboarder, each changed field's origin dropped, a number written as
  text (`,` read as `.`), empty clears; a record the writer saved since it
  was read is read again and only these fields are put on it (`StaleRecord`,
  3 tries); a value the catalog refuses is `ValueError` naming the field,
  nothing written.
- `storyboarder/output.py` — the board as pages (output/1): `layout(shots,
  per_page, scene_pages)` (2, 4 or 6 a page; a scene on a new page, its
  heading on top, or the scenes running on), `paint(painter, rect, film,
  page, n, total, board_dir, per_page)` (each drawing in its proportion,
  name and camera line, the passage and description cut to three lines, a
  shot not drawn yet an empty frame; the film's name, date and "page n of
  m" at the foot), `pdf(path, …)` (A4 landscape, 300 dpi, `QPdfWriter`,
  written to `<name>.novo` and renamed).
- `storyboarder/outputtab.py` — the Output tab (output/2): shots a page (6 /
  4 / 2) and a page per scene, kept in the settings; the pages drawn as
  they will print (`output.paint`), again when the board changes, only
  while the tab is shown; Save PDF… (`<film>-storyboard.pdf` proposed in the
  film's folder, then the last folder used).
- `storyboarder/panel.py` — the Panel tab (panel/2): the drawing large
  with "drawing…" / out of date / not drawn and its warnings; the shot's
  name, scene heading, passage (read only), description and position as
  written; the controls of `shot.FIELDS` grouped Framing / Camera / Light /
  Who (lists, number boxes with their unit, check lists, a variation per
  character in the frame); an empty field says what the drawing uses
  ("in use: eye level"). Signals `edited(sid, {field: value})` and
  `step(±1)` (Previous / Next, Page Up / Page Down), `open_blender(sid)`
  (Open in Blender), `rebuild(sid)` (Rebuild from the parameters…, shown
  only for a shot edited by hand; the window asks, keeps the hand-made
  scene aside and queues the shot first); a shot edited by hand says its
  parameters no longer change the drawing. A refresh never rewrites a box that has the focus.
- `storyboarder/settings.py` — `store()` (an .ini in the user's settings
  folder, never in a film), `recent()`, `add_recent(root)` (8, newest first).
- `tests/qt_ajuda.py` — the window off screen (`QT_QPA_PLATFORM=offscreen`),
  its settings in a temporary folder; `tests/test_janela.py`,
  `tests/test_abrir.py`, `tests/test_ao_vivo.py` (a second process writes as
  the writer), `tests/test_prancha.py` (`filme_neutro.make(root,
  three=True)`: three shots in two scenes), `tests/test_fila.py` (the queue with a stand-in
  engine), `tests/test_uma_janela.py` (the second start is a real second
  process), `tests/test_plano_mudar.py` (`shot.py`, a writer's save
  meanwhile kept), `tests/test_painel.py` (the Panel tab), `tests/test_a_mao.py` (Open in
  Blender, a save followed, edited by hand said, the way back), `tests/test_saida.py` (layouts, a PDF), `tests/test_aba_saida.py` (the
  Output tab). In tests `storyboard.BLENDER` points at nothing, so no real
  Blender is started, and every window is closed after each test.

### Windows

From WSL, with `MOCAP_CONTRACTS` as above:

- `windows/install.sh` — puts the engine, `mocap-contracts` and a venv in
  `%LOCALAPPDATA%\mocap-storyboard-dev\` and writes `storyboard.bat` there,
  and `storyboarder.bat [<film root> [--cena n]]`, the window (`pythonw -m
  storyboarder` through `start`, so it returns at once and shows no
  console).
  From then on it needs no WSL. Run it again after changing the engine.
  It reads the film's database only, where the writer saves (film-database
  writer-storage); nothing is converted before drawing.
- `windows/test.sh [pytest args]` — the tests with the Windows Python, on a
  copy of their own (`src\`), not the installed one (`app\`).
- `windows/env.sh` — sourced by both: one venv per lockfile.
- `requirements.in` → `requirements.lock`, hashed, for both systems: `uv pip
  compile requirements.in --universal --python-version 3.12 --generate-hashes
  --only-binary :all: -o requirements.lock`.

## How to run

```bash
pip install bpy==5.2.2 opencv-python-headless numpy

# MPFB2 mesh and targets (CC0)
git clone --depth 1 https://github.com/makehumancommunity/mpfb2.git
export MPFB_DATA=$PWD/mpfb2/src/mpfb/data

cd mocap-storyboard/scripts
out=/mnt/g/Yara/storyboard
python3 close_cena.py 1560 768 90 $out/imagens/close.png $out/cenas/close.blend
python3 tinta.py $out/imagens/close.png $out/imagens/close_pontos.json $out/imagens/close_tinta.png
```

Without a GPU, 1560 × 768 at 90 samples takes about 6 minutes.

## State (2026-12-20)

First test: the close-up of panel 4 of a test page (the page's sheet:
cameras, light, palette, objects per panel, in a private claude.ai
artifact, https://claude.ai/artifact/MGSre9rTJyfFvHrResFE9b). Order:
panel 5, panel 4, then the rest only if the close-up convinces.

Open:
- Skin too smooth in the inked version: marks are missing (dark circles,
  a mole, a scar).
- Jagged eyebrows in the ink.
- Helmet too new: scratches, a sticker, her name.
- Empty cabin background.
- Next hard test: a bare face, talking.

## Key facts / gotchas

- The scripts are still made for that one scene (the character, helmet
  and page are written into them): film material in the repository,
  accepted for now (Rafael, 2026-12-20); a neutral, reusable version is
  the work to plan.
- `lineart_bake_strokes` bakes the scene's whole frame range; the engine
  narrows it to one frame, or every line comes out 250 times.
- The engine runs in a venv, not Docker: it has to start the Windows Blender
  (approved by Rafael on 2026-12-21, `DEPENDENCIES.md`). In WSL:
  `~/.local/share/mocap-storyboard/venv`.
- The same scene drawn twice can differ (about 2% of the pixels in the one shot
  measured, 2026-12-21), so drawings can't be compared by hash.
- `monta_quadro.py`: a shot with no set and no subject has nothing to frame,
  so medium and close-up come out the same.
- `tests/para_o_banco.py` moves a test film into its database the real way:
  the converter, then `migrar.py`.
- The tests use stand-ins for Blender and the tracer. Checked by hand on a copy
  of a film on 2026-12-21: files and database, a scene edited in Blender, runs
  killed at eight moments.
- The first scripts (`close_cena.py`, `tinta.py`, `rascunho_pagina.py`) are not
  under the `mocap-workflow` stack: `pip install` on the host, no lockfile, no
  tests. MPFB2's data is CC0; `bpy` is GPL.
