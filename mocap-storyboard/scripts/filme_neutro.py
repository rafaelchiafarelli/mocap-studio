"""A neutral film to measure and try the engine on (storyboarder-ui fast-preview/1).

python filme_neutro.py <empty folder>

One scene, one shot of a character with a prop, in the film's database: made
as the old writer's files, then converted, as the tests do, and marked as kept
in its database (film.json storage), as the writer's films are. Nothing of any
real film. The character has no piece (a mannequin), the prop none (a box).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parents[1] / "mocap-contracts"))
sys.path[:0] = [str(HERE), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
import mocap_contracts as mc  # noqa: E402
from mocap_contracts import annotation as ca  # noqa: E402
from mocap_contracts import film_convert  # noqa: E402

import migrar  # noqa: E402

SCRIPT = """INT. OFICINA #1#

Ana entra com a lanterna na mão.
"""


def make(root):
    root = Path(root)
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"{root} is not empty")

    def write(rel, text):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    f = mc.Film(format_version=1)
    f.origin.program, f.origin.version = "filme_neutro", "1"
    f.spaces.add(code="w", owner="writer")
    for name, path in (("script", "script.fountain"), ("bible", "bible/"), ("annotations", "annotations/")):
        f.parts.add(name=name, path=path, owner="writer")
    write("film.json", mc.to_json(f))
    write("script.fountain", SCRIPT)
    for folder, rid, name in (("characters", "character-w-1", "ANA"), ("props", "prop-w-1", "LANTERNA")):
        write(f"bible/{folder}/{name.lower()}/item.json", mc.to_json(mc.BibleItem(id=rid, name=name)))
    index = mc.SceneIndex(script_hash="0" * 64)
    index.scenes.add(scene="1", order=1, int_ext="INT.", location="OFICINA", first_page=1, last_page=1,
                     first_line=1, last_line=1, text_hash="0" * 64)
    write("bible/scene-index.json", mc.to_json(index))
    write("storyboard/pecas.json", json.dumps({"personagens": {"character-w-1": {"altura": 1.6}}}))

    a = mc.Annotation(id="annotation-w-1", kind=ca.kind_value("shot"), by="creator", shot=1)
    a.anchor.scene, a.anchor.element, a.anchor.quote, a.anchor.occurrence = "1", 1, "Ana entra", 1
    for k, v in (("framing.size", "medium"), ("framing.characters", "character-w-1"), ("framing.props", "prop-w-1")):
        fld = ca.fields("shot")[k]
        a.values.add(field=fld.name, state=1, source="creator 2026-01-01", department=fld.department, by="creator", text=v)
    write(f"annotations/{a.id}.json", mc.to_json(a))

    p = film_convert.convert(root)
    if p.problems:
        raise SystemExit(f"conversion: {p.problems}")
    migrar.migrate(root)
    # kept in its database from now on, as the writer's films are (writer-storage)
    index = mc.from_json(mc.Film, (root / "film.json").read_text(encoding="utf-8"))
    index.storage = mc.FilmStorage.Value("FILM_STORAGE_DATABASE")
    (root / "film.json").write_text(mc.to_json(index), encoding="utf-8")
    return root


if __name__ == "__main__":
    print(make(sys.argv[1]))
