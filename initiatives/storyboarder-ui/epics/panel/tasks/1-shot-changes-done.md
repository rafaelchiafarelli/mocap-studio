# 1 — Shot changes

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** shell

**In:** the film open (`storyboarder.film.open_film`), a shot's id.

**Out:** `storyboarder/shot.py`, no Qt:
- `FIELDS`: the fields the panel shows, each with its `ShotPicture` column, its kind (choice, number, text, link, side, subject, light state, people) and the catalog's options and unit (`mocap_contracts.annotation.fields("shot")`).
- `choices(film, sid)` → per field the values it may take for this shot: the catalog's options, the film's characters and props (bible), the set's marks and light states (its piece), each character's variations (`pieces["variacoes"]`).
- `values(film, sid)` → the shot's values now, from its `ShotPicture`.
- `change(film, sid, **new)` writes the changed fields in one group, as the storyboarder: each changed field's origin dropped; a number written as the writer writes it (text, `,` read as `.`); an empty value clears the column; a record the writer changed since it was read is read again and only the fields changed here are put on it (`StaleRecord`, up to 3 tries); a value the catalog refuses is `ValueError` with the field's name, nothing written.

**Done when:** tests on a neutral film (`filme_neutro.make(three=True)`): choices, a change of each kind, the origin dropped, a concurrent write by a second process as the writer kept, a bad value refused.

## Done (2026-12-22)

- `storyboarder/shot.py` as above. The change API takes a dict (`change(film, sid, {"framing.size": "long"})`), since field names have dots. Camera side is written as `CameraSide` and shown in lower case (`three_quarter`); the subject of a mark is `mark:<name>`.
- Both programs' writes to one picture are in one SQLite group each, so a write of the writer cannot land inside the panel's group; a stale read is still handled (tested by giving the first read the record from before the writer's save).
- Tests: `tests/test_plano_mudar.py` (14). Linux 120 passed; Windows 119 passed, 1 skipped.
