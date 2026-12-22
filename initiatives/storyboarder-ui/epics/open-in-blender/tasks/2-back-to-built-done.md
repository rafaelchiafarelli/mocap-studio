# 2 — Back to the built scene

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** 1

**Out:** on the panel of a shot edited by hand, **Rebuild from the parameters…**: asked first (the hand-made scene is kept); the `.blend` renamed `<shot>.a-mao-<yyyymmdd-hhmmss>.blend` in the same folder, the shot queued first and built again. Nothing is deleted. A scene open in Blender cannot be renamed on Windows: that is said, and nothing changes.

**Done when:** tests off screen: the file kept under its new name, the shot queued, a refused rename said; checked on Windows.

## Done (2026-12-22)

- `handwork.keep_aside`; the panel's Rebuild from the parameters…; `MainWindow.rebuild_shot` (asks, keeps aside, queues first).
- Real check on Windows: a scene edited by hand (Blender in the background) was marked so; Rebuild kept it as `1_S1.a-mao-20261222-125632.blend` and built the shot again in 5.0 s, no longer marked edited by hand.
- Tests: 4 more in `tests/test_a_mao.py`. Linux 144 passed; Windows 143 passed, 1 skipped.
