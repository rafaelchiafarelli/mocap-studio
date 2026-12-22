# 1 — Pages

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** shell

**Out:** `storyboarder/output.py`:
- `layout(shots, per_page=6, scene_pages=True)` → pages, each a list of slots `(shot, row, column)` plus the scene headings that start on it; pure, no Qt.
- `paint(painter, rect, film, page, number, total, board_dir, options)` draws one page: the scene heading, each shot's drawing kept in its proportion, its name, camera line (as the board's) and passage (cut to three lines), the foot.
- `pdf(path, film, shots, board_dir, options)` writes the PDF with `QPdfWriter` (A4 landscape, 300 dpi); written whole or not at all (a temporary name, then renamed).

**Done when:** tests: the layout for 1, 6, 7 and 13 shots in 2 and 3 scenes, with and without a page per scene, and 2/4/6 a page; a PDF of the neutral film written off screen, with as many pages as the layout says.

## Done (2026-12-22)

- `storyboarder/output.py` as above. Sizes are fractions of the page's height, so the same `paint` serves the PDF (300 dpi) and the tab's preview.
- Tests: `tests/test_saida.py` (12). Linux 156 passed; Windows 155 passed, 1 skipped. The PDF with real drawings is checked in task 2.
