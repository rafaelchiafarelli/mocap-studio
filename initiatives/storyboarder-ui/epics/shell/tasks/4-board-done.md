# 4 — The board

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 3

**Out:** the Board tab, as in the mock-up (`G:\mocap-studio-downloads\review\2026-12-22\mockup_storyboarder\`): one row of cards per scene, headed by its number and heading, in story order (`planos.in_board_order`); a card is the drawing (the PNG, scaled), the shot's name, size · angle · movement · lens, its warnings, and a mark: "drawing…", "out of date", "not drawn: <reason>". Zoom (card width). A scene with no shot says how to mark one. Double-click opens the shot in the Panel tab (only its name, for now). Dragging a card inside its scene changes `ShotPicture.order` of the shots of that scene in one group, as the storyboarder; a stale record (the writer saved meanwhile) reads the board again and says so.

**Done when:** tests off screen on a neutral film with three shots in two scenes: cards in order, marks follow the queue, a drag writes the order and the engine's order follows; checked by hand on a copy of a film.

**Notes (2026-12-22):** `storyboarder/board.py`, `film.reorder`; `filme_neutro.make(root, three=True)`. Checked for real on Windows on the three-shot neutral film: the board in pt-BR, "desenhando…" and "(2 na fila)" while the Blender kept open drew the shots one by one (5.5, 9.3, 12.5 s), then every card with its drawing; pictures in `G:\mocap-studio-downloads\review\2026-12-22\storyboarder_shell\`. Then a blank "no drawing yet" for a card not drawn and a colour for "drawing…". The drop is tested with a stand-in event; the real drag is Rafael's check (task 7). Tests: `test_prancha.py` (9); Linux 92, Windows 91 + 1 skipped.
