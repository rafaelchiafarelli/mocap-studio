# 5 — What the writer saves shows

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 4

**Out:** a 2 s timer asks the database `changed()`; when it changed, the film is read again (`planos.open_film`, one group), the board is updated in place (keeping the scroll and the selected card): a new shot appears and is queued, a removed one leaves, a renumbered or moved one goes to its place, a changed one is queued again (`outdated`). The writer's text of a shot (passage, description) follows too.

**Done when:** tests with a second process writing as the writer (as `mocap-writer`'s `test_bible.py` does as the storyboarder): add, change, remove, renumber; checked by hand with the writer open.
