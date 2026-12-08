# Handoff: dressing Cibele without the tailor's order (2026-11-29, evening)

For the next session. It follows [HANDOFF-costura-2026-11-29.md](HANDOFF-costura-2026-11-29.md) (staged sewing in
ZOZO, stopped with "estamos com o passo atropelado em algum lugar"). Nothing from this session is committed; the new
scripts are untracked in this folder. Commit only by path, and only if Rafael asks.

## Rafael's decisions, in order

1. **Drop the tailor's sewing order** (one solve per stage). The hard part is getting the cloth onto the character.
2. His idea: **sew everything, let an inner volume hold it open, put it on the character, let ZOZO fit it**, starting
   in the T pose, then the A pose, then the walk. **Also test the elastic waistband.**
3. **Do it with pressure** ("é rápido encontrar se deu errado").
4. After the first build: **the thinned body looked like an alien** (rejected: never thin the body). **Use the ARADEFE
   pattern in size G, unaltered.** Sew everything with no body, *then* apply pressure, *then* move it onto the
   original Cibele in the A pose, each step shown with a .bat.
5. Seeing it: **"as costuras estão trazendo todo o tecido para dentro"**. Pressure was meant to stand in for the body,
   so: **sew directly on the body, no pressure, in the T pose.**
6. **"O pescoço está completamente errado": the hood was removed.** Then a longer sewing time (step 1 of the plan).
7. Asked about **DrapeXD**, then about **free or open-source tools that do the same**. Stopped here and asked for this
   handoff.

## Attempts (all under `G:\mocap-studio-downloads\review\2026-11-29\`)

| Folder | What | Result |
|---|---|---|
| `vestir_inflado\testes\` | Small tests: a sewn tube under pressure 0 to 1000; an elastic band on a waist cylinder (`teste_zozo_pequeno.py`, `testes_pequenos.blend`) | An open tube under pressure rockets and its rim flips. Closed with lids, it inflates clean. The elastic band holds once the waist has friction 0.5 and the elastic's rest length is below the waist (0.92 x waist) |
| `vestir_inflado\` | P-size jacket, body thinned towards its bones in T, pressure 10 with lids, grow, deflate, T to A, walk | Dressed through T to A into the walk (stopped at frame 161 of 253). Shoulder and hood seams open 5-9 cm, sleeves end at the elbow (the 20 cm sleeve flag confirmed). **Rejected:** alien head |
| `inflar_e_vestir_G\` | G jacket sewn with no body, pressure after sewing, then moved whole (Kabsch) onto the A-pose Cibele; three tries (`pressao10_tampa_mole`, `pressao10_tampa_rigida`, `pressao100_tampa_rigida`) | Sewing closes every seam to under 2 cm. A soft lid balloons instead of the cloth; a rigid lid with pressure 100 visibly inflates the trunk. The move fails: about 1,050 of 3,354 points inside the body; the sleeves rise to near horizontal while sewing; the crumpled hood falls on the chest |
| `vestir_no_corpo_T\` | G jacket rolled round the T-posed original Cibele, no pressure, all seams at once over the body, 1 s of sewing | **The jacket goes on** (sleeves to the wrists). The neck is wrong where the hood halves cross; seams still open at the underarm (7 cm), shoulder and hood neck (up to 11 cm). Stops at frame 116 (body pin pinch) |
| `vestir_no_corpo_T_sem_capuz\` | Same without the hood | Clean round neckline. Right shoulder open 7-8 cm, underarm 4 cm, a diagonal fold across the back. Stops at frame 116 |
| `vestir_no_corpo_T_sem_capuz_costura2s\` | Same with 2 s of sewing, then also without momentum while sewing (`--sem-inercia`) | Neither closes the right shoulder: **its front edge ran past the back's and lies over it, held about 8 cm open by contact** (`imagens\ombro_direito_q047_cima.png`). Underarm 6 cm. Both stop at frame 140 |

Each folder has `abrir_*.bat` (the opensew test Blender), a `LEIA.txt` in Portuguese, `imagens\` (quick Workbench
views at each phase's end) and `saida\*.json` with the numbers.

## Facts found (keep)

- **ZOZO's default friction is 0, and a contact takes the smaller side's value.** A collider left at 0 is ice. This
  is likely why Carla's shorts slid to her thighs in the staged sewing. Give the body `friction` (0.5 used).
- **ZOZO's `pressure` is the gradient of the volume measured to the origin** (`face_pressure.kernel.cpp`; the code
  says only a closed surface's sum is position-free).
  - An open garment's rims get forces in proportion to their distance from the origin: the far rim flips out and the
    whole thing rockets along +Y, at any pressure.
  - Fixes: close each opening with a lid. Each lid is its own object, stitched to the rim, with the same pressure,
    as stiff as the cloth, `collision_windows` set after the end so it never collides, and 5 mm off the rim (touching
    is refused). An opening whose plane holds the origin needs no lid.
  - A soft lid (Young 50) takes all the pressure and balloons while the cloth doesn't move.
  - Pressure only rounds out cloth that is already near its rest shape, because the strain limit is 8 %.
- **Pressure, Young's modulus and shrink can be keyed over time** (`set_param_anim` with `scene.set_param_anim_times`).
  Pressure can also vary per vertex (`set_param_spatial`). Stitch stiffness cannot be keyed.
- **Elastic band:** `shrink-x` keyed from 1 to 0.69, with a UV along the band and strain limit 0. Gravity must come on
  only after it has shrunk (dyn gravity), or the loose band falls first. With an elastic rest equal to the waist it
  never grips. The shorts' edge gathers under it, but part of that is in-plane compression, because the 2 cm mesh is
  too coarse to fold.
- **A moving body collider** (the add-on's `static_deform_animation`) is a shell with every vertex pinned and one
  `move_by` per frame.
  - It needs density and Young's modulus above 0 (it panics otherwise). Only its friction matters.
  - As an exact pin it cannot yield: every run stopped when an arm pinched the cloth ("caught by the pinned vertices;
    make the pin a Pull pin"). Not yet tried: `pin().pull(k)`.
- **MPFB's toes cross each other at rest** (14 triangles). Once the body moves, the solver refuses it.
  `vestir_t_exportar.py` cuts the jacket's collider below 0.45 m. In the walk the hand also enters the hip (about 190
  crossings near the end of the clip): expect a refusal there.
- **Start-state crossings the solver refuses,** and what fixed each:
  - sleeve vs trunk: slide the sleeve whole along the arm;
  - skin vs points: push them out to 1.5 cm;
  - a hood half folded into itself after a point push: lift the half whole instead (sideways it met the trapezius).
- **Read stretch as signed.** The "20-45 % stretch" reported earlier was in-plane compression (crumpling); real
  stretch stays under 1.5 % p99. Report tension and compression apart, and look at images before reporting.
- **Seams that start far apart drag cloth across.** On cylinders: shoulders 20-31 cm apart, hood 9-23 cm, underarm
  10-15 cm (the tapering sleeve leaves a wedge), sides and armholes 6-9 cm.
  - With no body inside, the cloth goes inwards.
  - With the body inside, it slides over the body, but edges crossing a shoulder can overrun each other and lock in
    layers.
- **Geometric basting** (position-based, numpy, `vestir_t_exportar.py --iter N`) closes the seams only by distorting
  the pattern: 1 % of the edges end 25-43 % off. Not used (`--iter 0`).
- **The ARADEFE G pattern** comes unaltered from `molde_tamanho.py` (`moldes_ajustados\molde_cibele_G.json`). The G
  sleeves reach the wrist on Cibele. The patterns' source is
  `G:\mocap-studio-downloads\models\conjunto_top_shorts\OneDrive_2026-11-28*.zip` (`ARD-030.plt` jacket in the
  "(1)" zip, `ARD-031.plt` shorts).

## Where it stands

**Best result:** `vestir_no_corpo_T_sem_capuz_costura2s\`. The G jacket without its hood, sewn over the T-posed
original Cibele, gravity, T to A, the start of the walk.

**Open, in the order proposed to Rafael** (one change at a time):
1. **Start the shoulders nearly closed.** Fold the top of front and back over the shoulder line, so the edges don't
   cross the shoulder towards each other and lock in layers. Measure the fold's distortion near the armhole first,
   since the trunk is curved there and ZOZO keeps the start as the rest shape. The underarm wedge needs the same:
   roll the sleeve on a cone instead of a cylinder.
2. **Body as a soft pin** (`pull`), so the walk runs to the end. Watch the hand-in-hip crossing near the end of
   `caminhada_16_16`.
3. **A finer mesh** (2 cm is faceted, and it compresses instead of folding).
4. **The hood**, sewn on its own or placed round the head.
5. **The shorts with the elastic band** (only the small test exists).

Waiting on Rafael: the next step (he was offered option 1 of the list above) and the tools question below.

## Other tools (researched at the end of the session)

- **DrapeXD** (drapexd.com, 0.8.0 beta, 2026-11-29):
  - Free, closed source, for Windows and Mac. Free for individuals, also for paid work, per its FAQ; companies pay.
    Its terms page did not load, so this is not verified.
  - It sews and drapes on a dress form or on an imported object (OBJ, FBX, GLB/glTF, STL). Patterns come in as DXF
    (and PDF or CLO). A GPL add-on, DrapeXD Connect, sends the draped garment with closed seams to Blender.
  - **No API, script or command line, and no avatar animation.** Its first placement is not documented.
  - A possible manual test: we export the G pattern as DXF and Cibele as OBJ; Rafael sews it in DrapeXD; we take the
    result into ZOZO for the motion. Check its stretch against the flat pattern first, because ZOZO keeps the start
    as the rest shape.
- **GarmentCode / pygarment** (ETH Zürich, MIT per PyPI):
  - Sewing patterns as parametric Python programs, which fits Rafael's "parametric garments and a garment generator".
  - Automatic placement of pieces round body segments, and draping on a GPU simulator (a modified NVIDIA Warp).
  - **To check before use:** the license of that Warp fork (older Warp releases were non-commercial; Rafael's rule:
    commercial use only), and whether it takes our own body (its examples use SMPL bodies, restricted and not all
    shared). The user was asked whether to check this.
- Not suitable: Seamly2D/Valentina and FreeSewing (2D patterns only), CLO Learning Edition (education only), the
  Style3D Atelier trial (no use in films without a paid license).
- Sources: drapexd.com (/, /how-it-works, /faq, /features/import, /features/blender, /release-notes,
  /system-requirements); pypi.org/project/pygarment; arxiv.org/abs/2306.03642; arxiv.org/abs/2405.17609;
  style3d.com/blog/?p=14284.

## Scripts (this session, untracked, in this folder)

| Script | Runs in | Does |
|---|---|---|
| `teste_zozo_pequeno.py` | the solver's Python | Tube under pressure (`tubo P [boca] [puxa F] [virado] [tampa]`); elastic band (`elastico SHRINK [YOUNG]`) |
| `teste_zozo_importar.py` | Blender | The small tests into one .blend, plus `--png` images |
| `molde_tamanho.py` | plain Python | One ARADEFE size, unaltered, in `molde_ajuste.py`'s format |
| `vestir_exportar.py` | Blender | Pressure dressing: thin T body (rejected), lids, the origin at the hem, the body timeline. Also `arms()` (T pose by direction), `evaluated()`, `openings()` (garment openings through the seams), `lid()`, `orient_pieces()` (faces away from the body), `timeline()` |
| `vestir_zozo_rodar.py` | the solver's Python | One solve: garment, lids, a moving body (friction 0.5), pressure keyed, gravity keyed. `--pressao 0` for none, `--sem-inercia`, `--tag` |
| `vestir_importar.py` | Blender | Body and garment as point caches (.pc2 + Mesh Cache), plus `--png` images per phase |
| `inflar_exportar.py` / `inflar_zozo_rodar.py` / `inflar_importar.py` | Blender / the solver's Python / Blender | Sew with no body, then pressure, then a rigid move onto the A pose; files `1_costura_e_pressao` and `2_mover` |
| `vestir_t_exportar.py` | Blender | On the body in T: rolled pieces, sleeves slid off the trunk, hood lifted off the skin, points pushed out, collider cut at 0.45 m, optional basting (`--iter`), `--sem-capuz`, `--costura S` |

`molde_aproximar.py` gained `SLEEVE_OWN_WIDTH`: each sleeve rolled at its own width.

## Commands

```
R=/mnt/g/mocap-studio-downloads/review/2026-11-29
# export (WSL copy of the opensew test Blender)
~/apps/blender-5.2.2-opensew/blender -b --python human-model/investigations/rig-danca/vestir_t_exportar.py -- \
  $R/vestir_no_corpo_T_sem_capuz_costura2s/entrada cibele $R/caminhada_pose_a/caminhada_16_16.blend \
  $R/moldes_ajustados/molde_cibele_G.json --iter 0 --sem-capuz --costura 2
# solve (Windows; copy vestir_zozo_rodar.py next to rodar_vestir.bat first)
cmd.exe /c 'G:\mocap-studio-downloads\review\2026-11-29\vestir_no_corpo_T_sem_capuz_costura2s\rodar_vestir.bat cibele casaco --pressao 0 --tag NAME'
# import + images
~/apps/blender-5.2.2-opensew/blender -b --python human-model/investigations/rig-danca/vestir_importar.py -- ENTRADA SAIDA NAME cibele casaco OUT.blend --png IMAGENS
```

Blender's bundled Python (`~/apps/blender-5.2.2-opensew/5.2/python/bin/python3.13`) has numpy for quick checks; the
WSL system Python does not.

## GarmentCode tested (2026-11-29, night)

Rafael asked to test GarmentCode ("parece que ele faz o que estamos com dificuldade: colocar a roupa no modelo").
Its simulator, `NvidiaWarp-GarmentCode` (a fork of Warp 1.0.0-beta.6), is under NVIDIA's non-commercial license,
and so are its changes. Rafael chose to test **only the MIT part (pygarment) with ZOZO sewing**, not the fork.
pygarment is installed in `~/apps/garmentcode/` (clone at d449629 + `venv`, numpy<2, CGAL, libigl, rtree; no Warp).

- **`01_boxmesh_hoody_exemplo\`** (`garmentcode_ver.py`): their hoodie's box mesh on their body. The panels sit flat
  about 20 cm in front of and behind the body, and every seam is welded at the midpoint. The seam rows are bridges
  (p95 +2,224 % against the pattern). Their simulator, not pygarment, turns this into a garment.
- **`02_camisa_exemplo_zozo\`** (`garmentcode_para_zozo.py` -> `vestir_zozo_rodar.py` -> `vestir_importar.py`):
  their shirt's panels, flat and unwelded, where GarmentCode places them. Each welded pair becomes a ZOZO stitch, on
  their body in A, held still. **The shirt does not go on:**
  - The sleeves close at the armhole (12 -> 1 cm) in 0.5 s, while the sides (45 cm apart) are still 27 cm open.
  - That drags the top down the arms. The shoulder line drops 9 cm, and the shirt ends at the armpits, crumpled,
    like a strapless top.
  - ZOZO's fitting mode (`--sem-inercia`) gives the same result.
- **Gotcha:** GarmentCode places some seam corners on the same point (75, at centre front and back). ZOZO refuses
  touching triangles as "633 self-intersections". `garmentcode_para_zozo.py` welds them first.
- **Verdict:** GarmentCode's placement is cruder than our rolled cylinders: seams start 30 cm apart on median, up to
  45 cm, against 6-31 cm. What dresses the body in GarmentCode is its non-commercial solver (attachments, a
  "drag to body part" constraint, rest lengths from the flat pattern). Its parametric pattern programs stay of
  interest for the garment generator, later.

## Pins as buttons (2026-11-29, late night)

Rafael's idea: pins as "buttons" that bring the seams close, then the seams close. Clicking in ZOZO's panel was too
much for him, so he described the drags and we scripted them.
- `vestir_alfinetes_planejar.py` turns his description into 17 pull pins per side. Each pin is a seam point plus the
  points around it, within 3 cm on the same piece. The targets are on the T-posed skin, 1.5 cm off it:
  - sleeve and body armhole corners: 2 cm under the armpit;
  - sleeve cap top and shoulder end: on the shoulder;
  - the cuff corners: together under the hand;
  - the middle of the underarm seam: together under the arm;
  - the shoulder seam: front and back together at three points.
- `vestir_zozo_rodar.py --alfinetes` uses `pin(idx).pull(1).move_to(target, 0, 1 s).unpin(1.5 s)`, with gravity
  from 2 s. T pose only.
- **Result (`review\2026-11-29\vestir_alfinetes\alfinetes_forca1`):** the jacket is on.
  - Seams are 1 cm open on average; the worst is 4.9 cm, at the underarm. Before: the shoulder was locked 8 cm open
    and the underarm 6 cm.
  - The shoulders are 0.6-0.9 cm open on average, 2.5 cm at most.
  - Still open: a small hole at the armpit, the sleeve passing the hand in T, and a wide fold across the chest and
    back.
- `vestir_alfinetes_cena.py` builds the click-it-yourself `.blend` (`casaco_alfinetes.blend`, add-on groups and
  stitches, no pins). It was not needed.

### Rafael: "it is not moving to the pin" (same night)

He is right. Measured (`alfinetes_forca1`): the pull pins stopped 8-15 cm short of their targets (armpit 15 cm,
cuff 8 cm). The seams closed only because the stitches pulled the edges together. What he meant: the cloth goes to
the pin first, then the simulation.

- **Rigid pins** (`--rigido`, same targets): the solver blew up at 12 % of the path, both over 1 s and over 3 s.
  - The straight paths cut through the shoulder.
  - Neighbouring pins squeezed and then stretched the cloth between them.
- **`vestir_alinhavo_planejar.py`:** whole seam edges laid by arc length onto lines on the T body (a ring at the
  arm's root sized to the armhole; the arm's underside to the wrist; the trunk's side; the shoulder's top). Partners
  sit 3 mm apart. Paths have 24 waypoints, kept off the skin by true signed distance (libigl). The corners are left
  free (3 cm).
  - Each group alone runs: shoulder, side, sleeve underside, ring.
  - Together, every fix exposes the next conflict:
    1. CCD failure;
    2. pinned triangles at the corners folding over (fixed by the free corners);
    3. "a pinned vertex driven into the pinned vertices of object 1" (the body), from nearest-vertex normals (fixed
       by signed distance and denser paths);
    4. CCD failure at frame 1 again.
- **Lesson:** a rigid pin in ZOZO cannot yield. Any conflict between a rigid pin and the body or other cloth kills the
  solve.
- **Proposed next:** do the "move to the pin" as geometry before the simulation, not physics. Deform each piece
  as-rigid-as-possible (libigl ARAP) with the pinned edges on the lines, push it out of the body, and measure its
  stretch against the flat pattern (ZOZO takes the start as the rest shape). Then start ZOZO from there with no pins.
  Awaiting Rafael.

### The geometry way (2026-11-29/30, night)

`vestir_geometria.py` deforms each piece with libigl ARAP, its seam edges held on `vestir_alinhavo_planejar.py`'s
lines. It first moves the piece whole (Kabsch), spreads the rest harmonically, then pushes points out of the body.
- **Fixed on the way:**
  - The planner's lines zigzagged: the lowest arm point and the outermost side point jumped front to back. They ate
    arc length, so a 38 cm underarm seam was squeezed into 20 cm of arm and the sleeves bunched at the shoulder.
    `smooth_line` fixes it; the side line now follows the middle of the side.
  - A pushed point was never pushed again (fixed).
- **Without pushing (`entrada_geometria_r0`, images `imagens_geometria_r0\`):** it looks like a jacket. The sleeves
  reach the wrist and the front and back wrap the trunk.
  - Stretch against the pattern: p50 1.5 %, p95 10 %, max 39 %.
  - 141 points are inside the body, up to 3.7 cm deep, mostly the sleeves just past the ring (x ~ 0.22 m).
  - The free 3 cm corners leave holes at the armholes.
- **Pushing out:**
  - All at once, or along the limb's radius: tears of 400-800 %.
  - In 4 mm steps (25 rounds), with the ring sized to the first 8 cm of arm (`entrada_geometria_anel8`): 0 points
    inside, but tears of p99 217 % and max 478 %. They sit at the sleeve's start (x 0.19-0.25 m) and the top of
    the back by the neck.
- **Likely cause, not yet tried:** the sleeve cap is longer than the armhole (ease). Mapped onto the armhole-sized ring,
  it is squeezed and turns inwards into the deltoid. Try a separate, larger coaxial ring for the cap (the cap's own
  length), leaving the cap-armhole gap to the stitches.

### Fences (Rafael, 2026-11-30)

His idea: small guides that give the cloth "a path to follow into place" while the seams close.
`vestir_cercas.py` builds them; `vestir_zozo_rodar.py --cercas` runs them.
- **Fences:** a wall standing on each shoulder along the seam line (3 mm to 6 cm above the skin), and one hanging
  under each arm from the armpit to the sleeve's end (3 mm to 4 cm under the skin). Triangles touching or crossing
  the skin or the cloth's start are cut, checked with true edge-triangle crossings.
- **Settings:** each fence is held by a pull pin (strength 100), with friction 0, colliding only during "costura".
- **Found:**
  - ZOZO applies collision windows only to solved objects. A fully pinned object with no operations becomes a static
    collider and ignores them: the fences never switched off and trapped the cloth in T to A. An `unpin(1e4)` keeps
    it solved.
  - A rigid fence 3 mm off the skin pinched the cloth; the pull pin lets it give.
  - A 1 cm gap under the fence let the cloth slide under it.
- **Result (`review\2026-11-29\vestir_cercas\cercas_v3_puxa100`):**
  - The left shoulder closes: 0.2 / 0.4 cm by frame 96, against 1.1 / 2.6 cm without fences.
  - The right shoulder stays 8 cm open from frame 12 on, as without fences.
  - The run stops at frame 97, early in the walk, with "Intersection detected".
  - The two shoulders behaved differently before too (L 2.6 cm, R 8.1 cm): the start or the pattern is not
    symmetric there. Check that first.

### Wrist ring, and collision windows do not exist (2026-11-30)

Rafael: "the end of the sleeve has to end at the wrists ... otherwise the hand will cross the sewing".
- **The ring** (`vestir_cercas.py`, `entrada_punho`): a flat ring across the arm whose hole is the hand's outline
  plus 5 mm. It moves from just past the sleeve's end (x 0.814) to the wrist (0.60, 3 cm before the hand) over
  1.5 s. It moved exactly as planned, as `_cercas.npy` shows, but the sleeve's end stayed at x 0.73.
  - The cause: the hand's outline is about 33 cm round and the sleeve's end about 37 cm, because the PUNHO is left
    out. Anything that lets the hand through lets the sleeve through.
  - The physical answer is the ARADEFE PUNHO as an elastic band, with the waistband technique of 2026-11-29.
- **ZOZO's collision windows are not implemented in this build.** `crates/ppf-cts-solver/src/driver/collision_window.rs`
  says "WHAT CONSUMES THE FLAGS IS PHASE 8, and nothing reads them yet".
  - The fences never switched off. That trapped the cloth in T to A, and the runs stopped with "Intersection
    detected" at frames 97 and 136.
  - The 2026-11-29 "never colliding" lids probably collided too.
  - Fences must leave by moving instead: the shoulder fence up, the arm fence down.
- `vestir_zozo_rodar.py` now saves the fences' positions (`<tag>_cercas.npy`) and moves a fence that has
  `cerca_i_mover`.
- **Next, proposed to Rafael:** 1. the PUNHO as an elastic band; 2. fences that leave by moving; 3. compare the
  right shoulder's start with the left's.

### The cuff (PUNHO) and the thumb (2026-11-30)

Rafael: the G sleeve's extra length (cap top to end 59.4 cm, against Cibele's shoulder to wrist of 41.5 cm in T)
is the design. "The jacket sleeve should wrinkle"; the cuff holds it at the wrist.
- **The PUNHO in ARD-030.plt** (paths 21 and 35, sizes nested; fabric 2 is ribbing, 445 g/m², 12 pieces in TEC2):
  13.0 cm in every size (cut height, folded), and 18.4 / 19.8 / 21.2 / 22.6 cm round for P / M / G / GG. Size G
  sewn: about 20.2 cm round and 6 cm tall.
- **`vestir_punho.py`** (built, not yet run): the band as a closed tube round the wrist, starting at the sleeve
  end's length (24.9 cm on the pattern; the 37 cm measured earlier included the open seam's gap). It is stitched to
  the sleeve's end by arc length, starting under the arm. Shrink-x goes to 0.813 between 1 and 2 s.
  - To fix: it touches the base of the hand by 3 mm at x 0.63. Move it to 0.565-0.615.
- **Why the sleeve's end always stopped at x 0.73:** the hand's convex outline is 12.2 cm at the wrist, 18.7 at its
  base, **25.3-27.7 at the open thumb (x 0.67-0.69)** and 19-21 over the fingers. The sleeve's end (24.9 cm, +8 %
  = 26.9) cannot pass the thumb.
- **Proposed to Rafael:** Cibele tucks her thumbs in while dressing, as a person does, through her rig in
  `vestir_t_exportar.py`. Check that every hand section is under 24 cm, then open the thumbs again once the cuff is
  at the wrist.
- **Thumbs tucked** (`vestir_t_exportar.py --polegar-dentro -0.3`): the thumb lies along the hand, a little towards
  the palm, and opens with the arms in T to A. The hand's widest section goes from 27.7 cm to 20.8 cm (the fingers).
  The garment start is identical to the best result's.
- **First cuff run** (`review\2026-11-29\vestir_punho\`, `punho_polegar`; `vestir_zozo_rodar.py --punhos`; the band
  held by a pull pin of 100 until 1.5 s, then shrinking to 0.813 by 2 s):
  - The sleeve's end still stops at x 0.75. The extra 18 cm do not gather along the forearm by themselves: nothing
    pushes them, and skin friction 0.5 holds the cloth.
  - The seam pulled the band out (0.56 to 0.69) instead of the sleeve in.
  - CCD failure at frame 140.
- **Proposed next:** with the thumb tucked, the hand (20.8 cm) is smaller than the sleeve's end (24.9 cm), so the
  hand-shaped ring can now push the sleeve's end to the wrist ("pushing the sleeve up"). Then the ring moves back
  out past the fingertips; collision windows do not exist, so it has to leave by moving. Maybe lower skin friction
  while dressing, if ZOZO can key friction.

### Guides and the sleeve's end at the wrist (2026-11-30, afternoon)

Rafael: no wrist band; "make an elbow band" (a guide, he chose), and both shoulders by fence.
- **The right shoulder is not different from the left.** The start is symmetric to the millimetre: body, pieces and
  triangulation. Each shoulder's result is chance.
  - With the fence never leaving, it held the right shoulder's edges 8 cm apart, front at y -0.03 and back at +0.04.
  - With the fence leaving: L 0.2-0.4 cm, R 2-3 cm mean, 5.6-7.9 at the worst point.
- **`vestir_cercas.py --pecas ombro,empurra,cotovelo --pulso-x 0.60`**, with motions per fence as `cerca_i_ops` (JSON:
  move or scale, applied by `vestir_zozo_rodar.py`):
  - the shoulder fences rise 0.5 m at 1.7-2.0 s;
  - the elbow ring (x 0.44, from outside the sleeve, 8.5 cm) closes to the arm plus 8 mm over 0-0.4 s, opens x4 at
    1.4-1.7 s and leaves +1.2 m along x at 1.7-2.0 s;
  - the hand-shaped pusher moves to the wrist at 0.4-1.4 s, opens x3 and leaves.
- **Found:**
  - ZOZO's `scale(..., center_mode="centroid")` scaled about the origin: the elbow ring was dragged to x 0.23 and torn.
    Give an absolute centre.
  - A ring that clears the hand cannot push cloth lying on the hand: it passes through the hole.
  - Pull pins of 1000 on the sleeve's end stop at x 0.73.
- **What works:** `vestir_zozo_rodar.py --puxa-boca 0`, rigid pins on each sleeve's end edge, moved straight along
  the arm to x 0.60 at 0.4-1.4 s and released at 1.5 s. The end reaches the wrist and stays there, and the extra
  length gathers along the forearm.
  - Run: `review\2026-11-29\vestir_guias\guias_boca_rigida` (`abrir_guias_boca_rigida.bat`).
  - It stops at frame 140, on a body vertex early in the walk, as every run has.
  - Open: the right shoulder (3 / 8 cm), a thin underarm gap, and the frame 140 stop.

### Back raised, sleeves turned, no guides: the shoulders close (2026-11-30, evening)

Rafael: "put the back piece up, align the bottom of the back pieces"; sleeves turned 10 degrees down about the
shoulder; "remove the geometry ... it didn't work".
- **`vestir_ajuste_inicio.py`** works on vestir_t_exportar.py's output:
  - It raises Costas until its hem meets the front's (+5.1 cm) and pushes the back points nearer the skin than 8 mm
    out to 8 mm (6 at the shoulder blade).
  - It turns each sleeve about the front-to-back axis through the arm's root (x 0.185).
  - It checks the start: points inside the body, cloth and body edges crossing, pieces crossing.
  - In T the arm is horizontal, so the sleeve's top enters the forearm and hand from 8 degrees: 8 degrees gives 624
    crossings, 10 degrees 956. **6 degrees** is the largest clean turn and is the one used; Rafael has not been
    asked yet.
- **`vestir_zozo_rodar.py --puxa-boca 0`:** the end's target is now its place before the tilt, moved to the wrist
  (`V_antes_ajuste`). No fences. Thumbs tucked.
- **Result (`review\2026-11-29\vestir_ajuste\costas_sobe_manga6`):**
  - **Both shoulders close:** L 0.1 / 0.2 cm and R 0.2 / 0.3 cm (mean / worst) at the end of sewing, and they stay
    closed to frame 139.
  - The sleeve's end is at the wrist.
  - The underarm seam is 1 cm mean, 5 cm worst.
  - The run stops at frame 140 (a body vertex early in the walk, as always).

### The sleeve's end: cone and hand-shaped end (2026-11-30, night)

Rafael: "the sleeves are still pooling back ... the end of the sleeve, close to the hand, make sure the geometry is
correct".
- **Cause:** each sleeve was rolled on one cylinder of its widest width (46.4 cm). Its 24.9 cm end covered half of it,
  so the underarm seam started 14.7 cm open over the last 10 cm. Pulled to the wrist, that part folded back over the
  hand. The cuff edge itself was straight on the pattern, and all its points were pinned.
- **`molde_aproximar.SLEEVE_CONE`** (`vestir_t_exportar.py --manga-cone`): under the cap, each height rolled at its
  own width plus SEAM_GAP, never tighter than the arm plus CLEAR. Radius 7.4 cm at the armhole, 4.2 cm at the end;
  at most 1.5 % stretch against the pattern. It stays open round the hand, which is wider than the sleeve there.
- **`vestir_ajuste_inicio.py --mao-forma --transicao 15`:** past the wrist, each sleeve row is wrapped round the
  hand's union hull, seen along the arm, at its own round (width + 1.5 cm). The arc comes from the flat pattern and
  starts straight above the hand's centre. The cone's circle blends into it over 15 cm.
  - Stretch against the pattern: p50 -0.4 %, p99 12.7 %, max 14.9 %, in the blend.
  - Clean start: 0 points inside, 0 crossings.
  - On the way: fitting the row from the rolled points gave p99 134 %, and the hand's flat top as the arc's start
    gave max 45 %.
- **`vestir_boca_planejar.py --so-desliza`:** rigid pins slide each end straight to x 0.60 (0.4-1.4 s), released at
  1.5 s. Reshaping the end in the solver, 3 cm past the fingertips, failed CCD at 0.58 s.
- **Result (`review\2026-11-29\vestir_cone\cone_mao`):**
  - The underarm seam is closed along its whole length: 0.3 cm mean, 0.7 cm worst.
  - Shoulders: L 0.2 / 0.4, R 0.1 / 0.2 cm.
  - The sleeve's end is at the wrist, and the extra length gathers on the forearm, overhanging the end a little
    (no cuff).
  - The run stops at frame 140, as always.

### Carla's shorts (2026-11-30, night)

Rafael: "now I need this done with the shorts as well ... do it for Carla". Carla is 2nd_test_female:
`review\2026-11-15\corpo_novo\2nd_test_female.blend`, an MPFB mesh with baked shape keys and no rig.
- **Walk:** `caminhada_cmu.py --corpo BLEND` takes an existing body and gives it rigify.human, as medir_extra.py
  did. Output: `review\2026-11-29\caminhada_carla\caminhada_carla_16_16.blend`, CMU 16_16, 145 frames, 4.8 m.
- **Pattern:** `moldes_ajustados\molde_carla.json` shorts, made to measure; GG does not fit her hip.
- **`vestir_t_exportar.py`:**
  - `--roupa shorts` now works: the sleeve sliding is jacket only, and `CUT_Z["shorts"] = 0.30`.
  - `--pernas-abertas 15` opens the thighs 15 degrees round the front-to-back axis while sewing, and they close with
    the arms in T to A. The pieces are placed round that pose, so it is applied before the body is read. The gap
    between the thighs at z 0.70 is 27 cm (11 cm walking).
- **`vestir_shorts_inicio.py`:**
  - Under each crotch point, the three pieces of a side wrap that thigh row by row at their flat widths plus three
    seam gaps (the inseam on the inner side).
  - Above it, the six pieces wrap the hips row by row, starting at the centre front.
  - Rows follow the body's exact slice (`trimesh` section), convex, averaged over +-3 cm of height, at each piece's
    own flat y for that height.
  - Wrong turns on the way:
    1. blending the hip ellipse into the thighs gave p99 293 %;
    2. one y for all pieces mixed rows;
    3. vertex slabs of the coarse body gave jumping hulls;
    4. unsmoothed rows drifted, stretching vertical edges 10-25 %.
  - Final start: p50 -0.5 %, p99 208 % (a third of the edges over 10 %, mostly the back pieces); 0 points inside,
    0 crossings.
  - Seams at the start: sides 2-6 cm, front crotch 1.5, back crotch 7.2, inseam 5 cm (16.5 at the crotch point
    itself).
- **Run `review\2026-11-29\vestir_shorts_carla\shorts_v1`:**
  - Every shorts seam closes: sides < 1 cm, inseam 1-2.6 cm, crotch < 1.1 cm. The shorts stay at the waist into
    the walk.
  - Open: the waistband has no elastic yet. It is cut at 64 cm (the elastic's length) and its sides stay 5-7 cm
    open.
  - The run stops at frame 135 ("Intersection detected", early in the walk).
- **v2** (Rafael: "the waistband has to increase in size by 20%, not just elastic ... the back pieces ... need to
  align with the edge in the bottom"):
  - `vestir_t_exportar.py --cos-escala 1.2` lengthens the Cos pieces about their middle, 64.3 to 77.2 cm.
  - `vestir_shorts_inicio.py --alinha-traseiro` raises each Traseiro so its hem's seam ends meet its neighbours'
    (side seam 3.7 cm, inseam 4.3 cm; mean 4.0). The waistband goes 5.5 cm up, above the highest waist point.
  - Start: back side seam 1.7 cm (was 5.6), back crotch 2.7 (was 7.2), waistband sides 8.1 (was 13.8).
  - **Run `shorts_v2`: every seam closes, the waistband too.** Waistband sides 0.2-0.4 cm, waistband to shorts
    0.2-0.5 cm, sides 0.1 / 0.3, inseam 0.8 / 2.2, crotch 0.1-0.2 / 0.3-0.9 cm at frame 134. It stops at frame 135
    as before.
- **v3** (Rafael found it: the front pieces' groin vertex "was not moved"): the crotch point sat exactly at z_c.
  The leg rows took z < z_c and the hips z >= z_c, so it went to the hips' ring at the centre front while its
  neighbours and its back partner wrapped the thigh. Now the leg takes z <= z_c.
  - Start: inseam 1.7 cm (was 18.3 at the crotch point).
  - **Run `shorts_v3`:** inseam 0.1 / 0.1 cm at the end of sewing, 0.3-0.4 / 0.4-0.5 cm walking. Every other seam
    is as v2 or better. Stretch against the start stays at p99 3 %, max 4.8 %.
  - It stops at frame 135: "object 0 is caught by the pinned vertices of object 1", the body pinching cloth.
- **v4** (Rafael: "there is a problem in the back as well ... some bridge that makes no sense"):
  - The triangulation was clean: no faces outside the outlines.
  - The bridge was 3D: the back's crotch extension runs almost horizontally on the pattern and folds under the crotch.
    Rows just under the crotch point wrapped the thigh (y 0) and rows just over it the outside of the buttocks
    (y 0.13), so 75 back edges were over 50 % (max 740 %).
  - A dip of the hips' outline to the crotch point did not fix it (max 281 %).
  - The **figure eight** did better: just over the crotch point the ring is both thighs' tubes joined at the crotch,
    opening into the hips' outline over 8 cm (max 229 %).
  - Then `--relaxa-gancho`: each piece is relaxed ARAP (rest = flat pattern) in the band from 2 cm under to 8 cm over
    the crotch point, with everything outside the band held. Result: back edges over 50 %: 1; p99 41 %.
  - **Run `shorts_v4`:** every seam 0.1-0.7 cm walking, and the cloth stays within p99 3 % of the start. It stops at
    frame 135 as always.

### Cibele in jacket and shorts together (2026-11-30, night)

Rafael: "generate with cibele as well, blouse and shorts". Output: `review\2026-11-29\vestir_conjunto_cibele\`.
- **Both exports use the same body motion** (`--polegar-dentro -0.3 --pernas-abertas 15`).
  - Jacket: `--sem-capuz --manga-cone`, then `vestir_ajuste_inicio.py --manga-gira 0 --mao-forma --transicao 15`,
    then `vestir_boca_planejar.py --so-desliza`.
  - Shorts: molde_cibele_G.json unaltered, `--cos-escala 1.2`, then
    `vestir_shorts_inicio.py --nome cibele --alinha-traseiro --relaxa-gancho`.
- **New for Cibele:** her two sides crossed at the centre (crotch extensions, and the leg tubes touching at x = 0
  just under the band). Under the band's top, each side is now kept at least 3 mm on its own side of the centre line.
- **`vestir_juntar.py`** joins two starts into one solver garment (pieces, seams and pins concatenated) on the shorts'
  body, collider cut at 0.30 m. `--por-fora 1` moves the jacket outside the shorts, direction by direction from the
  body's axis: 214 crossings to 0, the jacket out by up to 3.8 cm, stretch p99 17 % / max 67 %. Pushing near points
  instead carried the jacket through the shorts, which are wider than its hem at the hip.
- **Run `conjunto_v1`:** at frame 138 every seam of both garments is 0.1-0.7 cm, and the sleeves' ends are at the
  wrists. It stops at frame 139 (cloth pinched by the body early in the walk).

### Where the runs get caught (2026-11-30)

Rafael: "ou é embaixo do braço ou é na virilha ... faça um código que verifica". ZOZO says only "object 0 is caught
by the pinned vertices of object 1", and error.log gives no place.
- **`vestir_prende.py ENTRADA SAIDA.npz NAME`** labels the body's parts on the first frame (arms, trunk, thighs under
  the body's crotch) and, per frame, counts the cloth points pinched between an arm and the trunk (armpit) and
  between the thighs (groin), with the room left, plus the cloth points inside the body by part.
- **`conjunto_v1` (Cibele):**
  - Groin: nothing (1 point, 1.7 cm room).
  - Arm against trunk: from frame 135, rising to 14 and 15 points with 1.1 cm room at frame 138, the last saved.
  - The body itself, CMU walk 16_16 on Cibele: the upper arm is 2-3 mm from the side of the chest
    (z 1.18-1.23) from frame 126 on. From frame 136 the forearm reaches the hip (z 1.07-1.10), and more of it each
    frame (L 60 -> 305 arm points within 2 cm of the trunk, frames 136 -> 148).
  - Two layers of cloth, the sleeve and the jacket's side, cannot pass there. **The stop is under the arm, from the
    walk itself.**
- **Proposed:** keep the arms a few cm off the trunk during the walk (a small abduction in the retarget), or let
  the body yield there.

### The hood back on the jacket, crossover kept (2026-11-30, night)

Rafael: "um teste rápido tentando associar de volta o capuz nessa blusa"; asked about the crossover (each half's
`neck_over` flap, 12.1 cm, sewn on the other side's front neckline, so the front neckline carries two layers), he
chose "transpasse como no molde". Output: `review\2026-11-29\vestir_capuz_cibele\`, conjunto_v1's commands without
`--sem-capuz`, plus `vestir_capuz_inicio.py --sem-pescoco --peso-topo 3` after vestir_ajuste_inicio.py.
- **`vestir_capuz_inicio.py`:** each half rolled (isometric) on an elliptic cylinder round the head from the centre
  back, Capuz_L 1 cm out (outer layer in front); then a hood-only basting: edges to flat lengths, crown pulled shut,
  skin clear 1.5 cm, L kept outside R in front. Start: crown 2.7 cm, stretch max 1.1 %, 0 inside, 0 crossings.
- **Neck not pulled to the neckline at the start (`--sem-pescoco`):** there the jacket's neckline is still two
  curves 33 cm apart (front plane, back plane; shoulders 30 cm open). Pulled to them, the hood twisted and crossed
  Frente. The solver closes the neck seams with the shoulders.
- **Run `capuz_v1`:** at frame 138 the crown is 0.2 / 0.5 cm (mean / worst), the back neck 0.1-0.2 / 0.2-0.5, the
  front neck (two layers on one edge) 0.5-0.9 / 0.8-1.5 cm; the rest as conjunto_v1. Stops at frame 139.
- **Open: the hood closes in front of the face.** The whole face edge lies past the centre front on the pattern
  (flap end x -19.5 at the neck, -12 at the top, centre front -7.4), so on a vertical cylinder it starts crossed in
  front of the face, and nothing carries it back. Next ideas: tilt the hood back on the start (neck edge following
  the neckline's 10 cm front drop, face edge over the forehead), or pins pulling the face edge back round the face.
- **Interim fix, `vestir_t_exportar.py --bracos-abertos 15`:** each upper arm is turned 15 degrees outwards about the
  front-to-back axis, opening as the arms come down from T (weight 1 - w_t) and staying open in the walk.
  - Measured on the body alone (forearm and upper arm from 7 cm off the shoulder, against the trunk under the
    armpit), frames under 1 cm: 96 at 0 degrees, 89 at 10, 4 at 15.
  - The jacket start is reused (frame 0 does not change). The shorts are re-made on that body (`a_shorts15`), then
    joined (`entrada_bracos15`).
  - **Run `conjunto_bracos15`: the first run to the end, 229 frames, the whole walk.** Seams 0.2 cm mean, 1.3 cm
    worst at the last frame; `vestir_prende.py` finds no armpit pinch at the end.
  - Seen in the video: a fold at the jacket's back hem over the shorts during the walk. Not yet looked into.
- **Task written (not committed):** `initiatives/animation-body/epics/pose-corrections/tasks/3-limb-clearance.md`
  measures every body-to-body near contact of a captured motion against a declared clearance per pair of parts,
  and turns the limbs by the least angle, smoothed in time. It replaces `--bracos-abertos`. Pre-work: Rafael declares
  the clearance values.
