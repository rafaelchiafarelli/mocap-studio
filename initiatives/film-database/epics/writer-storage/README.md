# writer-storage — the writer reads and saves through the film database

**Goal:** the writer keeps its screens and its behaviour, and its records (bible, notes, shots, scenes, settings, ids, history) live in the film's database instead of JSON files, so the storyboarder can work on the same film at the same time. `script.fountain` stays a file.

**Only the database** (Rafael, 2026-12-22): the only films written with the old writer, Yara and TicTac, were converted on 2026-12-22. So the writer keeps no second way of saving: it reads and saves the database only, a new film is born with one, and a film still in files is refused with the command that converts it.

**What makes it small:** every record the writer writes goes through `Film.writeText(rel, text, by)` (`mocap-writer/trelby/film.py`), and is read by a few loaders (`Bible.load`, `Annotations.load`, `scriptsettings`, `frontmatter`, `sync`, `Film.newId`, `Film.changes`). They change underneath; the screens don't.

## Tasks, in order

1. **contracts** (`mocap-contracts`): what the database still lacks for the writer, and release `v0.9.0`.
2. **bible** (`mocap-writer`): items, their folders, not-props, from and to the database.
3. **notes-and-shots**: annotations and shot numbers.
4. **script-records**: scene index, script settings, front matter, ids; a new film born with its database.
5. **history-and-review**: the change log, revert and the review view from the database.
6. **live**: the storyboarder's changes while the writer is open; two saves of one record.
7. **change-over**: Yara and TicTac marked as kept in the database, their old JSON files moved aside; the installer.
8. **gate**: Rafael edits a scene in the writer and its shots in the storyboarder for a session; nothing is lost.

Since 7 (2026-12-22) Yara and TicTac are kept in their databases, their old files in `arquivos-antes-do-banco/`; the writer `2026.12.22` saves there and `storyboard.bat` reads there. Next: 8, Rafael's gate.

## Decided by Rafael, 2026-12-22

- **D1** release `mocap-contracts` (tag and push): the writer pins a released tag.
- **D2** a film kept in the database says so in `film.json`; an older writer refuses to open it.
- **D3** on change-over the writer's JSON files move to `<film>/arquivos-antes-do-banco/<date>/`, never deleted; photos, plans and `.blend` files stay.
- **D4** a film in the database is edited only by the Windows writer; tools in WSL or Docker read it (`db.snapshot`), never write. If one ever needs to write, it asks a Windows program through a Harpia message: no conversion program between the systems.
