# animation-face

**Goal:** the face of the animation body, believable in speech and expression, built the way the body was: a simple physical model plus the right anatomy, judged against the mouth faders on the same recording (Rafael, 2026-11-12).

**Status:** planned 2026-11-12. Epic 1 done the same day, awaiting Rafael: the faders ran unchanged on the new woman (`blender/face_character.py`), with the same mouth curves as the approved baseline (jaw correlation 0.33, 0.28 and 0.87 for setups A, B, C); video in `G:\\mocap-studio-downloads\\review\\2026-11-12\\rosto\\`. Builds on branch `animation-body`.

Epic 2 first round (2026-11-12), awaiting Rafael. Measured on the baseline: at each M only 38 to 47% of the mouth's width touched (the sides stayed 1 to 6 mm open, teeth showing), and at each F the lower lip stopped 0.5 to 1.4 mm short of the upper teeth, rolled in under the upper lip. With `blender/lip_contact.py`, 82 to 84% of the width touches at M, with no lip crossing the other, and the F reaches 0.2 mm from the teeth; the largest give is 4.6 mm. A first try met the lips by vertical rays and misread a lip behind the other as inside it. The F still looks sucked in, since its pose rolls the lower lip (`mouthRollLower` 0.7, `lipBite` 1.0); a copy with 0.2 and 0.3, the contact lifting the lip to the teeth, is offered beside it, not applied to the fader reference. Video in `G:\\mocap-studio-downloads\\review\\2026-11-12\\rosto\\contato_labios\\`.

Epic 3 first round (2026-11-12): cheeks, jowls and lips as masses on springs pushed by their own motion, with the body's wave model (`tools/face_tissue.py`, `data/face_tissue.json`, by eye). On the baseline recording they move 0.36, 0.46 and 0.29 mm at most: she sits and talks, and the face's soft parts accelerate 0.6 to 2 m/s² (99th percentile), too little to show. Baked with the fader `face_sway` in `G:\\mocap-studio-downloads\\review\\2026-11-12\\rosto\\tecido_mole\\`. It will show with the head's bounce at each step, or a recording with fast head turns.

Epic 5 quick test (2026-11-13): Audio2Face-3D v3.0 (identity Mark, the earlier test's scripts in `experiments/face-history/audio2face/`) on the baseline's voice, its mouth on the same face, with eyes, brows and head from the tracking (`experiments/face-mouth/apply_a2f_mouth.py`). Its opening follows the video's at 0.48 correlation, 0.50 with 3 frames of delay, against 0.33 for the faders from sound alone (setup A) and 0.87 for setup C, which takes the opening from the video. Its lips seal poorly at M: 12 to 26% of the width touches at the first four, 75 and 83% at the last two, against 38 to 47% for the faders without contact. At F the lower lip stays 2.4 to 4.8 mm from the upper teeth (faders 0.5 to 1.3). It runs at 0.5 s per second of audio on the CPU. Video in `G:\\mocap-studio-downloads\\review\\2026-11-12\\rosto\\audio2face\\`. Rafael's verdict (2026-11-13): the faders look better.

Dense skin tracking (2026-11-13, `experiments/face-dense/`): BootsTAPIR on the baseline recording, moved onto the woman's mesh as a vertex cache. The tracks agree with MediaPipe within 2 px on a 372 px face. On the character the mouth barely opens: the lips' opening follows the actress's at 0.52 correlation with a 6 px grid and 0.82 with 4 px, and stays 3.8 mm open where hers is shut, since the query frame had the mouth shut and the tracker followed one lip on the seam. Next: lips queried on an open-mouth frame, a finer grid on the mouth and a coarser one elsewhere. Videos in `G:\\mocap-studio-downloads\\review\\2026-11-13\\`.

**Animator's face controls** (acting the face by hand, visemes and expressions as shapes, per-character gain) are planned in [controles-animador](../controles-animador/controles-animador.md), epic `controles-rosto` (2026-12-08).

## Decided by Rafael (2026-11-12)

- Start with the recordings we already have; then record videos aimed at the problems found.
- Other actors will likely go through the same process, for variety in the face mesh and its detection.
- Audio to face has to be tested.
- Carried over from `initiatives/faces/faces.md`: the actor performs and the character keeps its own face; AI doesn't make the final face pixels; new work must beat the mouth faders on the same recording, in his judgement; only he moves that reference.

## Epics, in order

1. **faders-on-new-face**: the mouth faders, unchanged, on the animation body's woman, with the 52 ARKit shapes from MPFB's Faceunits 01 (CC0), on the baseline recording. The reference to beat on this face.
2. **lip-contact**: P, B and M need the lips pressing together, and F the lower lip on the upper teeth; contact, not a shape imitating it (as with the hands: they touch and the skin gives).
3. **face-soft-tissue**: cheeks, jowls and lips with a little inertia, moved by the head and the step's impact.
4. **eyes-alive**: small gaze movements and blinks with the lid's own motion.
5. **audio-to-face**: Audio2Face-3D (NVIDIA Open Model License, commercial use allowed) again on this face, and a sound-to-pose route through the faders' phoneme table; Portuguese to be checked.
6. **variety**: a recording plan aimed at the problems found, and other actors, to see how the face mesh detection varies.

Each epic is judged by Rafael in simple videos with the recording's sound.
