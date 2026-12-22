# film-database — one Harpia database for the writer and the storyboarder

**Status:** Tasks written 2026-12-21 (`epics/README.md`); the proof says yes for two Windows programs (`proof/README.md`), and `two-writers` is done in `mocap-contracts`, released with the rest in `v0.9.0` (2026-12-22). `storyboard-tables` 1-3 and `writer-tables` are done there too, and the storyboard engine reads the film from the database on Windows (`storyboard-tables/4`). Tried on the real film, reading only: its bible, shot, scenes, settings and history go to the tables and come back equal. `safety` is done: whole copies, export to files and back, and no opening across Windows and WSL. `film-migration` is done too: Rafael's film is in its database (2026-12-22). TicTac too, the same day: the only two films of the old writer. `writer-storage` (`epics/writer-storage/README.md`) 1-7 done: the writer saves only in the database, Yara and TicTac changed over, installer `2026.12.22` (not pushed). Next: its task 8, Rafael's gate.

**Goal:** the writer and the storyboarder work on the same film, at the same time, without contradicting or overwriting each other (Rafael, 2026-12-21).

**Repositories:** `mocap-contracts` first (schema, access, rules), then `mocap-storyboard`, then `mocap-writer`.

## Who edits what (agreed by Rafael, 2026-12-21, second version the same day)

The rule: **one value, kept once.** Some data has one editor; what is decided in the writer and refined in the storyboard has two, and both change the same record. The storyboarder has autonomy over the picture, and the bible stays the film's reference: a colour changed in the storyboard is changed in the bible.

| Data | writer | storyboarder |
|---|---|---|
| Script text (`script.fountain`, stays a file), scenes and their index | edits | reads |
| Bible: which items exist, names, general description, story, personality, voice, links to scenes | edits | reads |
| **Bible, appearance** (`bible.LOOK`): a character's body, face, hair, hands and, per scene, clothes and physical state; a prop's look and state; a set's size, openings, surfaces, style, light and dressing; a wardrobe piece, its condition, changes, hair and make-up; everyone's photos and references | edits | **edits** |
| Notes and directions about the story | edits | reads |
| Shot: its place in the text (scene, quote) | edits | may add a shot; never moves an anchor |
| **Shot, picture**: size, angle, position, lens, light, movement, pose, emotion, order | edits | **edits** |
| Pieces, light states and marks of a set, drawings, piece library | reads | edits |

- What is true of one shot only (the button lit in this panel) stays in the shot and never changes the bible.
- Two editors of one record: the save hands back the record as it was read, and is refused if the other program changed it meanwhile.
- Until the writer saves in the database (`writer-storage`), the bible there is a copy of its files: the storyboarder only reads the appearance until then, or the next copy would undo its edits.

A shot is two records with one id: the mark (writer) and the picture (both).

When the text changes: the shot stays, and the storyboarder shows "the text changed". When a scene goes: its shots are listed as orphans, never deleted.

## What is known

- The film already has a Harpia database: `workflow.sqlite`, through `mocap_contracts.db`. Its rule today is **one program writes at a time**, and its text says two writers would need a central service. This initiative has to revisit that.
- SQLite lets several programs open one file and makes writers wait for each other. That protects the file, not the meaning: a program can still save over what it hasn't seen. Hence owners, and a check on every save: the program hands back the record as it read it, and if the stored one is no longer the same the save is refused and the program reloads. (First planned as a revision number; comparing needs no new field and changes no existing table.)
- Used by two programs, `mocap_contracts.db` up to v0.8.0 loses changes silently (proof). `two-writers` added groups, delete, the stale check, owners and noticing the other's changes.
- Locks between a Windows program and a WSL one on the same file are not to be trusted: both programs run natively on Windows (confirmed by the proof: it fails). The limit is SQLite's file lock, not Harpia: its messages cross systems, so agents in Docker could ask a Windows program to write for them. Not tried.
- A live database must never sit in a folder that a cloud service synchronizes.

## Epics (outlined)

1. `two-writers` — the proof (done: no central service needed), then the access it asked for (done 2026-12-21).
2. `storyboard-tables` — shots' picture, pieces, assignments, light states, marks. Replaces `storyboard/pecas.json` and `estado.json`.
3. `writer-tables` — bible, annotations, scene index, settings, history as tables.
4. `safety` — the film's backup zips hold a consistent copy of the database, and an export to JSON files is always possible.
5. `writer-storage` — the writer reads and saves through the database; its screens don't change. **After `film-migration/converter`**, with the design judged on a real film.

Order with the migration (Rafael, 2026-12-21): epics 1-4, then `film-migration/converter`, so the real film is there to work on and judge; then `writer-storage`. Until `writer-storage`, the writer goes on saving files and the database holds a copy of them, renewed by the converter and written by nobody else; the storyboarder's own tables are never touched by that renewal.

## Decisions for Rafael

None open. Decided 2026-12-21: the storyboarder edits the bible's appearance too (no second description beside it), and there is one database per film: `workflow.sqlite` grows and gets a better name in `film-migration`.

**Gate:** both programs open on the same film; Rafael edits a scene in one and its shots in the other for a session, closes both in any order, and nothing is lost or undone.
