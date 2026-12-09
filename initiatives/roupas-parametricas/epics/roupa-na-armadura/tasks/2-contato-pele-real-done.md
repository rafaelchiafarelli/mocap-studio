# 2 — contact with the real skin, per frame

**Status: done (2026-12-09), awaiting Rafael's look.** Review: `review\2026-12-09\corpo_molas_e_roupas\corpo_molas_e_roupas_tudo.blend`, scenes `danca` and `caminhada`.

**Why:** Rafael (2026-12-08, item 5): contact against the real skin, the skin yielding 3 mm. Until the shorts have their own armature (task 3), the cloth is carried by each point's region bone (trunk → pelvis `spine`, a leg of the shorts → that thigh).

**Contract:**
- `contato_pele_real.py SHORTS.npz PELE.npz OUT NAME [--sem-contato] [--cede-mm MM]` → `NAME.pc2` + `NAME.json`.
- `fichas_ard.json` `shorts_ARD031.vestir.pele_cede_mm: 3`.
- `vestir_shorts_repouso.py`'s `.npz` gains `rest`, `n_pano`, `cintura`, `presos`.
- Per frame:
  1. The carried cloth.
  2. The dressing's held points (waist, centre seams, hems) are held where their bones carry them.
  3. ARAP against the flat pattern closes the carrier's tears between regions.
  4. Contact rounds: points deeper than the yield go to the yield's depth.
- `montar_revisao_roupas.py` builds the review file (shorts on a Mesh Cache, parented to the rig's root).

**Two tries dropped:**
- **The region's skin alone for the sign.** An open patch gave false insides at its border, and the cloth sank into the skin over the walk (3 000 points by the end). The sign is now the whole skin's; the region is used only where the nearest skin is another region's.
- **Warm start from the last frame, only the waist held.** Errors piled up (triangles crushed to 99 %). Each frame now starts from the carried cloth, with the dressing's held points.

**Results** (401 dance frames, 145 walk frames):

| | without contact | contact, 3 mm | contact, 0 mm |
|---|---|---|---|
| skin through the cloth, deepest | 24–36 mm | 3.0 mm (the yield), never past it | 0 |
| frames with a point past the yield | 96–142 | 0 | 0 |
| max stretch per piece, walk | 400–1000 % (tears) | 13–66 % | 13–76 % |
| max stretch per piece, dance | 490–1440 % | 31–118 % | 33–119 % |

- The dance's ~100 % peaks are on a few triangles where a thigh turns far from the pelvis: the rigid carrier's limit, for task 3.
- At rest, 220 (Cibele) points touch the skin at the yield. ARAP with the held points pulls the dressed cloth a little inward. With 3 mm the skin may show through where the cloth touches; the 0 mm run is in the file to compare.
- Time: ~1 min for the walk, ~3 min for the dance, per run.
