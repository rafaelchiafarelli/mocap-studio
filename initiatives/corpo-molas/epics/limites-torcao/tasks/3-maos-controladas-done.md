# 3 — hands driven by a few controls

**Contract:**
- **Controls on `HM_controles`, per hand:** curl per finger (0 open to 1 fist), spread, thumb across the palm and thumb curl; each finger joint follows from them within task 2's limits (DIP from PIP). No springs, no pendulum: the hand moves only by its controls (Rafael, 2026-12-07).
- **Pose library** `maos_poses.json`: relaxed, open, fist, point, pinch, grip, each a set of control values; the relaxed hand is the default for takes without hand capture (the two-camera capture has no hands).
- **Out:** `01_rig_controles.blend` with the hand controls; a file with the library's poses on both hands, side by side, for Rafael.
- **Check:** no joint of any library pose or any control value in [0, 1] goes past its limit; the palm's side is read from the body evaluated at rest (the gotcha of the fingers bent backwards).

**Dependencies:** task 2.

**Pre-work:** none.

**Status: done (2026-12-08), awaiting Rafael's verdict with the epic.**
- **Controls:** a bone `mao.<side>` per hand in `HM_controles` (`rig_controls.py`), with seven properties: curl per finger, spread, thumb across the palm, thumb curl. Drivers turn the finger controls from them.
- **Ranges:** `limites.json`'s, counted from the straight finger. The DIP is at 2/3 of the PIP, never past 65°. The thumb bends towards the palm's middle.
- **Library:** `maos_poses.json`. The relaxed hand is the default.
- **Review file:** `maos_poses.blend` (`maos_poses.py`): both hands, one pose after another, a marker per pose. It is in the timeline, not side by side as copies of the body.
- **Checks, Cibele and Carla:** no joint past its limit in any pose, and the palm's side agrees with the body evaluated at rest. In the fist the fingertips end 6-17 mm on the palm side of the knuckles' plane, and the thumb's tip is 30-35 mm nearer the palm's middle.
- **Open:** in the fist the thumb hooks beside the index; it does not cross over the fingers. Its across-the-palm range (45°, by eye) and its axis may need Rafael's eye.
