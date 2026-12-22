"""A shot's scene edited by hand in Blender (storyboarder-ui open-in-blender). No Qt.

The engine never rebuilds a scene it did not build last (storyboard.draw): a
save is only drawn again. Here: starting Blender on the scene and noticing a
save.
"""
import subprocess
from pathlib import Path

import mocap_contracts as mc
import storyboard as engine


def scene_file(board_dir, shot):
    return Path(board_dir) / "cenas" / f"{shot['arquivo']}.blend"


def command(path):
    return [engine.BLENDER, str(path)]


def start_blender(path):
    """Blender's own window on the scene, not waited for."""
    subprocess.Popen(command(path), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True)


def by_hand(state, sid):
    """Whether the shot's drawing says its scene was edited by hand."""
    d = state.read(sid)
    return d is not None and d.edited_by_hand == mc.Flag.Value("FLAG_ON")


def stamp(path):
    try:
        s = path.stat()
    except OSError:
        return None
    return (s.st_size, s.st_mtime_ns)


class Watcher:
    """The scenes' files as last seen: changed() gives the shots whose scene
    changed since (a save in Blender). The first look only records."""

    def __init__(self):
        self.seen = {}

    def note(self, board_dir, shot):
        """The scene as it is now counts as seen (after the queue drew it)."""
        self.seen[shot["id"]] = stamp(scene_file(board_dir, shot))

    def changed(self, board_dir, shots):
        out = []
        for s in shots:
            now = stamp(scene_file(board_dir, s))
            if s["id"] in self.seen and now != self.seen[s["id"]] and now is not None:
                out.append(s["id"])
            self.seen[s["id"]] = now
        return out

