# writer-storage — the writer reads and saves through the film database

**Goal:** the writer keeps its screens and its behaviour, and its records (bible, notes, shots, scenes, settings, ids, history) live in the film's database instead of JSON files, so the storyboarder can work on the same film at the same time. `script.fountain` stays a file.

**What makes it small:** every record the writer writes goes through one function, `Film.writeText(rel, text, by)` (`mocap-writer/trelby/film.py`), and is read by a few loaders (`Bible.load`, `Annotations.load`, `scriptsettings`, `frontmatter`, `sync`, `Film.newId`, `Film.changes`). The plan puts a store behind them: the files as today, or the database. The screens don't change.

**Order:** 1 → 2 → 3 → 4 → 5 → 6. Tasks 1 and 2 change nothing a user sees; 3-4 work only on a film marked as kept in the database; 5 is the day a film changes over; 6 is the gate.

## Tasks

1. **contracts** (`mocap-contracts`): what the database still lacks for the writer, and a release.
2. **store** (`mocap-writer`): the files behind one interface, no change of behaviour.
3. **database-store** (`mocap-writer`): the same interface on the database.
4. **history-and-review** (`mocap-writer`): revert, review and the change log from the database.
5. **live** (`mocap-writer`): seeing the storyboarder's changes, and two saves of one record.
6. **change-over** (`mocap-writer` + `mocap-contracts`): a film moves to the database, once; with `film-migration/opening-old-films`.
7. **gate**: Rafael edits a scene in the writer and its shots in the storyboarder for a session.

## Decisions for Rafael

- **D1, a release of `mocap-contracts`** (tag and push): the writer pins a released tag, so nothing of the database reaches the installed writer before one. It would also carry `safety` (backups) and the converter.
- **D2, the mark in `film.json`**: a film kept in the database says so in `film.json`; an older writer then refuses to open it instead of editing files nobody reads any more.
- **D3, the old files**: on change-over the writer's JSON files move to `<film>/arquivos-antes-do-banco/<date>/`, never deleted; photos, plans and `.blend` files stay where they are.
- **D4, the Docker writer**: a film in the database opens for writing only in the Windows writer (the database refuses WSL and Docker on a Windows disk). The Docker writer could open it read-only.
