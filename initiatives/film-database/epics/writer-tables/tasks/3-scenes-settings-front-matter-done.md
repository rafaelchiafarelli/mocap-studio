# 3 — Scenes, settings and front matter

**Repository:** `mocap-contracts`
**Needs:** two-writers/3

**In:** `SceneIndex`, `ScriptSettings`, `FrontMatter`, `Film`

**Out:**
- One row per scene. Settings and front matter as one record each.
- Which of `film.json` stays a file: it is how a folder is recognized as a film.

**Done when:**
- The fixtures come back equal.
- Re-reading a script changes only the rows of the scenes that changed.

**Notes:**
- The script's text is not in the database: it stays `script.fountain`. The scene's row carries its hash.
- Done 2026-12-21, tasks 1-4 together, in `mocap-contracts` branch `1-4-writer-tables`: `schema/Include/film_tables.harpia`, `mocap_contracts/film_tables.py`. The settings and the front matter are kept whole, as JSON text: their lists are too deep for Harpia's tables (handover in the `harpia` repository). `film.json` stays a file. The change sets of `bible/sync/` stay files too: only the parked agents read them.
