# 4 — The engine reads the database

**Repository:** `mocap-storyboard`
**Needs:** tasks 1-3; writer-tables 1-3

**In:** `planos.py`, `storyboard.py`, the tables

**Out:**
- `planos.py` resolves shots from the database, `storyboard.py` records drawings in it.
- The engine runs on native Windows Python, with pinned libraries; the exception to Docker written in `DEPENDENCIES.md`.

**Done when:**
- The same shots, from files and from the database, give the same resolved shots.
- The existing reader tests pass on both.

**Notes:**
- Needed because the proof showed that WSL and Windows can't share the file. The exception to Docker is approved and written.
- `Drawing.inputs`: the resolved shot, each piece file and the engine's own scripts, each with its hash.
- Done 2026-12-21. Whole numbers and floats count as the same value in `Drawing.inputs`, so moving a film to the database redraws nothing. The pictures themselves can't be compared by hash: the same scene drawn twice differed in about 2% of the pixels.
- The engine has the film's new tables only in `mocap-contracts` branch `epics` (not released), so `MOCAP_CONTRACTS` must name that checkout.
