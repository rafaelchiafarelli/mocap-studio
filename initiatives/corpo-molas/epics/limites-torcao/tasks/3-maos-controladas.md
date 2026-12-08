# 3 — hands driven by a few controls

**Contract:**
- **Controls on `HM_controles`, per hand:** curl per finger (0 open to 1 fist), spread, thumb across the palm and thumb curl; each finger joint follows from them within task 2's limits (DIP from PIP). No springs, no pendulum: the hand moves only by its controls (Rafael, 2026-12-07).
- **Pose library** `maos_poses.json`: relaxed, open, fist, point, pinch, grip, each a set of control values; the relaxed hand is the default for takes without hand capture (the two-camera capture has no hands).
- **Out:** `01_rig_controles.blend` with the hand controls; a file with the library's poses on both hands, side by side, for Rafael.
- **Check:** no joint of any library pose or any control value in [0, 1] goes past its limit; the palm's side is read from the body evaluated at rest (the gotcha of the fingers bent backwards).

**Dependencies:** task 2.

**Pre-work:** none.
