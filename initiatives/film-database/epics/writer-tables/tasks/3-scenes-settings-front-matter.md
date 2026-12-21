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
