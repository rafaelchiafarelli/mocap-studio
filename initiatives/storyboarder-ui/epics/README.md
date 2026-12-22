# storyboarder-ui — epics and tasks, in order

1. **fast-preview**: 1 where the time goes, 2 Blender kept open, 3 a change without rebuilding, 4 gate (all done 2026-12-22, `fast-preview/README.md`: a panel 4.4 s, a camera change 3-4 s; the panel redraws by itself)
2. **shell**: 1 pyside6, 2 open-film, 3 drawing-queue, 4 board, 5 live, 6 from-the-writer, 7 gate (all done 2026-12-22, `shell/README.md`: the board, opened from the writer, live; Rafael: "a prancha funciona")
3. **panel**: 1 shot-changes, 2 panel-view (done 2026-12-22), 3 gate (waits for Rafael; merged into `epics` before it, Rafael having asked to go on to the end of the epics) (`panel/README.md`)
4. **elements**, 5. **poses** — outlined.
6. **open-in-blender**: 1 open-and-follow, 2 back-to-built (done 2026-12-22), 3 gate (waits for Rafael; merged into `epics` before it, as panel) (`open-in-blender/README.md`)
7. **output**: 1 pages, 2 output-tab (done 2026-12-22), 3 gate (waits for Rafael; merged into `epics` before it, as panel) (`output/README.md`)

`fast-preview` decides whether the panel screen can show a change at once or needs a Draw button; `shell` and `panel` are planned from its result.
