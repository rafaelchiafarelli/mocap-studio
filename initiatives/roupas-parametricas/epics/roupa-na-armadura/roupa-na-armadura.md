# roupa-na-armadura — each garment on its own armature, driven by the character's rig, in contact with the real skin

**Why:** the garment dressed at rest (epic `vestir-no-repouso`) has to move with the character. Rafael, 2026-12-08: the ways tried before failed and would fail again: weights copied from the skin (the dress v1-v3: breasts 15 mm through the bodice), the garment carried by the deformed skin (Surface Deform, v4 on), and cloth simulated over the whole garment (opensew's "ventania", ZOZO's rigid moving collider, 22-30 min a run, bug 28). His idea, kept: **each garment has its own armature of pin bones** (a bone from the spine holding the waistband, one from the shoulder holding a collar, bones from the arms holding the sleeves, and so on), **driven from the character's armature by a translation**, so the character's controls move the garment too; cloth dynamics only on a few loose parts.

**What the research found (2026-12-08):** this is how games and films do it.
- Garments skinned to their own bones, copies of or driven by the body's (skirt bones cloned from thigh and shin, the skirt weighted to them, never to the legs); the translation by constraints, drivers or an RBF pose driver (poses of the body's joints mapped to poses of the garment's bones, MetaHuman's correctives).
- Most of the cloth pinned to the armature and only some regions free (Unreal Chaos Cloth's painted "max distance": 0 follows the skin; Blender's pin group under an Armature modifier; Houdini Vellum's pin to target; "tack pins" in film).
- Points tied to a distant body point ("long range attachments", e.g. a cape held at the shoulder).
- Known traps: a garment bone on one Copy Rotation obeys one leg only (combine both legs by drivers or RBF); jitter where the garment's pivot and the thigh's disagree; thigh-driven skirts clip without their own chain and contact.

**Decisions (Rafael, 2026-12-08):**
- **The garment does not copy the skin.** Its armature carries the large motion (waistband with the pelvis, the leg of the shorts with part of the thigh's turn, the front of a top with the breast), its vertices are weighted to the garment's own bones, never to the body's.
- **Contact against the real skin, not proxies.** No ellipsoids or capsules: each frame every garment point is measured against the body's skin as deformed in that frame (breast springs, later the glute and fat springs) and pushed out. The skin's own shape is what marks the garment (a breast under a tight top).
- **Contact: the cloth yields** to the body (initiative rule: contact over avoidance). The skin may yield a few mm, as with the hands (`hand_contact.py`).
- **Loose parts swing in this epic:** the shorts' hem and side strip on springs.
- **Starts after corpo-molas' `ajudantes-junta`** (the hip and knee helpers are where the shorts bend most). The glutes' wiggle through the garment waits for corpo-molas' `gordura-molas`; the breasts' can be tested earlier, their springs exist (`breast_spring.py`).
- Native Blender and plain Python only; no paid add-ons.

**How the parts fit (the design this epic builds):**
1. **The garment armature** is built from the garment's own body lines (`medir_linhas_shorts.py`: band rings, centre lines, side lines, inseams, hems), one script for any garment, its bones and their drivers declared per garment in `fichas_ard.json` (rules as data). Each garment bone has a parent on the character (pelvis, thigh, spine, breast, upper arm, ...) and a **translation**: a share of that bone's motion (Transformation constraints, the same tool corpo-molas uses for its muscles; drivers or an RBF pose driver where two body bones act on one garment bone, as a crotch between both thighs).
2. **How tightly each region follows** comes from the garment at rest: the skin distance of every point, already measured by `vestir_shorts_repouso.py`. Touching the skin: the garment bone follows its body bone fully (a breast spring included). Away from it: in part, the rest is the garment bone's own spring, which answers later and smaller, as loose cloth does.
3. **Contact with the real skin**, each frame, after the armature: signed distance of every garment point to the evaluated skin; points inside, or nearer than the clearance (8 mm for ARD-031), go out along the skin's normal, the skin yielding a few mm; then an as-rigid-as-possible round against the flat pattern (`costura_shorts.Arap`) keeps the cloth at the pattern's lengths. The same projection that dressed the shorts at rest (`vestir_shorts_repouso.py`), done per frame.
4. **Folds where two skins meet** (crotch, between the thighs, under the breast, armpit): the nearest skin can be the wrong one. Every garment point is bound at rest to the skin region it lies on (left thigh, trunk, right breast, ...) and is projected onto that region only. A declared rule, from the body lines, never guessed per frame.
5. **The garment holding the body:** a tight garment damps what it covers (a tight top holds the breasts, as a sports top does): per garment, the breast springs' stiffness and damping are raised by a declared amount where it is tight. One-way contact otherwise.

**Tasks, in order** (task files written when the epic starts, against the rig as `ajudantes-junta` leaves it):
1. `armadura-do-shorts`: the ARD-031 shorts' armature from its body lines and its weights from those bones; the translation from the character's rig; the captured dance and the CMU walk, Cibele and Carla in one `.blend`. No contact yet: it reports how far and where the skin goes through the cloth, per frame (the baseline for task 2).
2. `contato-pele-real`: parts 3 and 4 above, per frame, on task 1's result; reports points inside the skin, the closest distance, stretch and compression per piece, per frame.
3. `molas-da-barra`: the hem and the side strip on spring chains (damped, the contact of task 2 keeping them out of the thighs). Compared, in the same `.blend`, with Blender's cloth only on those parts, pinned to the garment armature above them.
4. A top over the breasts (the breasts marking the cloth and moving it, part 5): needs a top dressed at rest first, which `vestir-no-repouso` has not done; scoped with Rafael when the shorts pass.

**Gate:** Rafael's verdict on both bodies, on the dance and the walk, each run in its own folder of `G:\mocap-studio-downloads\review\<date>\roupas-parametricas\` (nothing overwritten), `.blend` files with their `.bat`, no renders unless asked.

**Open, from `vestir-no-repouso` (Rafael hasn't asked for them):** the back hem crumples near the thigh (40-60 % stretch peaks); Carla's waist gathers 1.39× (the hip difference added up the whole side seam); `entreperna_curta: barra_sobe` not built.

**Status: planned (2026-12-08); waits for corpo-molas `ajudantes-junta`.**
