# 2 — Everything out, as files

**Repository:** `mocap-contracts`
**Needs:** writer-tables, storyboard-tables

**In:** the database

**Out:**
- `db.export(folder)`: today's JSON files, readable without any of our programs.

**Done when:**
- Export, import, export: both exports equal.

**Notes:**
- Rafael's way out if the database is ever abandoned, and what the parked agents read.
- Done 2026-12-21: `Database.export(folder)` and `db.from_export(folder, path)`. The folder has the film's files and `database/<Table>.json` with every record; the way back reads only the second, since the files have no place for part of it. Tried with the real film's data, reading only: every file exported came out the same bytes, with the same name.
- Not in the database, so not in the export: the script, `film.json` and `bible/sync/` (the last changes sent to the agents). `film-migration/converter` has to leave them where they are.
