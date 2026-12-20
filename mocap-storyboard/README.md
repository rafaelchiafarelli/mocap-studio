# mocap-storyboard — SDXL storyboard attempt (parked)

Saved as found on 2026-12-20 so the work is not lost. **It never rendered a
frame**: the files under `models/` were 179 KB HTML pages (failed downloads,
not weights), so ComfyUI had nothing to load. Weights are git-ignored.

What it was meant to do (2026-12-13):

- `claude-skill/claude-compiler.md` — a prompt for an agent that reads the
  writer's film root (`bible/scene-index.json`, one scene's lines, its
  annotations and bible items) and writes `storyboard/shots/scene-<n>.json`.
- `src/schema.py` — that shot file as a pydantic model (`mocap-storyboard/v1`).
- `src/blender_blocking.py` — Blender script: camera + proxy actors, depth pass.
- `src/render_pipeline.py` — sends the depth pass to ComfyUI (SDXL + depth
  ControlNet + IP-Adapter) and saves the image under `storyboard/renders/`.
- `src/board_index.py`, `src/export_board.py` — index of the boards, HTML board.
- `docker/` — image with Blender 5.2.2 and ComfyUI v0.3.10; `run.sh <film-root> [scene]`.

Conflicts with standing rules, to settle before reviving it: `mocap-previz`
says "no AI-generated images"; ComfyUI is reached over HTTP, not Harpia; it
lives at the root of `mocap-studio` instead of its own repository. The
storyboard work that gave results is in `mocap-previz` (`yara/`, Blender
render + ink), see the root `README.md`.
