# 2 — Open a film

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 1

**Out:** File → Open film… (a folder), the 8 last films, and `python -m storyboarder <film root> [--cena <n>]`. The film is read with the engine's `planos.open_film` and its database opened with `program="storyboarder"`. Refused, with the reason in words and nothing written: no `film.json`; a film not kept in its database (`film.json` storage); a database on the other system's disk (`WrongSystem`); a busy one (`DatabaseBusy`, tried again once); a newer contract. The window title and status bar name the film; the film's problems (`film.problems`) are listed in a dialog that can be opened again.

**Done when:** tests on neutral films (`filme_neutro.py`) for each case, off screen.

**Notes (2026-12-22):** `storyboarder/film.py` and `MainWindow.open_film`; `filme_neutro.py` now marks its film as kept in the database, as the writer's are. Tests: `test_abrir.py` (9); Linux 72, Windows 71 + 1 skipped.
