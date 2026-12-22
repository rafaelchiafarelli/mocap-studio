# 1 — The writer's files to the database, again and again

**Repository:** `mocap-contracts`
**Needs:** `film-database` 1-4

**In:** a film root: its `film.json` parts (missing ones at the writer's default paths), the bible, annotations, scene index, settings, id counters, shot counters, history.

**Out:**
- `film_convert.plan(root)`: what would enter, change or leave each table, what is broken (a file its message refuses), and what stays a file (the script, `film.json`, `bible/sync/`, `backups/`, `storyboard/`, pictures, anything else). Writes nothing.
- `film_convert.convert(root)`: does it, in one group. Then exports the database and compares the writer's files with the film's: any difference is reported.
- `python -m mocap_contracts.film_convert <film root> [--do]`: the plan, or with `--do` the conversion, in words.

**Rules:**
- Running it twice changes nothing; after the writer saved, only what changed is written (`Table.replace`).
- A shot's picture keeps what only the storyboard has (order, side, subject, light state, text hash, a person's pose, emotion, variation). Its catalog columns come from the file: until `writer-storage` the storyboarder only reads them.
- A shot gone from the files: its mark goes; its picture too, unless it holds storyboard-only fields, then it stays and is reported.
- Counters never go back: the larger of the file and the database.
- History: the file lines not yet in the database are added at the end. If the database's are not the files' first lines, the history is left as it is and reported.
- The first conversion of an empty database writes as no program (the files' history already tells it); later ones as `writer`, by `converter`, so each change is in the history.
- The storyboard's tables are never touched.
- A broken file stops nothing, unless it is the scene index or a settings file: then nothing is written.

**Done when:**
- Tests on a neutral film: plan, convert, convert again (nothing), change a file and convert (only that), a shot with storyboard data kept, broken file, history that doesn't match.
- On a copy of the real film, reading only the original: the export gives the same files.

**Notes:**
- Done 2026-12-22 in `mocap-contracts` (branch `film-migration`; the flat container branches were taken by `film-database` in that clone, so the chain is `film-migration → converter → 1-writer-files`). A film file with Windows line ends is no difference.
