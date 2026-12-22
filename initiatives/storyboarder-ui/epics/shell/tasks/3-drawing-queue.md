# 3 — The drawing queue

**Repository:** `mocap-studio` (`mocap-storyboard/`) · **Needs:** 2

**Out:**
- `storyboard.py`: the inputs of a shot's drawing computed apart from drawing it (`inputs(shot, board)`), so `outdated(drawing, inputs)` says what is out of date without drawing; `draw` uses it.
- `storyboarder/queue.py`: one background thread owning one `Vivo` (Blender kept open); `want(shot)` queues a shot, replacing the same shot's older request still waiting; signals `drawing(shot id)`, `drawn(shot id, warnings)`, `failed(shot id, reason)`. Closing the program closes Blender. Drawing never blocks the window.
- On opening a film, the shots out of date are queued in story order.

**Done when:** tests with a stand-in Blender (as `test_vivo.py`): a newer request replaces an older one; the window stays responsive while drawing; a failure is reported and the next shot drawn; nothing is drawn twice when nothing changed.
