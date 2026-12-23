# output — the board as pages and PDF

**Goal:** the storyboard on paper or in a PDF to send: every shot in board order with its drawing, name, camera and passage, grouped by scene.

**Repository:** `mocap-studio`, `mocap-storyboard/`. **Needs:** `shell` (the board and its drawings).

**Proposed here (say if not):** A4 landscape; 6 shots a page (3 × 2), or 4 or 2, chosen on the Output tab; a scene starts on a new page, with its heading on top (optional: the scenes run on); under each drawing its name, size · angle · movement · lens, and the passage; at the foot of each page the film's name, the date and "page n of m". The PDF is drawn by Qt (`QPdfWriter`), already in PySide6: no new dependency. A shot not drawn yet prints as an empty frame that says so.

## Tasks, in order

1. **pages**: the layout and the PDF, no screen: shots → pages (`layout(shots, per_page, scene_pages)`), each page drawn with a `QPainter`; `pdf(path, film, shots, options)`.
2. **output-tab**: the Output tab: the options, the pages shown as they will print, Save PDF… (a file dialog, the film's name proposed); the pages follow the board as it changes.
3. **gate**: Rafael saves Yara's storyboard as a PDF and says whether it is what he wants to send.
