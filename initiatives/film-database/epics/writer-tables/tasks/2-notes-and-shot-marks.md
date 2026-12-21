# 2 — Notes and shot marks

**Repository:** `mocap-contracts`
**Needs:** two-writers/3

**In:** `Annotation`, `ShotCounters`

**Out:**
- `Annotation` as a table, without the shot's fields.
- `ShotMark`: id, scene, element, quote, occurrence, one line of intent, number in the scene.
- Shot numbers given out inside a group, so that two programs never give the same one.

**Done when:**
- Two processes creating shots in one scene get different numbers.
- An old Shot annotation splits into a mark and a picture, and joins back.

**Notes:**
- Done 2026-12-21, tasks 1-4 together, in `mocap-contracts` branch `1-4-writer-tables`: `schema/Include/film_tables.harpia`, `mocap_contracts/film_tables.py`. Each value's state, source and note are in `ShotPicture.origins`.
