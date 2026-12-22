# 2 — The files behind one interface

**Repository:** `mocap-writer`
**Needs:** 1

**Out:** `trelby/store.py`, `FileStore`: everything the record modules read and write about a film, by record, not by path: bible items (with their folder), not-props, annotations, shot counters, scene index, script settings, front matter, ids, change log. `Film.writeText`, `deleteFile` and the loaders' globs move behind it. Photos and other files of an item stay files, handled as today.

**Done when:** the whole suite passes unchanged, on Linux and Windows, and `check.exe` passes; no screen changes. Nothing else changes in this task: it is the seam for 3.
