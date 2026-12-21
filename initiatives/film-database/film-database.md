# film-database — one Harpia database for the writer and the storyboarder

**Status:** Planned 2026-12-21, epics outlined, no tasks yet. Waits for Rafael's decisions below.

**Goal:** the writer and the storyboarder work on the same film, at the same time, without contradicting or overwriting each other (Rafael, 2026-12-21).

**Repositories:** `mocap-contracts` first (schema, access, rules), then `mocap-storyboard`, then `mocap-writer`.

## Where one program ends and the other begins (proposed)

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
- SQLite lets several programs open one file and makes writers wait for each other. That protects the file, not the meaning: a program can still save over what it hasn't seen. Hence owners, and a revision number on each record: a save made from an old revision is refused and the program reloads.
- `mocap_contracts.db` has create, read, list and update, no delete, and no transaction over several records.
- Locks between a Windows program and a WSL one on the same file are not to be trusted: both programs run natively on Windows.
- A live database must never sit in a folder that a cloud service synchronizes.

## Epics (outlined)

1. `two-writers` — proof first: two Windows processes on one film for some minutes, one killed in the middle; nothing lost, stale saves refused. Decides whether a central service is needed.
2. `storyboard-tables` — shots' picture, pieces, assignments, light states, marks. Replaces `storyboard/pecas.json` and `estado.json`.
3. `writer-tables` — bible, annotations, scene index, settings, history as tables.
4. `writer-storage` — the writer reads and saves through the database; its screens don't change.
5. `safety` — the film's backup zips hold a consistent copy of the database, and an export to JSON files is always possible.

Epics 1 and 2 are enough for the storyboarder to exist: until 3 and 4, it reads the writer's files and never writes them. Nothing can be overwritten in that stage, because each side writes only its own.

## Decisions for Rafael

1. The table of owners above.
2. Two stages (storyboard's tables first, the writer's later) or everything at once. Proposed: two stages, so the writer he uses daily is touched only after the design is proven.
3. The bible's descriptions: the writer's only, or the storyboarder may edit them too? Proposed: the writer's; the storyboarder keeps its own "how to draw it" text beside.
4. One database file (`workflow.sqlite` grows) or a new one. Proposed: one, renamed.

**Gate:** both programs open on the same film; Rafael edits a scene in one and its shots in the other for a session, closes both in any order, and nothing is lost or undone.
