"""A Blender kept open: runs the engine's Blender scripts one request after another
(storyboarder-ui fast-preview/2).

blender -b --factory-startup --python blender_vivo.py

Reads one JSON request per line on stdin and answers each with one line on
stdout starting with ANSWER (Blender prints other lines of its own there):

  {"script": "monta_quadro.py", "args": [shot.json, storyboard folder, out.blend]}
  {"script": "traco_blender.py", "blend": panel.blend, "args": [out folder]}
  -> ANSWER {"ok": true} | ANSWER {"ok": false, "error": "..."}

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


def answer(**reply):
    sys.stdout.write(ANSWER + json.dumps(reply) + "\n")
    sys.stdout.flush()


def run(request):
    if request.get("blend"):
        bpy.ops.wm.open_mainfile(filepath=request["blend"], load_ui=False)
    sys.argv = [sys.argv[0], "--", *request["args"]]
    try:
        runpy.run_path(os.path.join(HERE, request["script"]), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            raise RuntimeError(f"{request['script']} exited with {e.code}") from None


def main():
    answer(ok=True, ready=True)
    for line in sys.stdin:
        if not line.strip():
            break
        try:
            run(json.loads(line))
            answer(ok=True)
        except Exception:
            answer(ok=False, error="".join(traceback.format_exc().splitlines(True)[-12:]))


main()
