# 6 — The storyboarder's changes while the writer is open

**Repository:** `mocap-writer` · **Needs:** 2-4

**Out:** a timer (about 2 s) asks `db.changed()`; the bible panel, annotations and an open item form reload what changed, keeping the cursor and what is being typed. Two saves of one record: the writer saves what it changed onto the record as it is now, and asks only when both changed the same value, showing both.

**Done when:** tests with a second process writing as the storyboarder; checked by hand with both programs open.
