# human-model — the human model's tools

**Role:** code and tools for the human model, in this repository for now (Rafael, 2026-11-03). Pruned on 2026-12-07 (Rafael: "remover o que deu errado e focar no que vai dar certo"): what is left is the capture front end, the MPFB body with its Rigify controls and limits, the breast springs, the tape measure and the garment work (dress as cloth, opensew, ARADEFE patterns, ZOZO, GarmentCode; Rafael brought it back the same day). Everything removed (the layered anatomical body and its build, `hmcore`, the tetrahedral tissue, the skin waves, the pendulum hands, the editor add-on) is at tag `arquivo/modelo-humano-2026-12-07`; its review files on G: are untouched. The next work is planned in `initiatives/corpo-molas/`. Start with [docs/README.md](docs/README.md).

**Entry points:** `investigations/rig-danca/monta.sh` (body, controls, captured motion, springs, dress); `investigations/pose-capture/two_cameras.sh` (the capture); `blender_run.py` runs one Blender script; `hm.sh` runs a command in Docker.

**Inputs → Outputs:** an MPFB body `.blend` and two phone videos of a take → numbered `.blend` files with their `.bat`, in `G:\mocap-studio-downloads\review\<date>\`.

## Files

- `blender_run.py`: runs a script in Windows Blender from WSL, auto-run off.
- `hm.sh`: runs a command in Docker, with the repository at `/repo` and G: at `/mnt/g`; `--ref` uses the reference image (MediaPipe, OpenCV) and mounts C: read-only.
- `Dockerfile`, `requirements.in`, `requirements.txt`: the plain image (numpy, scipy, pytest; also nibabel and scikit-image, which only archived code used).
- `Dockerfile.reference`, `requirements-reference.in`, `requirements-reference.txt`: the image of the capture and `tools/check_reference.py`. It cannot be rebuilt from scratch: bug `initiatives/bugs/epics/human-model/tasks/27-reference-image-cannot-rebuild.md`.
- `ATTRIBUTION.md`: the credits a film has to carry. It still lists the sources of archived work, whose files on G: carry them.
- `docs/`: `README.md` (where things stand, in Portuguese for Rafael), `transformações/` (the maths of each capture step, Portuguese, Typst and PDF) and `opensew2/` (the opensew-2 garment flow, draw.io and Markdown, Portuguese).
- `investigations/`: `pose-capture/` (the capture front end and `rig_body.py`) and `rig-danca/` (Rigify controls with limits, motion, hands off the body, breast springs, measuring, garments and patterns): see each folder's `CLAUDE.md`.
- `blender/`, `tools/`, `references/`, `hm_editor/`: see each folder's `CLAUDE.md`.

## Key facts / gotchas

- Blender is the Windows build; paths passed to it must be under `/mnt/g` or `\\wsl.localhost`: `blender_run.py:8`.
- MPFB and the portable Blender with it live on G: (`apps\blender\5.2.2\`); Windows' own Blender lacks MPFB.
- The suite: `hm.sh pytest` (`pytest.ini` points at `investigations/`), plus `hm.sh --ref python human-model/investigations/pose-capture/test_two_cameras.py`, since no image has both pytest and OpenCV (bug 27; `investigations/pose-capture/conftest.py`).
- Film-neutral: a character's parameters live in the film root.

## Touchpoints

`initiatives/corpo-molas/`, `initiatives/bugs/epics/human-model/`, `initiatives/faces/faces.md`, `DEPENDENCIES.md`.
