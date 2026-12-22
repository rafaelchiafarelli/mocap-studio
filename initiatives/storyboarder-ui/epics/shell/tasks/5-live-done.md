# 5 — What the writer saves shows

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 4

**Out:** a 2 s timer asks the database `changed()`; when it changed, the film is read again (`planos.open_film`, one group), the board is updated in place (keeping the scroll and the selected card): a new shot appears and is queued, a removed one leaves, a renumbered or moved one goes to its place, a changed one is queued again (`outdated`). The writer's text of a shot (passage, description) follows too.

**Done when:** tests with a second process writing as the writer (as `mocap-writer`'s `test_bible.py` does as the storyboarder): add, change, remove, renumber; checked by hand with the writer open.

**Notes (2026-12-22):** `MainWindow.check_live`, `Board.selected`. A shot the writer changed is compared as the engine resolves it (`planos.shots`), so whatever changes its drawing or its card counts. Tests: `test_ao_vivo.py` (7: change, nothing, add, remove, renumber, selection kept, timer); Linux 99, Windows 98 + 1 skipped. By hand with the writer open: Rafael's check (task 7).
