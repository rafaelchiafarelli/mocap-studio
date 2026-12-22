# 2 — The Output tab

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** 1

**Out:** the Output tab (`storyboarder/outputtab.py`): shots a page (2 / 4 / 6), a new page for each scene (on / off), the pages shown below as they will print (scrolling, drawn with `output.paint`), **Save PDF…** (a save dialog, `<film>-storyboard.pdf` proposed in the film's folder, the last folder remembered); the pages are drawn again when the board changes (a drawing done, a shot changed). The options are kept in the settings.

**Done when:** tests off screen (the options change the pages; Save PDF with the dialog stubbed writes the file); checked on Windows with a neutral film, the PDF opened.

## Done (2026-12-22)

- `storyboarder/outputtab.py`; the window gives it the film and shots wherever the board is shown again, and each drawing done.
- Real check on Windows (neutral film drawn with Blender, pt-BR): PDFs at 6 a page (scenes running on, 1 page) and 4 a page (a page per scene, 2 pages) in `G:\mocap-studio-downloads\review\2026-12-22\storyboarder_output\`, with their first pages as PNG. A drawing narrower than its column now sits on the left, as its text (it was centred).
- Seen there, for the engine (not this epic): the neutral film's medium and close-up shots draw alike, both framing ANA and the LANTERNA whole.
- Tests: `tests/test_aba_saida.py` (4). Linux 160 passed; Windows 159 passed, 1 skipped.
