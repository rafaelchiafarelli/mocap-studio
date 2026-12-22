# 3 — Drawings and whether they are up to date

**Repository:** `mocap-contracts`
**Needs:** task 1

**In:** `storyboard/estado.json`

**Out:**
- `Drawing`: shot, files made, what it was made from (hash of the shot's record, piece hashes, engine version), warnings, whether the `.blend` was edited by hand.

**Done when:**
- Changing a shot, a piece or the text marks exactly the drawings that depend on it.

**Notes:**
- Done 2026-12-21: table `Drawing` and `mocap_contracts.storyboard.outdated`, which names what changed. The engine fills `inputs` in task 4, where this is seen on real drawings.
