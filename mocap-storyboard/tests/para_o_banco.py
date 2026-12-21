"""Test helper: a film's files into its database, as the migration will do."""
import json
from pathlib import Path

import mocap_contracts as mc
import pecas_banco
from mocap_contracts import db, film_tables

TABLES = {"BibleEntry": "bible_entries", "BibleStoryValue": "bible_story", "BibleLookValue": "bible_looks", "BibleSceneLink": "bible_links",
          "ScriptNote": "notes", "ShotMark": "shot_marks", "ShotPicture": "shot_pictures", "ScriptScene": "scenes",
          "ScriptState": "script_state", "StoryboardSettings": "storyboard_settings", "BoardPiece": "pieces", "LightState": "light_states"}


def to_database(root):
    root = Path(root)
    read = lambda kind, p: mc.from_json(kind, p.read_text(encoding="utf-8"))
    records = [r for p in root.glob("bible/*/*/item.json") for r in film_tables.split_item(read(mc.BibleItem, p))]
    records += [r for p in root.glob("annotations/annotation-*.json") for r in film_tables.split_annotation(read(mc.Annotation, p))]
    records += film_tables.split_index(read(mc.SceneIndex, root / "bible/scene-index.json"))
    pieces = root / "storyboard/pecas.json"
    if pieces.exists():
        records += pecas_banco.records(json.loads(pieces.read_text(encoding="utf-8")))
    with db.open(root / "workflow.sqlite") as d, d.group():
        for r in records:
            getattr(d, TABLES[r.DESCRIPTOR.name]).create(r)
    return root / "workflow.sqlite"
