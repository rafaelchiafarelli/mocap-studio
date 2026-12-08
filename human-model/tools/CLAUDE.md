# tools — reference checks for real people's photos and videos

**Role:** what is left of the command-line tools after the 2026-12-07 pruning (the rest, around the archived `hmcore`, is at tag `arquivo/modelo-humano-2026-12-07`).

**Entry points:** `hm.sh --ref python human-model/tools/check_reference.py FILE_OR_FOLDER`; `cut_stretches.py` in WSL with FFmpeg.

**Inputs → Outputs:** see each script's docstring.

## Files

- `cut_stretches.py`: cuts the stretches in `check_reference.py`'s table into clips with a still each, and writes `tabela.html`, a page to name the same model across clips and set each clip's direction, saved as `modelos.csv` (WSL with FFmpeg, no Docker).
- `check_reference.py`: judges photos (for the body's shape at rest) and videos (for walking motion) of a real person as reference, BOA, ACEITÁVEL or RUIM, with each check's reason in Portuguese and the views still missing; a video is split at camera cuts and wherever the whole body leaves the picture, and each stretch of 2 s or more is judged apart, the best listed with start and end (`--todos` lists all, `--csv FILE` writes all to a table); a body that jumps or changes size without a cut also ends a stretch, since models replace each other in the same shot; limits declared at the top of the file (`hm.sh --ref`, takes files, folders and Windows paths on G: or C:).
- `check_reference.py`'s front or back view comes from finding a face; it has only been run on people seen from the front. Its sharpness limits come from one recording, blurred on purpose. Its step count also counts leg movements that are not walking.

## Key facts / gotchas

- `check_reference.py`'s front or back view comes from finding a face; it has only been run on people seen from the front. Its sharpness limits come from one recording, blurred on purpose. Its step count also counts leg movements that are not walking.

## Touchpoints

`../hm.sh`, `../Dockerfile.reference`.
