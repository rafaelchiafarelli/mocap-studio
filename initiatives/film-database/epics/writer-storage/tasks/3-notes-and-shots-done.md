# 3 — Notes and shots

**Repository:** `mocap-writer` · **Needs:** 2

**Out:** `Annotations` loads and saves `ScriptNote`, `ShotMark` and the catalog columns of `ShotPicture` (keeping what only the storyboard has); shot numbers from `db.new_shot_number`.

**Done when:** the annotation and shot tests pass on the database; a shot changed in the storyboarder keeps its order and pose after the writer saves it.

**Notes:**
- Done 2026-12-22 in `mocap-writer` branch `3-notes-and-shots`, merged into `tasks`.
- A shot's picture is merged onto the database's at each writer save (`annotations.mergePicture`): the writer's changed columns win, the others stay as they are now, and the storyboard-only fields are never the writer's. When both changed the same column the writer wins for now; asking is task 6.
- Annotation ids and shot numbers come from the database; `ids/w.json` and `shot-counters.json` are no longer written for them.
- Tests: Linux 506, Windows 505 + 1 skipped.
