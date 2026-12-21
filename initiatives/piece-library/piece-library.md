# piece-library — the local library of pieces, with a copy in the cloud

**Status:** Planned 2026-12-21, epics outlined. Can start before the screens.

**Goal:** a piece made once serves every film, and isn't lost with the computer.

**Repository:** `mocap-storyboard`.

**A piece is** a folder: the `.blend` (one collection with the piece's name, metres, front to -y, flat ink colours), a picture, and a record: name, words to find it, size, variations and attachments, origin, **license, author, link**, what it cost.

**Rules:**
- No license recorded, no entry. Only licenses that allow commercial use (`licenses`, mocap-workflow skill).
- A film uses its **own copy** of a piece: changing the library never changes a finished panel. Updating is a choice, piece by piece.
- What needs credit (CC-BY) goes to the film's list of credits by itself.

## Epics (outlined)

1. `format` — the piece's record (Harpia), the checks, the picture made by the engine itself.
2. `local` — add, find, copy into a film. The ship's pieces are the first test.
3. `cloud` — Google Drive.

The writer's `visual-references/library` (reusable items as a film root) overlaps with this one: proposed that it is dropped there and lives here.

## Decisions for Rafael

1. **How it reaches the Drive.** Proposed: the library is a folder that Google's own Drive program for Windows keeps synchronized, with nothing to build. The other way, the Drive's API inside the program, brings login, permissions and conflicts to maintain; only if the first falls short.
2. Where the library sits (proposed: a folder of its own, outside every film).

Pieces are files and may sit in a synchronized folder; the search index is a database, so it stays outside it and is rebuilt from the pieces.

**Gate:** a piece from one film is found by name and used in another, and comes back from the Drive on an empty folder.
