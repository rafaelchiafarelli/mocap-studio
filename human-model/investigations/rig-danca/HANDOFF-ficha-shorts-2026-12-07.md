# Handoff: the parametric garment package, ARD-031 shorts sheet v2 → v3, and the integration with `dev` (2026-12-07)

For the next session. Rafael reads Portuguese. Everything he looks at goes in `G:\mocap-studio-downloads\review\<date>\`.

## Where the garment work stands

**Direction (Rafael, 2026-12-07):**

- A package of **parametric garments**: one script per garment, or per kind of garment. It takes the character's measures, alters the 2D pattern, then dresses the character. If the garment comes out big, it stays big.
- Floating cloth into place with seam springs, basting and pins is rejected ("absurdamente fraca").
- **Sources of truth, in order:**
  1. the character;
  2. the 2D pattern;
  3. the assembly: truths added to the pattern, saying where each cut and seam lies on the body and how pieces align, including creases, folds and loose cloth.
- **Why patterns:** Rafael sews. He must bring his own patterns in and export patterns for seamstresses.
- **One armature** moves the body (springs for muscle and fat) and the garment with it (weights from the skin, spring chains on loose cloth). The garment is placed at rest by the declared body lines, not simulated into place.

**Built so far (all in this folder, committed):**

- **`montagem_shorts_ARD031.md`:** the assembly sheet of the ARADEFE ARD-031 shorts. Draft 1 has Rafael's answers recorded at its top.
- **`medir_linha_cos.py`** (Blender): Cibele measured from a lowered waistband line. For each line it gives the girth and the crotch (front, back, total).
  - **Gotcha:** fita_extra's hull walk fails at 6 cm (back 51.4, wrong) and at 10 cm. Do not use those rows.
- **`ficha_shorts.py`** (plain Python): the shorts made to Cibele's measure. Output is a technical sheet in HTML + SVG:
  - front, back and side flats (schematic);
  - source pattern versus altered pattern, one colour per piece;
  - notches from the `.plt`;
  - the check table.
- **Output on G:** `G:\mocap-studio-downloads\review\2026-12-07\ficha_shorts\`:
  - `ficha_tecnica_v2\`: the sheet, its PNG and `molde_shorts.json`;
  - `molde_original_ARD031\` and `.zip`: the original pattern;
  - `medidas\cibele_linha_cos.json`;
  - the assembly sheet.

**Command:**

```sh
R=/mnt/g/mocap-studio-downloads/review
python3 human-model/investigations/rig-danca/ficha_shorts.py "$R/../models/conjunto_top_shorts/OneDrive_2026-11-28.zip" \
  $R/2026-11-29/moldes_ajustados/medidas_cibele.json $R/2026-12-07/ficha_shorts/medidas/cibele_linha_cos.json OUT_DIR
```

Screenshot it with headless Chrome:

```
"/mnt/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --screenshot=<win path> --window-size=1600,2700 file:///<win path>
```

## Rafael's pattern rules (decided 2026-12-07)

- **Ease:** at least 1 mm everywhere.
  - The waistband elastic is the body's girth on the waistband line + 1 mm, never a squeeze. Enlarge the pattern to get there.
  - **Check:** more than 1 cm of ease is fine, except leggings or other very tight garments.
- **Gathers:** they come from more band fabric than waist, never from a smaller waist.
- **Seam allowance:** 1 cm on all patterns.
- **Hem:** always a hem, two layers. "Corte a fio" on a tech sheet does not mean no hem.
- **Waistband seam:** at the centre back by default; a parameter per garment. ARD-031: centre front.
- **Rise:** a parameter per garment. ARD-031 is low: 5 cm under the waist is accepted.
- **Waistband fit:** it always has to be fitted ("acertar o cós sempre").
- **Crotch:** short or long, alter the pattern; never let the waistband slide (it would hurt walking).
- **Tie ends:** a per-character parameter (20 cm on Cibele).
- **Body side line:** in the middle between front and back.
- **Size differences:** spread over **all pieces, a little from each**.
  - Draft 2's rule ("the side strip takes the hip difference") narrowed ARD-031's strip from 7.1 to 4.5 cm. Rejected.

## Open: sheet v3 (next garment step)

1. **Spread the size difference over all pieces.** Replace `molde_ajuste.py` `alter_shorts` step 2 (side strips only) with a share per piece, proportional to each piece's width at the hip line: front, back and strip, on both sides. Keep the seams matched (the notches must still meet). `fichas_ard.json` `shorts_ARD031.quadril` describes the old rule and must change with it.
2. **Make the waistband fit a fixed step.** Today it is computed inside `ficha_shorts.run`. The rise below the waist stays a parameter (`--cos-abaixo`, 5).
3. **Ease check in the table:** flag any ease under 1 cm unless the garment is marked tight. Add a `justa` flag to the garment's sheet.
4. Write v3 to a new folder `review\<date>\ficha_shorts\ficha_tecnica_v3\`, so v2 stays. Rafael wants every intermediate kept.

**After v3** (agreed in principle, not planned yet):

- trace the modelista's lines on Cibele;
- place the pieces on those lines with no simulation;
- bind the garment to the one armature.

The `corpo-molas` initiative (`initiatives/corpo-molas/`) is the armature side. The garment package has **no initiative yet**. Ask Rafael whether to plan it as one (for example `roupas-parametricas`) before building more.

## The tree after today's pruning

- **Commit `6f1347b`** pruned the human model: the layered anatomical body, `hmcore`, the tetrahedral tissue, skin waves, pendulum hands, the editor add-on and the clothes. Tag `arquivo/modelo-humano-2026-12-07`.
- **Commit `cbaaad7`** brought **only the garment work** back. Rafael: "essa remoção está errada, estou retornando esse trabalho". The rest of the prune stands.
- **`rig-danca/CLAUDE.md` is now inconsistent.** Its Role line (line 3) still says the garment work was archived, and its file list mixes both states. Fix it as part of the integration, against the actual files. **Done** in `fixes/0000fe/roupas-restauracao-docs`, which also restored `pose-capture/mhclo_fit.py` and `stage_video.py`.

## Integration with `dev` (Rafael, 2026-12-07: "uma integração grande com dev")

**Done the same night:** `corpo-molas` → `features` → `dev` (`9ac4b67`, mocap-blender conflict resolved), then every submodule's unmerged work into its own `dev`, all pushed. The table below is the state before.

**State on 2026-12-07:**

| Branch | Commits not in `dev` | Commits of `dev` missing | Last |
|---|---|---|---|
| `corpo-molas` (current, pushed) | 151 | 2 | `cbaaad7` revert: garment work back |
| `rig-danca` | 148 | 2 | `e42819c` keep the clothing work |
| `features` | 0 | 2 | 2026-11-08 |
| `main` | 0 | 501 | release line; Rafael's call only |

- **The human-model line never reached `dev`:** `pose-capture` → `rig-danca` → `corpo-molas`, flagged in `initiatives/corpo-molas/corpo-molas.md`.
- **What `dev` has that the line lacks:** two commits, `9ce9d44` and `da073af`. They are the merge of `fixes/0000f9`, which points mocap-blender at control surface 0.1.49 with its docs.
- **Submodule conflict expected:** `mocap-blender` is 0.1.49 on `dev`, 0.1.61 on `rig-danca`/`corpo-molas` (`8ee9772`). In the working tree it is modified by another session: the direction epic, 0.1.78, on branch `direction` in worktree `~/workspace/mocap-blender-direction`.
  - **Do not commit that pointer without Rafael.**
- **"Not broken" on `dev` means the full test suite passes**, plus every link and path in the docs resolves.
  - Known gap: bug `initiatives/bugs/epics/human-model/tasks/27-reference-image-cannot-rebuild.md`. No image has both pytest and OpenCV.
  - The prune changed `pytest.ini`.
  - Decide with Rafael how the suite is run before the merge.
