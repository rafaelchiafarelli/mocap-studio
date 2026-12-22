# 7 — Yara and TicTac change over

**Repository:** `mocap-writer` · **Needs:** 1-6

**Out:** for each film, with Rafael: a backup zip checked file by file, a last conversion, the mark in `film.json` (D2), the writer's JSON files moved to `arquivos-antes-do-banco/<date>/` (D3); the new writer installed; `storyboard.bat` stops converting a marked film.

**Done when:** both films open in the new writer with everything they had, and the storyboard draws from them.

**Notes:**
- Done 2026-12-22, per film, in this order: a zip of the film without `backups/`, checked file by file (`G:\mocap-studio-downloads\review\2026-12-22\yara_antes_da_troca.zip`, 47 files; `tictac_antes_da_troca.zip`, 109 files); a last conversion (nothing to change, the export gave back every file); `film.json` marked `FILM_STORAGE_DATABASE`; then the files the converter had read moved, each checked, to `<film>\arquivos-antes-do-banco\2026-12-22\` (Yara 23, TicTac 14: `item.json`s, `scene-index.json`, annotations and `shot-counters.json`, `ids/w.json`, `history/*.jsonl`, `settings/*.json`). `bible/sync/` stays: the agents' change sets and `last-sync.json` are still files.
- The new writer's code opens both with no problem (Yara 16 items, settings; TicTac 8 items, settings, front matter). The writer installed until now (2026.12.20, contracts v0.8.0) refuses a marked `film.json` (unknown field), so it cannot write files into them.
- `storyboard.bat` converts nothing any more (`fixes/000115`); engine reinstalled; it drew Yara's shot from the database. TicTac has no shots marked.
- `mocap-writer` `windows/build.sh` retries removing `check.exe` while Windows holds it; the chain merged up to its `dev` (0b775d6f). Installer `G:\mocap-studio-downloads\apps\mocap-writer\2026.12.22\mocap-writer-setup-2026.12.22.exe` (both suites and every `check.exe` check passed). Rafael installs it.
- Not pushed.
