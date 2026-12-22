# 2 — The panel

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** 1

**Out:** the Panel tab (`storyboarder/panel.py`):
- the drawing large (its PNG, scaled to the space), "drawing…" over it while the queue draws this shot, its warnings under it;
- beside it the shot's name, scene heading and passage (read only), the description, `previz.position` as typed (read only);
- the controls of `shot.FIELDS` grouped Framing / Camera / Light / Who: choice lists, a number box with its unit, check lists for characters and props, a variation list per character in the frame;
- a change is written at once (`shot.change`); the shot is read again and queued first (`DrawQueue.want(shot, first=True)`), so the panel's shot is drawn before the rest of the board; quick changes in a row are drawn once (the queue already keeps only the newest of a shot);
- previous / next shot in board order (Page Up / Page Down); a double click on a board card opens it here; the live timer (shell/5) refreshes the controls when the writer changes this shot, never the control being edited;
- every text in English, translated in `storyboarder.po`.

**Done when:** tests off screen: the controls show a shot's values, a change writes and queues it first, previous/next, a writer change shown; checked by hand on Windows on a neutral film.

## Done (2026-12-22)

- `storyboarder/panel.py`; the window writes, reads again and queues first (`edit_shot`); `DrawQueue.want(shot, first=True)`.
- An empty field shows what the drawing uses ("— in use: eye level", a placeholder "in use: 35" in a number box), from the engine's resolved shot.
- Camera sides shown as "three quarter"; the catalog's own words (sizes, angles, movements) stay in English, as in the writer.
- Real check on Windows with Blender (neutral film, pt-BR): the board drew in 10.1 s; a size and side change was queued first and drawn again in 2.5 s; picture `G:\mocap-studio-downloads\review\2026-12-22\storyboarder_panel\painel_neutro.png`.
- Tests: `tests/test_painel.py` (13). Linux 133 passed; Windows 132 passed, 1 skipped.
