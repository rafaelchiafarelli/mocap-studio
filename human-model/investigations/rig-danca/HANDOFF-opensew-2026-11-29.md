# Handoff: sewing the ARADEFE outfit without opensew's springs (2026-11-28 evening → 2026-11-29)

For the next session. It follows [HANDOFF-opensew-2026-11-28.md](HANDOFF-opensew-2026-11-28.md) (read that first: where
the Blenders, the spike and the patterns are). Rafael stopped the work on 2026-11-29: "está regredindo em performance",
and asked for this record of **what was tried and what got worse than the attempt before it**. Ask him before
building anything new.

## Where things are

- Code committed on mocap-studio branch `rig-danca` (2026-11-29): `opensew_ard.py` (new options below),
  `opensew_fisica.py` (new), `CLAUDE.md` (notes).
- Review files:
  - `G:\mocap-studio-downloads\review\2026-11-28\conjunto_ard_*`, each with a LEIA and `.bat` files;
  - `G:\mocap-studio-downloads\review\2026-11-29\conjunto_ard_*` and `teste_*`, each with a LEIA (attempt number,
    what changed, result) and `.bat` files. `teste_colisao_padrao`, `teste_descida_120` and `teste_v4_grupos` are not
    in the table below; their options were not recorded;
  - `conjunto_ard_v5_repouso` holds only the montado file: its run was interrupted.
- The best result so far is `review\2026-11-29\teste_atrito20\conjunto_M_alinhavado.blend` (see the table).
- Tutorials Rafael pointed to are summarised under "What the tutorials do". The downloads, frames and transcripts are
  in the session scratchpad only (lost on cleanup). Keep no copies in the repository: downloading went against
  YouTube's terms, and Rafael allowed it for study.

## opensew_ard.py options (all off by default; the plain run is unchanged)

| Option | What it does |
|---|---|
| `--mapa` | Each seam numbered (C01–C17 jacket, S01–S18 shorts) and coloured: drafted, both edges + some springs; sewn, the welded edge and its open parts in red. Legend `*_legenda.txt`. |
| `--cores` | One strong colour per piece, the same on the garment and on the flat pattern piece (front waistband blue, as Rafael asked). |
| `--corrigir` | ≥3 mesh points per seam edge, plus `arrange_by_seams`, which moves pieces to shorten seams. **The arrangement made things worse; do not use it.** |
| `--alinhavar` | Sewn without opensew's springs. `baste` brings each seam's edges together: the pattern lengths are kept, and pieces stay 5 mm outside the body and the garments under them. Then every seam is welded at once and the cloth settles. Implies the ≥3-points rule. |
| `--pose-t` | Drafted, basted and welded with the arms raised (`--braco-graus`, default 20° below horizontal), then the arms go down to MPFB's rest pose while the cloth settles (`--descida` frames, default 50). |
| `--atrito-descida F` | The body's cloth friction while the arms go down (opensew's is 60). |
| `--pontos-iguais` | Each seam welded one vertex to one vertex: the shorter-spaced edge is split at the other's points, instead of several vertices being merged into one. |
| `--colisao-fina` | Body collision thickness 1 mm and cloth distance 2 mm, as in the tutorials (opensew uses 2 / 4 mm). |
| `--fotos` | The cloth kept as hidden objects `quadro_NNN_<garment>` at a few frames of the settle. |
| `--sentido-auto` | Go back to opensew guessing each seam's direction (see attempt 9). |

Seam directions are now declared per seam as the 5th element of the seam lists in `opensew_ard.py`.

`opensew_fisica.py BLEND OUT.blend [--quadros 120] [--fixar 5]` puts opensew's cloth back on a sewn (frozen) outfit,
with the MPFB rig posable.

## What was tried, in order, and what it did

"Worse" means worse than the attempt before it, as Rafael saw it or as measured.

| # | Attempt (review folder) | Result | Compared with the one before |
|---|---|---|---|
| 0 | Original build, opensew's springs (`2026-11-28\conjunto_ard`) | "horroroso" | – |
| 1 | Seam map (`2026-11-28\conjunto_ard_mapa_costuras`) | Diagnosis only. The seams that opened had started 15–35 cm apart with springs through the body; four waistband seams had no springs at all. | – |
| 2 | `--corrigir`, greedy per-piece arrangement on a wide grid (`2026-11-28\conjunto_ard_corrigido`) | It spun the shorts' back pieces round. | **Worse**: shorts seams that had closed opened (S04, S05, S06, S08, S14). |
| 3 | `--corrigir`, local descent (`2026-11-28\conjunto_ard_corrigido_v2`) | Shorts all closed; the neckline closed. | **Worse**, in Rafael's words: "os ombros estão totalmente errados… novamente". The arrangement had moved the back up 4 cm and the sleeves, undoing a shoulder fit that worked. Hood over the face, sleeves through the hands, waist pulled in. With physics on: a "ventania". |
| 4 | `--alinhavar`, 300 iterations (`2026-11-28\conjunto_ard_alinhavado`) | Shoulders and neckline stayed open: the edges got stuck where they would meet inside the body. | – |
| 5 | Meeting point pushed outside the body (`..._alinhavado_v2`) | The shoulders still had a 2–3.5 cm gap: the piece stretched at the seam instead of sliding. | Not better. |
| 6 | 800 iterations, the seams held closed (`2026-11-28\conjunto_ard_alinhavado_v3`) | **Every seam welded.** The jacket hangs on the shoulders. | **Better.** Rafael: "melhorou, mas não está bom". Lumpy, a back-shoulder spike, crumpled hood. The ventania persisted, measured: ~0.9 mm/frame, not decaying, worst on the left side between waist and hip by the arm. |
| 7 | `--pose-t`, arms level, with `--pontos-iguais --colisao-fina` (`2026-11-29\conjunto_ard_pose_t`) | The arms came out of the sleeves while going down. | **Worse.** Cause: with a level arm, opensew's "away from the body" direction at the shoulder is the arm itself, so the drafted sleeve covers half the arm (6 of 12 sectors). The basted sleeve then closed beside the arm. |
| 8a | Arms 20° below level (`..._pose_t_v2`) | Sleeves round the arms. | The shoulder skin showed through the cloth at the top of both shoulders. |
| 8b | Same, opensew's collision distances (`..._pose_t_v3`) | Shoulder still pierced. | Same. |
| 8c | Body friction 5 while the arms go down (`teste_atrito5`) | Shoulders covered. | Sleeves bunched at the elbows, forearms bare. |
| 8d | Arms 35° below level (`teste_braco35`) | The jacket fell off. | **Worse.** |
| 8e | Friction 10 (`teste_atrito10`) | Left sleeve bunched. | – |
| **8f** | **Friction 20 (`teste_atrito20`)** | **Best so far**: shoulders covered, sleeves on the arms to the wrists. | Still has a jagged neckline, a crumpled hood, a knot at the front of the waist, a small spike on the right shoulder. Physics not checked on it. |
| 9 | Seam directions declared (`2026-11-29\conjunto_ard_v4`, with friction 20) | Shorts: the waist knot is gone. **The jacket falls to the waist.** | **Worse** than 8f. The six corrected seams are listed under "Measured facts" below. |
| 10 | 9 with opensew's weld (`teste_v4_solda_opensew`) and friction 40 / 60 (`teste_v4_atrito40/60`) | Falls in every case. | Not the weld (largest welded group 3 vertices), not the friction. |
| 11 | Snapshots of 9 (`teste_v4_fotos`) | Intact, sleeves round the arms (12/12 sectors) up to frame 30. From frame 50 to 90 the arms go down and the sleeves stay in the air, then everything falls. | Diagnosis. |
| 12 | Basting in the rest pose with the corrected directions (`conjunto_ard_v5_repouso`) | Interrupted by Rafael; only the montado file exists. | Unknown. |

### Why 9 made the jacket worse (likely, not proven)

In 8f the hood was sewn backwards and made a tight, twisted collar round the neck. That collar held the jacket up
while the arms went down. With the hood sewn the right way, the wide neckline and dropped shoulder hold nothing.
The arms then slide out of the sleeves, and the jacket falls. The T-pose descent only worked by that accident.
Attempt 12 was to test whether basting in the rest pose (as in 6, no descent) with the right directions is better
than 6.

## Measured facts worth keeping

- **opensew guesses each seam's direction** (`auto_flip`) from how far apart the drafted pieces lie, and got 6 of 35
  wrong on this outfit:
  - **S09:** the shorts' waist knot, there since the first build;
  - **C04:** the right shoulder, twisted (the spike);
  - **C13, C14, C16, C17:** hood to neckline (the jagged neckline).

  Each was checked against the corner order of its edges. Which end meets which is pattern data: give it, never let
  it be guessed.
- **A level arm breaks opensew's sleeve wrap.** Keep arms ≥ ~20° below horizontal when drafting.
- **Pinned between two colliders, the cloth jitters.** The ventania of 6 sat between the left arm and the hip. It was
  not caused by: the shorts, self-collision, air damping, shrink, solver quality, collision quality or impulse clamp.
  The pin by tightness halved it.
- **The body's friction (60, opensew)** keeps a jacket on the shoulders, but stops the cloth sliding over the
  shoulder as the arm goes down: the deltoid pierced the cloth. Friction 20 during the descent was the compromise in
  8f, with the wrong seam directions.
- **The baste** (`--alinhavar`, 800 iterations) welds every seam of both garments. Strain on the cloth after basting:
  median 0.3–0.8 %, p95 8–27 %.

## Gotchas found (cost time)

- **Measurement through `sim.sim_cage_only` switches the cloth off.** A garment measured that way read 0 mm moved, and
  the first ventania report was wrong. Evaluate with the Subsurf hidden instead (`opensew_fisica.py` does now).
- **The hidden pre-weld copy (`alinhavo_antes_da_solda_*`) showed in renders** until `hide_render` was set. The 2026-11-28
  v3 check renders had it overlapping the garment; part of the "lumps" described to Rafael may have been that.
- **Collection reuse:** a removed parent collection left its children behind. `draw_map` removes them recursively.

## What the tutorials do (PIXXO 3D "Make A Hoodie In Blender", "Make A Shirt"; Ghost Studios "Creating Clothes using Cloth Simulations")

- The character starts in a T pose (arms up) and is animated down to rest while the cloth simulates.
- The garment is a hand-modelled box mesh close round the body, not a flat pattern. Faces are near-square, mirrored.
- Seams are a single deleted row of faces, so the gap is 1–2 cm and no seam crosses the body.
- Paired edges have the same number of vertices. Where they don't (the hood), vertices are merged by hand.
- Blender's own sewing: max sewing force 12, shrink 0.1, self-collision on, quality 5–15, body thickness outer
  1 mm. Hand fixes after each run.
- Not pattern-accurate. The author admits gaps that do not close, fixed by "giving it more mesh" there.

## Open, for Rafael to decide

1. **Was attempt 12 better?** Basting in the rest pose (no T pose, no descent) with the right seam directions. If the
   jacket stays on and the waist knot and spike are gone, it beats 6 and 8f.
2. **Whether to keep going with opensew plus our baste, or go to a garment simulator.** Marvelous Designer or CLO:
   commercial, they import pattern-CAD files, and the result goes to Blender. Rafael said on 2026-11-28 he would look
   for other solutions himself.
3. **The physics check (`opensew_fisica.py`)** was only run on attempt 6. The ventania is unresolved.
4. **Cuffs (PUNHO) and the hood lining** are still left out. The sleeves end open at the wrist.

## Decision after this handoff (Rafael, 2026-11-29)

Pause opensew + our baste. Rafael will first use ZOZO's ppf-contact-solver Blender add-on himself
(<https://github.com/st-tech/ppf-contact-solver>, solver Apache-2.0; Blender 5+, CUDA 13.2+, driver 580+, native
Windows executable) and try to reproduce its tutorial. He then hands over the working path, and the goal becomes
**parametric garments and a garment generator for his characters**: start from something that already works, change it
for our needs later. What its docs say matters for us: contact is penetration-free and strain is limited, which
targets the ventania and the pierced shoulder; but its sewing ("Merge", loose edges as stitches) is a soft force that
needs seam edges already close, so placing the pieces (our baste) is still needed.
