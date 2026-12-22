# 1 — Shots: the picture

**Repository:** `mocap-contracts`
**Needs:** two-writers/3

**In:** the 34 fields of the Shot catalog; what the engine reads (`mocap-storyboard/scripts/planos.py`)

**Out:**
- `ShotPicture`: the shot's id, order in the scene, framing, camera, position (side and reference), lens, light, movement, pose and emotion per character, a description, the hash of the text it was last seen with.
- Characters and props in frame as links to bible ids.

**Done when:**
- Every field the engine reads has its place; the ones it ignores are listed and kept out or marked.
- Broken links are refused, as in the bible's rules. Choices outside the catalog's options are kept: the writer's form lets one be typed.

**Notes:**
- Done 2026-12-21, with 2 and 3, in `mocap-contracts` branch `1-3-storyboard-tables`: `schema/Include/storyboard.harpia`. All 34 fields have a column, since the writer edits them too; `test_storyboard.py` checks it. The engine ignores 21 of them for now.
- A list in a table can hold only plain fields (Harpia V6 breaks on deeper ones), so places are `at_x`, `at_y`, `at_z`.
- Position becomes a choice plus a reference, not free text; the text typed so far is kept beside it.
- Pose and emotion: the list of values belongs to `storyboarder-ui/poses`; here they are words.
