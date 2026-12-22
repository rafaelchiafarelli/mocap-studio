# 2 — The Output tab

**Repository:** `mocap-studio` (`mocap-storyboard/storyboarder/`) · **Needs:** 1

**Out:** the Output tab (`storyboarder/outputtab.py`): shots a page (2 / 4 / 6), a new page for each scene (on / off), the pages shown below as they will print (scrolling, drawn with `output.paint`), **Save PDF…** (a save dialog, `<film>-storyboard.pdf` proposed in the film's folder, the last folder remembered); the pages are drawn again when the board changes (a drawing done, a shot changed). The options are kept in the settings.

**Done when:** tests off screen (the options change the pages; Save PDF with the dialog stubbed writes the file); checked on Windows with a neutral film, the PDF opened.
