# film-migration — from a folder of files to the database

**Status:** Planned 2026-12-21; `converter` and `real-film` tasks written 2026-12-22 (`epics/README.md`); `converter` and `real-film` done: Rafael's film is in its database since 2026-12-22, the files still the original. Next: `opening-old-films`, with `film-database/writer-storage`. Comes right after `film-database` epics 1-4 (Rafael, 2026-12-21), before the storyboarder's screens.

**Goal:** an existing film enters the database whole, and can come back out.

**Repository:** `mocap-contracts` (the converter of the writer's files), `mocap-storyboard` (its own files, once); later called by the writer when it opens an old film.

**Rules:**
- The script stays `script.fountain`. Everything else in JSON goes to tables; pictures, `.blend` and PDFs stay files, named by their path.
- A full backup zip is made first. The old files stay where they are until the writer uses the database; then they are moved aside, never deleted.
- A dry run first: what will enter, what is broken, what has no place.
- Proof by return: exporting the database gives back the same records.
- Running it twice changes nothing. Running it after the writer saved brings only what changed in the writer's data, and never touches the storyboarder's tables.
- Until the writer itself uses the database (`film-database/writer-storage`), the files are the original and the database is the copy. On the day of the change the roles swap, once per film.

**Known consequence:** whatever reads the JSON files today stops seeing changes. That is the `mocap-preprod` agents (parked) and any reading of the film by hand or by git. The export covers them.

## Epics (outlined)

1. `converter` — files to database and back, with the report; the `Shot` annotations included; `pecas.json` by the storyboard itself, since its format is the storyboard's.
2. `real-film` — a copy of Rafael's film first, then the film itself; he judges the result.
3. `opening-old-films` — the writer offers the migration on opening, with the backup; together with `film-database/writer-storage`.

**Gate:** a copy of Rafael's real film migrates, opens in both programs, and exports back equal. Only then the real one.
