# 2 — Elements and pieces

**Repository:** `mocap-contracts`
**Needs:** two-writers/3

**In:** a film's `storyboard/pecas.json`

**Out:**
- Tables for: the piece of each bible item (file, place, height, colour, variation), attachments (a hat on a head), the marks of a set, its light states and lamps, which scenes start in which state, the film's defaults.

**Done when:**
- A neutral `pecas.json` converts to the tables and back with nothing lost.

**Notes:**
- Done 2026-12-21: tables `BoardPiece`, `LightState`, `StoryboardSettings`; conversion in `mocap-storyboard/scripts/pecas_banco.py`, tried on the real film's file too (reading only).
- One set piece may serve several bible sets: today they are matched by the location's name.
