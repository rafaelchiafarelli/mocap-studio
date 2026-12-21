# film-database — one Harpia database for the writer and the storyboarder

**Status:** Tasks written 2026-12-21 (`epics/README.md`); the proof says yes for two Windows programs (`proof/README.md`), and `two-writers` is done in `mocap-contracts` (branch `epics`, not released). Next: `storyboard-tables` and `writer-tables`.

**Goal:** the writer and the storyboarder work on the same film, at the same time, without contradicting or overwriting each other (Rafael, 2026-12-21).

**Repositories:** `mocap-contracts` first (schema, access, rules), then `mocap-storyboard`, then `mocap-writer`.

## Where one program ends and the other begins (agreed by Rafael, 2026-12-21; limits are dealt with as they appear)

The rule: **every field has one owner, and only the owner writes it.** The other program reads it.

| Data | Owner | The other one |
|---|---|---|
| Script text (`script.fountain`, stays a file) | writer | storyboarder shows it, never edits it |
| Scenes and their index | writer (from the text) | reads |
| Bible: which items exist, name, description, links to scenes | writer | reads |
| Notes and directions about the story | writer | reads |
| Shot: its place in the text (scene, quote) | writer, since the text moves under it | may add a shot; never moves an anchor |
| Shot: size, angle, position, lens, light, movement, pose, emotion, order in the scene | storyboarder | reads |
| Which piece draws which bible item, light states, marks of a set | storyboarder | reads |
| Drawings, and whether each is up to date | storyboarder | may show them |
| Piece library | storyboarder | reads |

So the 34-field Shot form leaves the writer: there, marking a shot is selecting the text and, at most, one line of intent. A shot is two records with one id: the mark (writer) and the picture (storyboarder).

When the text changes: the shot stays, and the storyboarder shows "the text changed". When a scene goes: its shots are listed as orphans, never deleted.

## What is known

- The film already has a Harpia database: `workflow.sqlite`, through `mocap_contracts.db`. Its rule today is **one program writes at a time**, and its text says two writers would need a central service. This initiative has to revisit that.
- SQLite lets several programs open one file and makes writers wait for each other. That protects the file, not the meaning: a program can still save over what it hasn't seen. Hence owners, and a check on every save: the program hands back the record as it read it, and if the stored one is no longer the same the save is refused and the program reloads. (First planned as a revision number; comparing needs no new field and changes no existing table.)
- Used by two programs, `mocap_contracts.db` up to v0.8.0 loses changes silently (proof). `two-writers` added groups, delete, the stale check, owners and noticing the other's changes.
- Locks between a Windows program and a WSL one on the same file are not to be trusted: both programs run natively on Windows (confirmed by the proof: it fails).
- A live database must never sit in a folder that a cloud service synchronizes.

## Epics (outlined)

1. `two-writers` — the proof (done: no central service needed), then the access it asked for (done 2026-12-21).
2. `storyboard-tables` — shots' picture, pieces, assignments, light states, marks. Replaces `storyboard/pecas.json` and `estado.json`.
3. `writer-tables` — bible, annotations, scene index, settings, history as tables.
4. `safety` — the film's backup zips hold a consistent copy of the database, and an export to JSON files is always possible.
5. `writer-storage` — the writer reads and saves through the database; its screens don't change. **After `film-migration/converter`**, with the design judged on a real film.

Order with the migration (Rafael, 2026-12-21): epics 1-4, then `film-migration/converter`, so the real film is there to work on and judge; then `writer-storage`. Until `writer-storage`, the writer goes on saving files and the database holds a copy of them, renewed by the converter and written by nobody else; the storyboarder's own tables are never touched by that renewal.

## Decisions for Rafael

1. The bible's descriptions: the writer's only, or the storyboarder may edit them too? Proposed: the writer's; the storyboarder keeps its own "how to draw it" text beside.
2. One database file (`workflow.sqlite` grows) or a new one. Proposed: one, renamed.

**Gate:** both programs open on the same film; Rafael edits a scene in one and its shots in the other for a session, closes both in any order, and nothing is lost or undone.
