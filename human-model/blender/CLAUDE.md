# blender — shared Blender helpers and the face scripts

**Role:** scripts that need `bpy`, kept after the 2026-12-07 pruning: `hmblender.py`, which the investigations import, and the face work of initiative `animation-face` (faders, lip contact), which the pruning left alone. The rest of this folder (the layered body's build, walk, folds, skin waves, muscles) is at tag `arquivo/modelo-humano-2026-12-07`. Run with `../blender_run.py`, so auto-run stays off and drivers use simple expressions only.

**Entry points:** each script, with its arguments after `--`.

**Inputs → Outputs:** a `.blend` (`--blend`) → `.blend` files, measurements, frames.

## Files

- `posed_mesh.py`: reads the posed skin with helpers (Mask and Subsurf off), and measures where its triangles shrink against the rest mesh; used by the lip-contact scripts.
- `face_character.py`: the animation body's woman with eyes, teeth, tongue, eyelashes and the 52 ARKit shapes (Faceunits 01, CC0), ready for the mouth faders (`--blend`; initiative `animation-face`).
- `face_video.py`: plain close-up frames of a face, following the head, with display colours and textures so eyes show their irises; `boca_perfil` and `boca_tres_quartos` frame the mouth up close (`--blend`).
- `lip_contact.py`: the lips seal at an M (as much as the faders' `mouthPress` asks), each point of a lip's edge meeting its partner on the other lip halfway, and at an F the lower lip goes to the upper incisors' edge (as much as `lipBite` asks); lips never go into the teeth; the give spreads into the lip; baked as a shape key per frame with contact, fader `lip_contact` on `HM_controls`. Re-run after the faders change (`--blend`; initiative `animation-face`, epic 2).
- `face_dump.py`: the face's skin motion per frame, the rest skin and the face bones' weights, for `tools/face_tissue.py` (`--blend`).
- `lip_contact_check.py`: per frame, the gap between the lips in 2 mm strips across the mouth, the share that touches, the lower lip against the upper teeth, and lips inside the teeth; with a folder, SVG cuts through the mouth at each M and F (`--blend`).
- `hmblender.py`: shared helpers: meshes, drivers, render setup.

## Key facts / gotchas

- The face scripts were written for the animation body's woman, which the archived build made (files on G: under `review\2026-11-1*`); they have not been run on an MPFB body rigged by `../investigations/pose-capture/rig_body.py`.

## Touchpoints

`../investigations/` (import `hmblender`), `initiatives/animation-face/`.
