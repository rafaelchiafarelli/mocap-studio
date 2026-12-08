# corpo-molas — the MPFB body on springs and dampers

**Goal:** a rig on the MPFB body that keeps motion human and deforms well, with soft parts (muscle, fat, breasts) as bones on damped springs, so captured motion translates into natural body motion. Rafael, 2026-12-07: springs and dampers over the whole MPFB body; everything derived from the MPFB model; joint deformation from bones, not from weight painting; bones that cannot reach impossible poses.

**Test bodies:** Cibele (`G:\mocap-studio-downloads\review\2026-11-29\caminhada_pose_a\caminhada_16_16.blend`, MPFB macros in `human-model/investigations/rig-danca/caminhada_cmu.py` `WOMAN`) and Carla (`G:\mocap-studio-downloads\review\2026-11-15\corpo_novo\2nd_test_female.blend`, made by `novo_mpfb.py` beside it).

**Motions to judge on:** the captured dance (`review\2026-11-14\pose_capture\15_chao_e_contatos\contatos.npz`) and a CMU walk (`caminhada_cmu.py`, clean capture).

## Decisions (Rafael, 2026-12-07)

- Prune the failed paths (tag `arquivo/modelo-humano-2026-12-07`). The garment work stays in the tree: Rafael first parked it, then brought it back the same day.
- Springs replace everything: skin waves, pendulum arms, pendulum hands.
- **Hands will be controlled:** no floppy hands, no springs on fingers.
- Build order, one epic each: **limits and twist** → **joint helpers** → **muscles** → **fat and springs**.
- Joint helpers follow Lewis Animation's hip method (youtu.be/Zx2LtlZqG3g): upper, middle and lower bones, the middle one a Stretch To between the others, as a B-bone, parented to thigh and spine, plus a centre bone balancing between the legs; only the helper deforms there.
- Muscles follow the biceps method of youtu.be/xwtwhvv63kM: limb bones turning on one axis, a muscle bone at the muscle's centre, Transformation constraints mapping the joint's rotation to the muscle's scale and rotation (two for the triceps: rest and extension); our anatomy extends it to every muscle group.

## Epics, in order

1. [limites-torcao](epics/limites-torcao/limites-torcao.md): the skin on twist bones, anatomical limits on every joint, hands driven by a few controls.
2. [ajudantes-junta](epics/ajudantes-junta/ajudantes-junta.md): helper bones at hip, knee, elbow, shoulder and armpit, wrist, knuckles.
3. [musculos](epics/musculos/musculos.md): muscle bones for arms, legs, glutes, abdomen and trunk.
4. [gordura-molas](epics/gordura-molas/gordura-molas.md): fat read from MPFB, fat bones, every soft bone on a damped spring.

## Gates

- Each epic ends with Rafael's verdict on both bodies, on the dance and the walk, in `G:\mocap-studio-downloads\review\<date>\corpo_molas\`, each run under its own name (nothing overwritten).
- No render unless asked: `.blend` files with their `.bat` for the portable Blender.

## Branches

`corpo-molas` was branched from `rig-danca` (not `features`), as `rig-danca` came from `pose-capture`. That line reached `dev` on 2026-12-07 (`corpo-molas` → `features` → `dev`, `9ac4b67`), so from now on the human-model work starts from `dev`: the next epic's chain is `dev → features → corpo-molas → epics → <epic> → tasks → <task>`.
