"""The storyboard's own files into the film's database, once (film-migration converter/2).

python migrar.py <film root> [--fazer]

storyboard/pecas.json goes to the pieces, light states and settings,
storyboard/estado.json to the drawings; each only into tables still empty,
never over what the storyboarder has there. Then the files are renamed
*.migrado: the engine reads the database. Without --fazer, only says what it
would do. The film's writer files must be in the database first
(python -m mocap_contracts.film_convert <film> --do). Runs where the film's
disk is: on Windows for a film on G:.
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parents[1] / "mocap-contracts"))
sys.path[:0] = [str(HERE), str(CONTRACTS), str(CONTRACTS / "gen" / "python")]
import mocap_contracts as mc  # noqa: E402
from mocap_contracts import db, film_tables  # noqa: E402
from mocap_contracts import film as cf  # noqa: E402

import pecas_banco  # noqa: E402

DONE = ".migrado"


class Recusa(Exception):
    """Nothing was written, and why."""


def database_of(root):
    found = mc.from_json(mc.Film, (root / cf.FILM_FILE).read_text(encoding="utf-8"))
    path = next((p.path for p in found.parts if p.name == cf.WORKFLOW_PART), cf.WORKFLOW_FILE)
    return root / path


def what(root):
    """[(table attribute, records, the file they come from)] to write, and the database."""
    board, path = root / "storyboard", database_of(root)
    if not path.exists():
        raise Recusa("o filme ainda não tem banco: converta antes os arquivos do writer")
    with db.snapshot(path) as d:
        if not d.script_state.read(film_tables.SCRIPT):
            raise Recusa("o banco ainda não tem o roteiro: converta antes os arquivos do writer")
        out = []
        pieces = board / "pecas.json"
        if pieces.exists():
            if d.pieces.list() or d.light_states.list() or d.storyboard_settings.list():
                raise Recusa("o banco já tem peças do storyboard: pecas.json não foi trazido, para não apagar nada")
            found = pecas_banco.records(json.loads(pieces.read_text(encoding="utf-8")))
            for table, kind in (("storyboard_settings", mc.StoryboardSettings), ("pieces", mc.BoardPiece), ("light_states", mc.LightState)):
                out.append((table, [r for r in found if isinstance(r, kind)], pieces))
        state = board / "estado.json"
        if state.exists():
            if d.drawings.list():
                raise Recusa("o banco já tem desenhos registrados: estado.json não foi trazido")
            found = json.loads(state.read_text(encoding="utf-8"))
            out.append(("drawings", [mc.from_json(mc.Drawing, json.dumps(v)) for v in found.values()], state))
    return out, path


def migrate(root, do=True):
    """What was (or, with do=False, would be) brought: [(table, count)]."""
    root = Path(root)
    found, path = what(root)
    if do and found:
        with db.open(path, program="storyboarder") as d, d.group():
            for table, rows, _ in found:
                for r in rows:
                    getattr(d, table).create(r)
        for f in {f for _, _, f in found}:
            f.replace(f.with_name(f.name + DONE))
    return [(table, len(rows)) for table, rows, _ in found]


def main():
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Traz pecas.json e estado.json para o banco do filme, uma vez")
    a.add_argument("filme")
    a.add_argument("--fazer", action="store_true")
    a = a.parse_args()
    try:
        done = migrate(a.filme, a.fazer)
    except (Recusa, mc.ContractError, db.WrongSystem, db.DatabaseBusy, ValueError) as e:
        print("Nada foi gravado:", e)
        return 2
    if not done:
        print("Nada a trazer: não há pecas.json nem estado.json.")
    for table, n in done:
        print(f"{table}: {n} {'trazidos' if a.fazer else 'a trazer'}")
    if done and not a.fazer:
        print("Rode de novo com --fazer para gravar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
