# 2 — The bible from and to the database

**Repository:** `mocap-writer` · **Needs:** 1

**Out:** `Bible.load` reads `BibleEntry` (with `folder`), story and look values and scene links; `Bible.save`, `create`, `rename`, `move`, `delete`, `saveNotProps` write them in one group each, `seen` = the records as last read. Folders and the files in them (photos, plans) stay files, moved as today. History told by the database, `by` the creator or the agent.

**Done when:** the bible's tests pass on a film in the database; a neutral film edited in the writer exports back to the files the old writer would have written.

**Notes:**
- Done 2026-12-22 in `mocap-writer`, branch `2-bible` (chain `dev → features → film-database → epics → writer-storage → tasks → 2-bible`), merged up to `tasks` only: 3 and 4 come before `dev`, since a film is half in files until then.
- `Film.create` makes the database and marks `film.json` (`storage` `DATABASE`); `Film.open` opens it as the writer (an agent's film: as the agents); a missing, newer, busy or other-system database does not open (`FilmError`). A film not marked has an empty bible and one problem naming the converter.
- Bible ids come from the database's counter of the space, in the item's group (a refused item gives its number back); the annotations still take theirs from `ids/w.json` until 4.
- A folder no longer found on disk is a problem the creator relinks (`Bible.setFolder`); the item stays, known by its id.
- The review's reject reads the database's history (part of 5, needed now for the suite): the history has no mark of where one save ends, so the changes next to each other by one author on one item count as one save. Two proposals in a row by the same agent on the same field: rejecting the second puts back the value from before the first. Task 5 may want a group mark in `RecordChange` (a contracts change).
- `tools/make_fixture_film.py` now makes a film with its bible in `workflow.sqlite`: mocap-preprod's fixture, when made again, needs to read it through `db.snapshot` (D4).
- Tests: Linux 504, Windows 503 + 1 skipped.
