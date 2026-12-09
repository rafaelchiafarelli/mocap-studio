# roupas-parametricas — garments made to a character's measure from 2D patterns

**Goal:** a package of parametric garments. One script per garment, or per kind of garment, takes the character's measures, alters the 2D pattern by Rafael's pattern-making rules, writes a technical sheet a seamstress can sew from, and dresses the character with the garment placed at rest on declared body lines. If the garment comes out big, it stays big. Rafael, 2026-12-07; this initiative planned the same day.

**Sources of truth, in order:** the character; the 2D pattern; the assembly, which adds to the pattern where each cut and seam lies on the body and how pieces align, including creases, folds and loose cloth.

**Why patterns:** Rafael sews. He must bring his own patterns in and export patterns for seamstresses.

**Rejected:** floating cloth into place with seam springs, basting or pins ("absurdamente fraca"). Garments are placed, not simulated into place.

**Rules:** Rafael's pattern rules of 2026-12-07 are in `human-model/investigations/rig-danca/HANDOFF-ficha-shorts-2026-12-07.md` ("Rafael's pattern rules"). The first task moves the ones the code applies into the garment's data file.

**Code today:** `human-model/investigations/rig-danca/`: `molde_ard.py` (the ARADEFE pieces as data), `molde_ajuste.py` (the alteration engine), `fichas_ard.json` (garment rules and design values), `abnt_base.json` (base body per size), `medir_linha_cos.py` and `medir_extra.py` (measures), `ficha_shorts.py` (the ARD-031 sheet, v2), `montagem_shorts_ARD031.md` (the assembly sheet, draft 2).

**Test bodies:** Cibele (`G:\mocap-studio-downloads\review\2026-11-29\caminhada_pose_a\caminhada_16_16.blend`) and Carla (`G:\mocap-studio-downloads\review\2026-11-15\corpo_novo\2nd_test_female.blend`), as in `initiatives/corpo-molas/`.

## Epics, in order

1. [ficha-tecnica](epics/ficha-tecnica/ficha-tecnica.md) (done 2026-12-08): the technical sheet of a made-to-measure garment, starting with the hip line measured on the body and ARD-031 shorts v3.
2. [vestir-no-repouso](epics/vestir-no-repouso/vestir-no-repouso.md): the modelista's lines (waistband, sides, centres, crotch, inseams, hems) traced on the body, then the altered pieces placed on them at rest, no simulation, pose A. **Done (2026-12-08):** ARD-031 shorts on Cibele and Carla, sheet v5, wrapped start. It absorbs the outlined `linhas-no-corpo` (Rafael, 2026-12-08). Where two edges sewn together differ in length in the source (ARD-031: strip 0.6 cm longer than the back's side), the extra is factory ease for a light gather and is spread evenly along the seam between the notches (Rafael, 2026-12-08).
3. [roupa-na-armadura](epics/roupa-na-armadura/roupa-na-armadura.md) (planned 2026-12-08): each garment on its own armature of pin bones, driven from the character's rig, its points in contact with the real skin each frame, springs on the loose parts (Rafael's idea, 2026-12-08; weights copied from the skin, the garment carried by the skin and the whole garment simulated were dropped). Starts after `corpo-molas`' `ajudantes-junta`.

## Gates

- Each epic ends with Rafael's verdict on the review files in `G:\mocap-studio-downloads\review\<date>\`, each version in its own folder (nothing overwritten).
- No render unless asked.

## Decisions (2026-12-07)

- **Where the package lives:** in `human-model/investigations/rig-danca/` for now; moving it to its own folder is a task of its own when Rafael asks.
- **Working copy:** this chain runs in its own clone, `~/workspace/mocap-studio-roupas`, because `~/workspace/mocap-studio` carries the `corpo-molas` chain. Its container branches (`features`, `epics`, `tasks`) stay local to that clone; only `roupas-parametricas`, the task branches and `dev` are pushed.
- **Every result for both bodies,** Cibele and Carla, with a `.blend` to check by eye.
- **All bodies in one `.blend`** (Rafael, 2026-12-08): from now on every review `.blend` holds all the test bodies together, side by side, not one file per body.
