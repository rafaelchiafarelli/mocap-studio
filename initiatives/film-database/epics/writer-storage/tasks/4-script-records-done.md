# 4 — Scene index, settings, front matter, ids, a new film

**Repository:** `mocap-writer` · **Needs:** 2

**Out:** the scene index as `ScriptScene`/`ScriptState` (`Table.replace`), the script settings and front matter as `FilmDocument`, ids from `db.new_id`. New film and import make `film.json` (marked, D2), `script.fountain` and the database. `bible/sync/` change sets stay files: the agents read them. A film still in files is refused, with the command that converts it.

**Done when:** the whole suite passes on the database, on Linux and Windows; `check.exe` makes, saves and reopens a film.

**Notes:**
- Done 2026-12-22 in `mocap-writer` branch `4-script-records`, merged into `tasks`.
- `Film.open` refuses a film not marked as kept in its database, naming `python -m mocap_contracts.film_convert <film> --do`; a new film writes no `ids/` and no settings files.
- The database refuses a settings or front matter document that breaks its record, so "an invalid file is a problem" became "an invalid record is never stored".
- `check.exe` (built by `windows/build.sh`) made, saved and reopened a film from its database: all checks ok. The build then stopped at `rm check.exe` (Input/output error: Windows still held the file); the installer is built in 7.
- Tests: Linux 503, Windows 502 + 1 skipped.
