# 5 — The storyboarder's changes, while the writer is open

**Repository:** `mocap-writer`
**Needs:** 3

**Out:**
- A timer (about 2 s) asks `db.changed()`; when true, the bible panel, the annotations and the open item form reload what changed, keeping the cursor and what the creator is typing.
- Two saves of one record (a bible look value, a shot's picture): the writer saves what it changed onto the record as it is now. Only when both changed the same value it asks, showing both.

**Done when:** tests with a second process writing as the storyboarder; checked by hand in the real window with both programs open.
