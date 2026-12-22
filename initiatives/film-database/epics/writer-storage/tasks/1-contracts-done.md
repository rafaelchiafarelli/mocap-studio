# 1 — What the database still lacks for the writer

**Repository:** `mocap-contracts`
**Needs:** film-database 1-4, film-migration converter

**Out:**
- `BibleEntry.folder`: the item's folder, relative to the film root. Its file values (photos, plans) are written relative to it (`trelby/bible.py`), and it changes when the item is renamed or moved; the export uses it instead of making one up. `db.SCHEMA` 3.
- `Film.storage` (`film.json`): files or database. An older program refuses a `film.json` with it (unknown key), which is the point (D2).
- `film_convert` refuses a film whose storage is the database: run on it, it would delete every record the files no longer have.
- Release `v0.9.0`: CHANGELOG, tag, push (D1).

**Done when:** tests; the fixtures of `film-v1` and `film-tables-v1` gain the new fields; the converter fills `folder` from where each `item.json` is.

**Notes:**
- 2026-12-22: folder, storage mark and the converter's refusal done and merged into `mocap-contracts` `dev` (with all of `film-database` and `film-migration/converter`), not pushed. The release waits for one answer: `dev` also holds `human_model.harpia`, marked "not tagged yet: waiting for Rafael's review".
- Released 2026-12-22 as `v0.9.0` (tag and push, with `human_model.harpia`, Rafael's go-ahead). The writer's backups (`fixes/000111`) pinned to it and merged into its `dev`; the storyboard engine installed with it; Yara and TicTac converted again, each item now with its folder.
