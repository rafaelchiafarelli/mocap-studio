# controles-animador — the rig's controls for the animator, body and face

**Goal:** the MPFB character comes out of its procedural creation with the controls an animator needs, so a person can pose it, correct a captured take and act its face by hand, in Blender and on the control surfaces, without touching the deform bones (Rafael, 2026-12-08).

**Why:** the rig today serves the capture: `rig-danca/rig_controls.py` builds Rigify's IK controls and `drive_controls.py` keys them from the capture. Apart from the hand controls planned in corpo-molas (`limites-torcao` task 3), there are no poses, no expressive controls and no face controls. The 7-levels-of-rigging comparison (2026-12-08) put the project at level 4 in deformation and below it in controls.

**What already exists, and is not redone here:**
- **The hardware side** is planned in `mocap-blender`, initiative `control-surface`, epic `multi-device`: task 8 (character map: regions, shapes, ≤ 4 controllers per shape, ranges read from Blender), task 9 (VAVE6412 channel engine), task 11 (layouts, follow selection, exceptions). This initiative is the **rig side** those tasks read: it makes the controllers exist on the character.
- **The correction layer** for capture is planned in `mocap-blender`, initiative `baseline`, task `import/3-nla-layers` (locked base track + correction track in Combine mode), for animated empties, not for the MPFB rig.
- **Hands driven by a few controls:** corpo-molas, `limites-torcao` task 3 (curl, spread, thumb, pose library). Reused here, not repeated.
- **The face's capture and believability:** initiatives [faces](../faces/faces.md) and [animation-face](../animation-face/animation-face.md) (52 ARKit shapes from MPFB's Faceunits 01, mouth faders, lip contact). This initiative only adds the animator's controls over that face.

**Out of scope:** muscles, fat and springs (corpo-molas); garments (roupas-parametricas); the MIDI devices and their mappings (`mocap-blender` control-surface).

## Epics (outlined; order proposed, Rafael's to confirm)

1. [mapa-personagem](epics/mapa-personagem/mapa-personagem.md): the character map produced with the rig, the contract `mocap-blender` task 8 reads.
2. [camada-correcao](epics/camada-correcao/camada-correcao.md): the capture as a locked base and the animator's keys on top, on the MPFB rig.
3. [poses-corpo](epics/poses-corpo/poses-corpo.md): body pose shapes and a pose library, within corpo-molas' limits.
4. [controles-rosto](epics/controles-rosto/controles-rosto.md): face controls over the ARKit shapes: visemes, expressions, per-character gain.

## Open decisions (Rafael)

- **Where the character map's format lives.** It crosses repositories (`mocap-studio` makes it, `mocap-blender` reads it), so by the repositories' rule it starts in `mocap-contracts`, owned by its producer. `mocap-blender` task 8 proposes a JSON next to the `.blend` and a builder inside `mocap-blender`; both cannot hold.
- **Order against corpo-molas.** Poses and limits share joints: `poses-corpo` needs `limites-torcao` task 2 (limits). `mapa-personagem` and `controles-rosto` do not.
- **What is a "controller" here:** a bone of `HM_controles`, a custom property driving several bones, or a shape key. `mocap-blender` task 8 reads all three kinds of range.

## Gate

To be defined with Rafael. Proposed: on Cibele and Carla, Rafael poses a still, corrects a stretch of the CMU walk and acts a short line of dialogue with the face controls, in Blender alone, without touching a deform bone or a shape key directly.

## Branches

From `dev`: `dev → features → controles-animador → epics → <epic> → tasks → <task>`, in a clone without another active chain (corpo-molas has its own).
