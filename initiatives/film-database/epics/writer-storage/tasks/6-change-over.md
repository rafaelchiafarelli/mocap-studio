# 6 — A film moves to the database, once

**Repository:** `mocap-writer`, with `mocap-contracts`
**Needs:** 3, 4, 5; `film-migration/opening-old-films`

**Out:** on Open film, a film still in files is offered the move. On yes: a backup zip, a last conversion, the mark in `film.json`, the old JSON files moved to `arquivos-antes-do-banco/<date>/` (D3), the film opened again from the database. On no: nothing changes, and it is asked again next time. `storyboard.bat` stops converting once the film is marked.

**Done when:** tests on a neutral film; then Rafael's film, with his yes, the backup checked before.
