# 1 — Open and follow

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** panel

**Out:**
- Panel: an **Open in Blender** button: `storyboard.BLENDER` started on `<film>/storyboard/cenas/<shot>.blend` (its own window, not `-b`), without waiting; a shot not built yet is said ("not drawn yet: wait for its drawing").
- Every live tick (shell/5) the scenes of the film's shots are looked at by size and time; one that changed since the last look is queued (first when it is the panel's), so a save in Blender is drawn again within a few seconds. The engine decides what is redone.
- The panel shows "Edited by hand in Blender: its parameters no longer change the drawing" when the shot's `Drawing` is `edited_by_hand`; the board's card says "edited by hand".

**Done when:** tests off screen (the start of Blender stubbed: its command; a scene file touched → queued first; the hand-edited line from a `Drawing`); checked on Windows: open, change, save, drawn again.

## Done (2026-12-22)

- `storyboarder/handwork.py`; the panel's Open in Blender; `MainWindow.open_in_blender`, `after_drawing` (the scene counts as seen after a drawing, and whether it is edited by hand), the scenes looked at in `check_live`; the board's "✋ edited by hand".
- Real check on Windows (neutral film, real Blender): after the board was drawn, Blender (in the background, as Rafael would by hand) moved ANA and saved; the window noticed it in 0.1 s and drew it again in 2.9 s, the panel and the board saying "edited by hand". Picture `G:\mocap-studio-downloads\review\2026-12-22\storyboarder_panel\editado_a_mao.png`. Blender's own window opened from the button is for Rafael's gate.
- Tests: `tests/test_a_mao.py` (7). Linux 140 passed; Windows 139 passed, 1 skipped.
