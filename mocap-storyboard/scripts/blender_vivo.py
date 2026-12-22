"""A Blender kept open: runs the engine's Blender scripts one request after another
(storyboarder-ui fast-preview/2).

blender -b --factory-startup --python blender_vivo.py

Reads one JSON request per line on stdin and answers each with one line on
stdout starting with ANSWER (Blender prints other lines of its own there):

  {"script": "monta_quadro.py", "args": [shot.json, storyboard folder, out.blend]}
  {"script": "traco_blender.py", "blend": panel.blend, "args": [out folder]}
  -> ANSWER {"ok": true, "kept": false} | ANSWER {"ok": false, "error": "..."}

"kept": the scene monta_quadro.py had just saved was still open and used
as it is, instead of reading the .blend again (fast-preview/3).

Each script runs as it runs alone (`blender -b [blend] --python <script> -- args`):
a request with "blend" opens that file first; monta_quadro.py starts from an
empty scene by itself. An empty line or the end of stdin closes Blender.
"""
import json
import os
import runpy
import sys
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ANSWER = "\x1eANSWER "
SAVED = None  # stamp() of the file monta_quadro.py last saved, while that scene is still open


def answer(**reply):
    sys.stdout.write(ANSWER + json.dumps(reply) + "\n")
    sys.stdout.flush()


def run(request):
    """Runs one request; True if the scene already open was used instead of reading blend."""
    global SAVED
    blend, kept = request.get("blend"), False
    os.environ.pop("TRACO_FONTE", None)
    if blend:
        # the scene monta_quadro.py just saved is still here, unchanged, maybe
        # under the name the engine then gave the file: not read again
        # (fast-preview/3); traco_blender.py is told the file's name
        kept = bool(SAVED and not bpy.data.is_dirty and SAVED == stamp(blend))
        if not kept:
            bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
        os.environ["TRACO_FONTE"] = os.path.basename(blend)
    SAVED = None
    sys.argv = [sys.argv[0], "--", *request["args"]]
    try:
        runpy.run_path(os.path.join(HERE, request["script"]), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            raise RuntimeError(f"{request['script']} exited with {e.code}") from None
    if request["script"] == "monta_quadro.py" and bpy.data.filepath and not bpy.data.is_dirty:
        SAVED = stamp(bpy.data.filepath)
    return kept


def stamp(path):
    """A file's size and time: kept by the rename the engine does after building."""
    try:
        s = os.stat(path)
    except OSError:
        return None
    return s.st_size, s.st_mtime_ns


def main():
    answer(ok=True, ready=True)
    for line in sys.stdin:
        if not line.strip():
            break
        try:
            answer(ok=True, kept=run(json.loads(line)))
        except Exception:
            answer(ok=False, error="".join(traceback.format_exc().splitlines(True)[-12:]))


main()
