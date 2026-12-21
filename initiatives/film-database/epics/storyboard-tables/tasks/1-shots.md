# 1 — Shots: the picture

**Repository:** `mocap-contracts`
**Needs:** two-writers/3

**In:** the 34 fields of the Shot catalog; what the engine reads (`mocap-storyboard/scripts/planos.py`)

**Out:**
- `ShotPicture`: the shot's id, order in the scene, framing, camera, position (side and reference), lens, light, movement, pose and emotion per character, a description, the hash of the text it was last seen with.
- Characters and props in frame as links to bible ids.

**Done when:**
- Every field the engine reads has its place; the ones it ignores are listed and kept out or marked.
- Broken links and unknown choices are refused, as in the bible's rules.

**Notes:**
- Position becomes a choice plus a reference, not free text; the text typed so far is kept beside it.
- Pose and emotion: the list of values belongs to `storyboarder-ui/poses`; here they are words.
