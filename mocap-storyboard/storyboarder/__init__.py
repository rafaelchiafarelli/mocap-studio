"""The storyboarder: the storyboard as a program (storyboarder-ui).

python -m storyboarder [<film root>] [--cena <n>]

A PySide6 window over the film's database and the engine in ../scripts/
(planos.py, storyboard.py), which stays the one place that reads shots and
draws them.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
CONTRACTS = Path(os.environ.get("MOCAP_CONTRACTS", HERE.parents[1] / "mocap-contracts"))
for p in (str(SCRIPTS), str(CONTRACTS), str(CONTRACTS / "gen" / "python")):
    if p not in sys.path:
        sys.path.insert(0, p)
