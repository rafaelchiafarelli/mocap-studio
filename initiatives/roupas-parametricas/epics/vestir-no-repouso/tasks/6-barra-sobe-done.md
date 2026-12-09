# 6 — the short inside leg: the hem rises (`barra_sobe`), the default

**Status: done (2026-12-08), awaiting Rafael's look.** The dressed shorts for review come with the run's final file (task 7 changes the same dressing).

**Why:** Rafael (2026-12-08): when the pattern's inside leg is shorter than the body asks for a level hem (Carla's GG: 8.7 cm against 13.7), the crotch should not hang lower. The crotch should sit on the body and the hem rise toward the inseam. His choice: "barra_sobe padrão".

**Contract:**
- `fichas_ard.json` `shorts_ARD031.vestir.entreperna_curta: "barra_sobe"` (the default; `"gancho_solto"` stays as the other way).
- `vestir_shorts_repouso.py --entreperna gancho_solto|barra_sobe` overrides it, to compare.
- `costura_shorts.centro_preso(desde_cintura, Lc, Ll, modo)` says where each centre seam's samples are held on its centre line:
  - `gancho_solto`: by arc length; the samples past the crotch point are loose.
  - `barra_sobe`: the whole seam on the whole line. A seam longer than its line is eased in evenly, so its crotch end sits on the crotch point. Nothing holds the hem: the short inseam pulls it up.
- The record's `costuras_do_centro` gains `franzida_cm` (eased in) beside `solta_cm` (loose).
- **Test:** `test_costura_shorts.py::test_barra_sobe_prende_a_costura_inteira_e_gancho_solto_deixa_a_sobra`.

**Results** (sheet v6, 8 mm, the start and rounds of task 2). Hem height above the floor, side → inseam:

| | `gancho_solto` | `barra_sobe` |
|---|---|---|
| Carla, hem L | 81.5 → 82.8 | 81.1 → 83.6 (rises 2.5 cm) |
| Carla, hem R | 83.3 → 81.6 | 80.5 → 82.7 (rises 2.1 cm) |
| Carla, back max stretch | 55–56 % | 10–19 % |
| Cibele, hem L/R | +1.0 / +0.9 | −0.2 / +0.2 (level) |
| Cibele, back max stretch | 54–61 % | 57–64 % |

- **Carla:** her centre seams are 4.5 (front) and 4.6 cm (back) longer than her body's lines. With `barra_sobe` that length is eased in, about 16 % of the front seam and 13 % of the back. The crotch sits on the body and the hem rises toward the inseam on both legs. Her back's stretch peaks fall from about 55 % to under 20 %: the loose crotch was pulling the backs down.
- **Cibele:** her inside leg nearly suffices (7.2 against 7.9 cm). Only her back seam eases in (1.7 cm), and the hem comes out level. Her back hem peaks stay (task 7).
- No point inside the skin in any of the four runs; the closest is 3.1 mm (Cibele).

**Found:** the eased-in seams are a gather the pattern doesn't have. On Carla, 4.5 cm on a 24 cm line could show as fullness under the front waist. This is the dressing's choice for a crotch too long for her, not a pattern change (Rafael: fix the dressing, never the pattern).
