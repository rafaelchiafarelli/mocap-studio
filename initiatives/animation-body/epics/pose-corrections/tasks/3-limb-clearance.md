# 3. Limb clearance

Captured motion puts limbs against the body: arms against the trunk, hands and forearms on the hips, thighs
together. Bare skin can touch, but clothes need room between the two surfaces, and the cloth solver stops when cloth
is pinched with none. This task measures every body-to-body contact and near contact of a motion and moves the limbs
just enough to leave the room declared for the clothes. It is meant to run on every captured motion, not as a
one-off fix (Rafael, 2026-11-30).

**Why now:** in `human-model/investigations/rig-danca` every ZOZO garment run stopped between frames 135 and 140
("object 0 is caught by the pinned vertices of object 1"). `vestir_prende.py` found the cause, measured on Cibele's
jacket and shorts (`conjunto_v1`, CMU walk 16_16):
- the upper arm runs 2-3 mm from the side of the chest from frame 126 on;
- the forearm reaches the hip from frame 136 on;
- the groin was clear.

Details are in `HANDOFF-vestir-2026-11-29.md`, section "Where the runs get caught".

## Contract

**In:**
- An MPFB body with its rigify.human rig and a motion on it: the retargeted capture, e.g. a `caminhada_*.blend`
  from `caminhada_cmu.py`.
- A **declared clearance file**, one entry per pair of body parts, in metres. Each entry is the room the clothes need
  there; Rafael sets the values, and the code never infers them. Starting pairs:
  - upper arm ↔ trunk;
  - forearm and hand ↔ hip and trunk;
  - thigh ↔ thigh;
  - hand ↔ thigh.

**Out:**
1. **Contact report** (JSON): for each declared pair, the frames where the two parts come closer than the declared
   clearance, the smallest distance, and where it happens (body height, part).
2. **Corrected motion** (`.blend`): the limbs turned at their roots (shoulder abduction, hip abduction, elbow) by
   the smallest angle that restores the clearance. The correction is smoothed in time, so it eases in and out with
   no jumps, and leaves the rest of the motion as captured.
3. **Correction report:** for each limb, the largest angle added and the frames it covers, so Rafael can judge how
   far the motion moved from the capture.

**Done when:** on Cibele's walk (CMU 16_16), with clearance of at least two cloth layers under the arms, the
jacket-and-shorts run (`vestir_conjunto_cibele`) passes frame 140 and runs to the end of the clip, and Rafael accepts
how the corrected arms look.

## Dependencies

- Epic `clean-body`, and tasks 1-2 of this epic (done).
- `human-model/investigations/rig-danca`:
  - `caminhada_cmu.py`, the retarget;
  - `vestir_prende.py`, the contact measurement to grow from;
  - `vestir_t_exportar.py`, which already turns limbs by direction (`arms`, `legs`, `thumbs`).
- Blender (the opensew test copy, as rig-danca uses), numpy, libigl.
- The interim test fix made before this task: `--bracos-abertos` in `vestir_t_exportar.py`, a fixed shoulder
  abduction during the walk (2026-11-30). This task replaces it with a measured, per-frame correction.

## Pre-work

- Rafael declares the clearance values per pair, or approves a proposed set: e.g. 2 × (cloth thickness + contact
  gap) per layer between the surfaces.
- Agree where the declared clearance file lives: per character in the film root, or per garment set.
