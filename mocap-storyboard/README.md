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
  is written.
- `scripts/traco_svg.py` — turns that into the SVG: flat colours, shadows,
  lights (warm and cold apart), hatching, one line layer per collection, and
  motion marks with `--tremor <layer>`. Needs `opencv-python-headless`, `numpy`.

```bash
blender -b panel.blend --factory-startup --python traco_blender.py -- <folder>
python3 traco_svg.py <folder> panel.svg [--tremor <collection>]
```

What the `.blend` must have: one top-level collection per drawing layer, a
camera, lights; each material's viewport colour is its ink colour, and a
material named `*_luz` is drawn as lit. About 9 s per panel on the RTX 4080.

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
- The line engine has no tests yet and reads no annotations from the writer:
  camera and pose are set in the panel's `.blend`.
- Not under the `mocap-workflow` stack yet: `pip install` on the host, no
  Dockerfile or lockfile, no tests. MPFB2's data is CC0; `bpy` is GPL.
