# 1 — the hip line, measured on the body

**Rule (Rafael, 2026-12-07):** the hip line is configurable per garment. By default it lies halfway between two horizontal sections of the body: the abdomen through the navel and the fullest part of the glutes.

**Contract:**
- **In:** an MPFB body `.blend` (object with the "Hide helpers" modifier, rest pose, shape keys mixed as `medir_linha_cos.py` does).
- **The navel, in `fita_extra.py` (no bpy):** the skin is cut by the sagittal plane 2 mm off the body's midline. (MPFB's midline vertices sit exactly on x = 0, and an edge cut misses them.) The cut's front half gives a profile y(z) every 2 mm, from the glute level to 10 cm over the waist. The navel is that profile's deepest pit: a point whose skin, within 3 cm above and below, is further forward on both sides. Its depth is reported, and a body with no pit deeper than 1 mm is an error, never a guess.
- **The glutes:** the tape's existing `hip` level (`hm_editor/tape.py` `landmarks`, "the fullest seat").
- **The hip line:** by default (`"regra": "meio_umbigo_gluteos"`), halfway between the navel and glute levels. A garment can instead declare `"abaixo_da_cintura_cm": X`. Declared per garment in `fichas_ard.json` (`shorts_ARD031.linha_do_quadril`).
- **Out:** a measuring script (`medir_quadril.py`, Blender) writes JSON. For the waist, the navel, the glutes and the hip line it gives height from the floor, cm under the waist and girth, plus the navel's depth and the profile. It also writes a `.blend` with the three sections as curves on the body, so Rafael can check them by eye (no render), with its `abrir_*.bat`. Both go to `review\<date>\roupas-parametricas\linha_do_quadril\`.
- **Test (plain Python, in `hm.sh pytest`):** the pit finder on synthetic profiles: one pit found at its height; a belly sloping back with no pit is refused; a pit near the window's end is still found.

**Probe (2026-12-07, before planning; `review\2026-12-07\roupas-parametricas\sondagem_linha_quadril\`, not committed):**

| | Cibele | Carla |
|---|---|---|
| navel, under the waist | 5.4 cm (pit 3.4 mm), girth 69.8 | 1.6 cm (pit 4.0 mm), girth 70.8 |
| glutes, under the waist | 20.0 cm, girth 90.9 | 18.0 cm, girth 116.5 |
| hip line, under the waist | 12.7 cm, girth 80.8 | 9.8 cm, girth 100.6 |

The probe's first criterion (the pit against the lower of its two sides) took the belly sloping back to the pubis as the navel (16 cm under Cibele's waist). Hence the both-sides rule above.

**Dependencies:** `hm_editor/tape.py`, `fita_extra.py`; the portable Blender on G:.

**Pre-work:** none.
