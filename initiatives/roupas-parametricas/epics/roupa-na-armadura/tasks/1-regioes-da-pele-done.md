# 1 — the skin regions, bound at rest

**Status: done (2026-12-08), awaiting Rafael's look.** Review: `review\2026-12-09\corpo_molas_e_roupas\corpo_molas_e_roupas_tudo.blend`, scene `shorts_repouso`, column `regioes_da_pele`.

**Why:** Rafael (2026-12-08, item 4 of the night's run): where two skins meet (the crotch, between the thighs), the nearest skin in a frame can be the wrong one. Every garment point is bound once, at rest, to the region it lies on (epic part 4).

**Contract:**
- `exportar_pele_quadros.py` (Blender) gives, per skin vertex, its weight in `tronco` (spine to spine.003, pelvis and its helpers), `coxa_E`, `coxa_D` (thigh and twist bone), plus the skin per frame and the carrier bones (task 2).
- `regioes_da_pele.py`:
  - `regiao_da_pele`: a skin vertex's region is the one it is weighted most to, past 0.05.
  - `triangulos_da_regiao`: a region's skin is every triangle with a corner past 0.05, so borders are in both.
  - `regioes_do_pano`: a garment point takes its nearest regioned skin vertex's region, never the other side's thigh for a point on one-sided pieces only; the band is trunk.
- **Test:** `test_regioes_da_pele.py`.

**Found:** the MPFB body has 13 380 vertices; each thigh has ~360 weighted past 0.05. The trunk had to leave out spine.004-006 (neck and head).

**Results** (`1_barra_sobe_espalhada`), points per region (distinct points, the band included; the dance and walk bodies give the same):

| | trunk | left thigh | right thigh |
|---|---|---|---|
| Cibele | 2342 | 691 | 703 |
| Carla | 3217 | 1151 | 1164 |

Each piece's top is trunk and its leg is its side's thigh; no point is on the other side's thigh.
