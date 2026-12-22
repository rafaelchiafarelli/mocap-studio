# 2 — The bible from and to the database

**Repository:** `mocap-writer` · **Needs:** 1

**Out:** `Bible.load` reads `BibleEntry` (with `folder`), story and look values and scene links; `Bible.save`, `create`, `rename`, `move`, `delete`, `saveNotProps` write them in one group each, `seen` = the records as last read. Folders and the files in them (photos, plans) stay files, moved as today. History told by the database, `by` the creator or the agent.

**Done when:** the bible's tests pass on a film in the database; a neutral film edited in the writer exports back to the files the old writer would have written.
