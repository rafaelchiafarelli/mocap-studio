# Handoff: made-to-measure patterns and staged sewing in ZOZO (2026-11-29, afternoon to night)

For the next session. Rafael stopped the work with: **"estamos com o passo atropelado em algum lugar"** (a step got
rushed or skipped somewhere). Before building anything, **talk with him about which step that is**. Candidates are
under "Where a step may have been rushed". It follows
[HANDOFF-opensew-2026-11-29.md](HANDOFF-opensew-2026-11-29.md), where opensew was paused for ZOZO.

Nothing from this session is committed. The scripts are untracked in this folder, and `CLAUDE.md` is modified. Commit
only by path, and only if he asks. The `mocap-blender` submodule change is not this session's.

## Names and decisions (Rafael's)

- **Cibele** is the ARADEFE MPFB woman (`review\2026-11-29\caminhada_pose_a\caminhada_16_16.blend`, object `corpo`,
  rigged). **Carla** is `review\2026-11-15\corpo_novo\2nd_test_female.blend` (object `Human`, no rig).
- **Path B:** patterns plus sewing, with ZOZO as the simulator. MPFB is not a pattern tool.
- **Patterns are altered by pattern-making rules, never by scaling.** The guide is
  `G:\mocap-studio-downloads\models\como_redimensionar_molde.md`: lengths first, girths ÷ 4 at the sides, limbs ÷ 2,
  matched seams, base size from the governing measure.
- **Base body per size: ABNT NBR 16933.** The ARADEFE table is not accessible. Only size 40 (= M), colher, is
  published in papers. The other sizes are graded as ARADEFE grades.
- **"Comprimento do corpo" is a design value he sets.** It is not a body measure.
- **Flag to track:** Cibele's sleeve was shortened 20.5 cm by the sleeve rule. He said "a manga parece OK", but 20 cm
  seems a lot. Do not change the pattern for now. The tape's arm length (a joint path) looks short: 46.2 cm at 1.60 m.
- **His sewing order:**
  - jacket: front+back (sides and shoulders), then sleeves into the armholes, then close the sleeves, then the hood
    one side at a time, and only then the two halves together;
  - shorts: front right with left, then the sides, then back right with left, then thighs and crotch.

## What exists

| Step | Script(s) | Output (`G:\mocap-studio-downloads\review\2026-11-29\`) | State |
|---|---|---|---|
| Body measures | `medir_fita.py`, `fita_extra.py`, `medir_extra.py` (the editor's tape plus contorno de cava, gancho total/frente/costas, gancho sentado with the rig seated) | `medidas_corpo_molde\` (`medidas_*.json` hold all of them) | Done. `medir_corpo.py` is superseded: it got the bust wrong |
| Pattern sizes | `medir_molde.py` | `medidas_corpo_molde\molde_medidas.json` | Done |
| Alteration engine | `molde_ard.py` (pieces and seams as data), `molde_ajuste.py`, `abnt_base.json`, `fichas_ard.json` | `moldes_ajustados\` (blue original against red altered, `LEIA_moldes.txt`) | Done; no seam mismatch except the gathered waistband |
| Flat pieces round the body | `molde_em_volta.py` | `moldes_em_volta\` (`_zozo.blend` has the colliders and the ZOZO connection) | Done; Rafael checked the seams there |
| Collider | `molde_colisor.py` | in `moldes_em_volta_colisor.blend` / `_zozo.blend` | Done |
| B4: rolled onto cylinders | `molde_aproximar.py` | `moldes_aproximados\` | Superseded by staged sewing. Rafael said the problem was the sewing order, not the pose |
| Staged sewing | `costura_exportar.py` (Blender), `costura_zozo_rodar.py` (the solver's own Python, via `rodar.bat` / `rodar_pinos.bat`), `costura_importar.py` | `costura_zozo\` (`LEIA_costura_em_etapas.txt` has every number) | See below |

**ZOZO is installed:**
- add-on 1.0.16 in the opensew test Blender, both the Windows copy and the WSL copy;
- solver at `G:\mocap-studio-downloads\apps\zozo\solver-2026-11-25-15-15`;
- Rafael connected the add-on in the GUI, and it works.

## Staged sewing: results

1. **Without pins** (`saida\`, `costura_em_etapas.blend`). One solve per stage, each starting where the last
   ended. While sewing: gravity off, inactive momentum, and the pieces not yet sewn held by pins. The last stage
   settles with gravity.
   - Cibele: jacket and shorts on, recognizable.
   - Stretch piles up from stage 2 on, because each solve takes its start as the rest shape. At the end the mean is
     3–6 % and the p99 30–45 %.
   - Carla: one sleeve stayed 9.7 cm open. Her band stayed 21 cm open, and the shorts slid to her thighs.
2. **With pins** (`saida_pinos\`, `costura_em_etapas_pinos.blend`). Each stage starts flat and pins carry the cloth
   to the last result.
   - Stretch reads under 0.1 %. **But the cloth is crumpled, with the body through it, from stage 2 on.** Small folds
     keep edge lengths, so stretch did not show it; I celebrated the numbers before looking at the images.
   - At pin release the cloth jumps about 13 cm off the target (`saida_diag\`). Suspected cause: bending with a flat
     rest. Not confirmed.
3. **Failing in both versions:**
   - the right hood half (CCD failed). It also fails without the front overlap seams (`saida_teste_capuz\`).
   - the band. The elastic gather is not simulated: the band is 0.92 × waist and must gather much longer waist edges.

## Facts found (keep)

- **ZOZO takes a shell's rest shape from its starting geometry.** The UV only orients it (`builder.rs`
  `shell_rest_frame`). Placing a piece by stretching it changes the garment.
- **Stitch stiffness cannot be keyframed**, so a sewing order means separate solves.
- **The solver returns vertices in its own order.** Match them through frame 0, which is the input. Nearest-point
  matching works; rounding keys failed.
- **A scene with every dynamic vertex pinned hangs the solver.**
- **Coplanar touching pieces are refused** as self-intersections. The shorts' right side is 1 cm out, and the bands
  3 cm out and 1 cm up.
- **The shorts' pieces start 5 cm under the waist** (the band is on top). opensew_ard.py put their top at the
  natural waist.
- **ABNT size 40 colher:** bust 92, waist 74, hip 100, underbust 80, neck 37, shoulder 12, shoulder width 39,
  upper arm 30, bust height 24, bust span 19, hip height 20, front body length 36, back 40.

## Where a step may have been rushed (to discuss with Rafael)

- **From the flat stage straight into ZOZO**, with no check of the first sewn stage by eye or by him. Stage 1 is
  good; stage 2 (sleeves into the armholes) is where things go wrong in both versions.
- **Material.** The "Wool" preset stands in for moletom, and the stitch stiffness and frame counts were never tuned.
  One small test (two flat squares sewn) was never made.
- **One garment at a time on a static A-pose body.** Hood and band problems may need their own small tests first:
  the hood sewn on its own, and the elastic band on its own.
- **The elastic waistband needs a model** before any shorts can hold on.
- **Validation by numbers alone:** stretch missed crumpling. Add a check against folding or crumpling (bending
  angle, or a normals check), and look at images before reporting.
- **Several changes per run in the pins attempt** (flat start, pins, anchor, momentum). The lesson of the 2026-11-29
  opensew handoff still applies: change one thing at a time.

## Commands

```
# export (Blender, WSL copy of the test Blender)
~/apps/blender-5.2.2-opensew/blender -b --python human-model/investigations/rig-danca/costura_exportar.py -- \
  /mnt/g/.../costura_zozo/entrada cibele /mnt/g/.../caminhada_pose_a/caminhada_16_16.blend /mnt/g/.../moldes_ajustados/molde_cibele.json
# sew (Windows, solver Python): copy costura_zozo_rodar.py next to rodar.bat first
cmd.exe /c 'G:\mocap-studio-downloads\review\2026-11-29\costura_zozo\rodar.bat cibele shorts 60 90'
# import
~/apps/blender-5.2.2-opensew/blender -b --python human-model/investigations/rig-danca/costura_importar.py -- ENTRADA SAIDA OUT.blend
```

The repository's `costura_zozo_rodar.py` is the pins version, with momentum on during the move and the release
diagnostics. The no-pins run in `saida\` used the earlier version (no `move_to`). To go back to it, start each stage
from the last result (`asset tri = V`) and drop the pin move.
