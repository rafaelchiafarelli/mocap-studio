# open-in-blender — by-hand editing and its way back

**Goal:** when the parameters are not enough, Rafael opens a shot's scene in Blender, changes it by hand (moves a figure, the camera, adds an object) and saves; the panel draws it again from what he saved. And a way back to the scene built from the parameters, without losing the hand-made one.

**Repository:** `mocap-studio`, `mocap-storyboard/`. **Needs:** `panel` (done but its gate).

**Already in the engine** (`scripts/storyboard.py`, `draw`): a `.blend` whose hash is not the one it built is never rebuilt, only drawn again, with the warning "o .blend foi editado à mão" and `Drawing.edited_by_hand` on.

**Proposed here (say if not):** the way back never deletes: the hand-made scene is renamed `<shot>.a-mao-<yyyymmdd-hhmmss>.blend` beside it, then the scene is built again from the parameters.

## Tasks, in order

1. **open-and-follow**: Open in Blender on the panel (Blender's own window on the shot's scene, not waited for); every save Rafael makes there is drawn again by itself; the panel and the board say when a shot is edited by hand, and that its parameters no longer change it.
2. **back-to-built**: Rebuild from the parameters on the panel, asked first: the hand-made scene kept beside under a new name, the shot built and drawn again.
3. **gate**: Rafael, on Yara, opens a shot in Blender, moves something, saves and sees it drawn; then rebuilds it from the parameters.
