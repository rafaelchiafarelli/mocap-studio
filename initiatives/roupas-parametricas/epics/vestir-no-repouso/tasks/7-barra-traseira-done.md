# 7 — the back hem's crumpling near the thigh, fixed in the dressing

**Status: done (2026-12-08), awaiting Rafael's look.** The dressed shorts come with the run's final file.

**Why:** in the dressed shorts (`v3_ficha_v5_inicio_enrolado`), the backs and strips crumpled at the hem, on the outside and back of the thigh, with 40–60 % peaks. Rafael (2026-12-08): fix only the dressing, never the pattern. If the pattern were at fault, record it and ask.

**Found:** the peaks (sheet v6 with `barra_sobe`, Cibele) sit 65–69 cm above the floor, on the outside and back of each thigh. Most are compressed, folded triangles. The leg opening has 11.7 cm of ease over the thigh. Nothing in the dressing pulls that ease down: no gravity. It stays bunched where the rounds left it. This is a dressing gap, not a pattern fault.

**Contract:**
- `fichas_ard.json` `shorts_ARD031.vestir.barra_na_perna`:
  - `"espalhada"`: the default;
  - `"livre"`: the old way.
- `vestir_shorts_repouso.py --barra livre|espalhada` overrides it, to compare.
- Step 4b, after the rounds, for each leg:
  - The hem (front, strip and back, a closed loop from the inseam corner) goes round the leg's section at its mean height. The section is kept off the skin by the clearance and scaled out to the hem's cloth length, so the ease is shared all round.
  - Each point keeps its own height, smoothed over 5 cm, so `barra_sobe`'s rise stays.
  - The loop is turned round the leg to where it moves least (`costura_shorts.na_volta`).
  - Then the hem is held with the lines, ARAP runs, and 200 more rounds follow.
- The record gains `barra_na_perna` and `barra_espalhada`: hem and leg lengths, the turn, and the mean move per leg.
- **Test:** `test_costura_shorts.py::test_barra_na_volta_gira_para_onde_menos_mexe`.

**First try, dropped:** the inseam corner on the leg's inner point. The hem moved about 5 cm on average and twisted the backs: Cibele's back peaks reached 43 % stretched and 70 % compressed. The cloth's inseam corner does not sit on the leg's inner point; the best turn is 4.5–5 cm round the leg.

**Results** (sheet v6, `barra_sobe`, 8 mm). Max stretch / max compression per piece, `livre` → `espalhada`:

| | Cibele | Carla |
|---|---|---|
| Traseiro L | 57 / 54 → 13 / 16 % | 10 / 20 → 16 / 28 % |
| Traseiro R | 64 / 53 → 14 / 15 % | 19 / 20 → 18 / 20 % |
| Lateral L | 33 / 27 → 9 / 7 % | 7 / 10 → 8 / 8 % |
| Lateral R | 32 / 42 → 10 / 9 % | 9 / 14 → 8 / 15 % |

- **Cibele:** no triangle past 25 % is left (there were 73, all at the hem).
- **Carla:** her backs were already calm with `barra_sobe`. They stay under 20 % stretched. Her worst compression (Traseiro L, 28 %) is on two triangles high on the back (104 cm), not at the hem.
- The hem moved 1.9 (Cibele) and 2.4–2.6 cm (Carla) on average; the rise toward the inseam is kept (Carla +1.6 / +1.9 cm).
- No point inside the skin.
- Not touched: four compressed triangles under Carla's front waist (110–111 cm, 32 %). They were there before this task and are not the hem.
