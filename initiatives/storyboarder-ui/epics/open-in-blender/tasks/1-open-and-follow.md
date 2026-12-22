# 1 — Open and follow

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** panel

**Out:**
- Panel: an **Open in Blender** button: `storyboard.BLENDER` started on `<film>/storyboard/cenas/<shot>.blend` (its own window, not `-b`), without waiting; a shot not built yet is said ("not drawn yet: wait for its drawing").
- Every live tick (shell/5) the scenes of the film's shots are looked at by size and time; one that changed since the last look is queued (first when it is the panel's), so a save in Blender is drawn again within a few seconds. The engine decides what is redone.
- The panel shows "Edited by hand in Blender: its parameters no longer change the drawing" when the shot's `Drawing` is `edited_by_hand`; the board's card says "edited by hand".

**Done when:** tests off screen (the start of Blender stubbed: its command; a scene file touched → queued first; the hand-edited line from a `Drawing`); checked on Windows: open, change, save, drawn again.
