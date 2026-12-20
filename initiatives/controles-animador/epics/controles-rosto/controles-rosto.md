# controles-rosto — the face's controls for the animator

**What:** the character's face (52 ARKit shapes from MPFB's Faceunits 01, [animation-face](../../../animation-face/animation-face.md)) gets controls for acting by hand: jaw, lips, visemes, brows, lids and gaze as group shapes; expressions (smile, frown, surprise…) and Audio2Face poses as pose shapes; a per-character gain, so a caricatured character exaggerates the same performance (Rafael's character amplification). The knob order the VAVE6412 expects (Audio2Face poses, common faces, controllers) comes from here.

**Fixes on the way:** [faces](../../../faces/faces.md) records that Rigify's face control rig generates but the mesh is not connected to it.

**Not here:** whether the face is believable, lip contact, soft tissue, eyes alive, audio to face (animation-face); new work there is still judged against the mouth faders.

**Tasks (outlined):**
1. face controls over the ARKit shapes (bones or custom properties, decided with Rafael), with their ranges, in the character map
2. visemes and expressions as pose shapes; which ones first is Rafael's list (`mocap-blender` task 8's open decision)
3. per-character gain over the face controls, declared per character, neutral by default
4. the mouth faders and the capture writing into the same controls, so hand acting corrects a captured face (with camada-correcao)
