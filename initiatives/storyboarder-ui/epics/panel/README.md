# panel — the parameters and the drawing

**Goal:** one shot on the Panel tab: its drawing large, its passage of the script beside it (read only), its warnings, and every parameter the engine draws from, each one changed here and drawn again by itself (Rafael's decision of 2026-12-22: a "drawing…" mark, no Draw button).

**Repository:** `mocap-studio`, `mocap-storyboard/`. **Needs:** `shell` (done).

**What is shown** (the storyboarder-ui rule: a control that changes nothing in the drawing is not shown). From the engine (`scripts/planos.py`, `shots`), the shot fields it reads:
- framing: size, angle, dutch tilt (with angle dutch), POV and of whom, the characters (`people`) with each one's variation, the props;
- camera: side, subject (a character, a prop or a mark of the set), lens focal length, aspect ratio, movement;
- light: the set's light state for this shot, high-key or low-key.

Not shown: grouping, composition, the other lens, movement, timing and lighting fields, previz sensor and path, references (the engine ignores them; the writer keeps editing them). Pose and emotion are `poses`. Position as typed (`previz.position`) is shown read only: side and subject are what the storyboarder sets.

**Where a value lives:** every one of these is a column of the shot's `ShotPicture` (`mocap-contracts` `storyboard.harpia`), which both programs write. A value changed here drops its `ShotFieldOrigin` (it is the creator's now, as when typed in the writer). The writer merges a picture it saves with what the storyboarder changed and asks when both changed one value (film-database writer-storage/6).

## Tasks, in order

1. **shot-changes**: no screen: what the panel needs from the database. The choices of each control for one shot; a change of some fields written in one group as the storyboarder, merged onto a record the writer changed meanwhile.
2. **panel-view**: the Panel tab: drawing, passage, warnings, the controls; a change written and drawn again first in the queue, "drawing…" while it is; previous / next shot; opened by a double click on the board.
3. **gate**: Rafael changes a shot of Yara in the panel (size, angle, side, lens, who is in it) and sees each change drawn by itself.
