# 1 — A whole copy in the backup

**Repository:** `mocap-contracts, then mocap-writer`
**Needs:** two-writers/2

**In:** the writer's backup zips (`trelby/backups.py`)

**Out:**
- `db.copy_to(path)`: a consistent copy while programs work (SQLite's own backup).
- The writer's zips carry that copy, never the live file.

**Done when:**
- A copy taken during heavy writing opens, is whole, and holds only complete groups.

**Notes:**
- Done 2026-12-21: `db.copy(path, dest)` and, in memory, `db.snapshot(path)` in `mocap-contracts` (branch `epics`); the writer's zip on its branch `fixes/000111/backup-film-database`. That branch points at a `mocap-contracts` commit not released yet, so it goes into the writer's `dev` only after a tag.
- A database only opened, with nothing saved, makes no new zip: opening changes the file's bytes, so its records are compared (`Database.digest()`).
