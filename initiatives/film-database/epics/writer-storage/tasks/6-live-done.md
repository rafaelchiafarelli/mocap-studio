# 6 — The storyboarder's changes while the writer is open

**Repository:** `mocap-writer` · **Needs:** 2-4

**Out:** a timer (about 2 s) asks `db.changed()`; the bible panel, annotations and an open item form reload what changed, keeping the cursor and what is being typed. Two saves of one record: the writer saves what it changed onto the record as it is now, and asks only when both changed the same value, showing both.

**Done when:** tests with a second process writing as the storyboarder; checked by hand with both programs open.

**Done (2026-12-22):** `mocap-writer` f29487b4, merged into `tasks` (c3d04e1e). `trelby/merge.py` merges two saves of one record: what only the other program changed stays, the writer's changes win elsewhere, a value both changed is asked (Keep mine / Keep the storyboard's) through `MyFrame.askConflict`, given to every film by `OpenFilms`. The bible (`Bible.write` → `mergeOnto`) and a shot's picture (`Annotations.write` → `decide`) use it. `MyFrame.liveTimer` (2 s) runs `OpenFilm.refresh` for each open film (`db.changed()` first); the bible tree is rebuilt only when its shape changed, otherwise the open item's rows are read again except the one being typed in; the script is repainted when an annotation changed. Tests: a second process writes as the storyboarder (`test_bible`, `test_annotations`, `test_openfilms`); 508 on Linux, 507 + 1 skipped on Windows. **Still open:** the check by hand with both programs open, done with Rafael at task 8.
