# musculos — muscle bones that bulge and slide by themselves

**Method (Rafael's reference, youtu.be/xwtwhvv63kM, for the biceps):** limb bones turning on one axis; a muscle bone at each muscle's centre, a copy of the limb bone placed by anatomy; Transformation constraints map the joint's rotation to the muscle bone's scale and rotation (a better tool than drivers here); the triceps needs two constraints, one for rest-to-flexion and one for extension. Origins and insertions are pinned to MPFB vertices, so the same muscles fit any MPFB body; their weights come from MPFB's regions, not painting.

**Tasks (outlined; scoped after ajudantes-junta's verdict):**
1. biceps and triceps (the video's case)
2. forearm flexors and extensors
3. thigh: quadriceps and hamstrings
4. calf
5. glutes
6. trunk: rectus abdominis, obliques, pectoral, latissimus, trapezius

Each muscle bone carries a child on a damped spring (epic `gordura-molas`) for the flesh's jiggle.
