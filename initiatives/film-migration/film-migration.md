# film-migration — from a folder of files to the database

**Status:** Planned 2026-12-21, epics outlined. Needs `film-database` (`writer-tables`).

**Goal:** an existing film enters the database whole, and can come back out.

**Repository:** `mocap-contracts` (the converter), called by the writer when it opens an old film.

**Rules:**
- The script stays `script.fountain`. Everything else in JSON goes to tables; pictures, `.blend` and PDFs stay files, named by their path.
- A full backup zip is made first. The old files are moved aside, never deleted.
- A dry run first: what will enter, what is broken, what has no place.
- Proof by return: exporting the database gives back the same records.
- Running it twice changes nothing.

**Known consequence:** whatever reads the JSON files today stops seeing changes. That is the `mocap-preprod` agents (parked) and any reading of the film by hand or by git. The export covers them.

## Epics (outlined)

1. `converter` — files to database and back, with the report.
2. `opening-old-films` — the writer offers the migration on opening, with the backup.
3. `storyboard-files` — `pecas.json` and the `Shot` annotations into the storyboard's tables (can come first, with `film-database/storyboard-tables`).

**Gate:** a copy of Rafael's real film migrates, opens in both programs, and exports back equal. Only then the real one.
