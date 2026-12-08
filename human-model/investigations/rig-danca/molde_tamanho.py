"""One ARADEFE size as it is, no alteration, in molde_ajuste.py's output format (Rafael 2026-11-29: "aumente o molde
para a cibele para G"), so molde_aproximar.py / vestir_exportar.py read it like an altered pattern. Plain Python.

    python3 human-model/investigations/rig-danca/molde_tamanho.py SHORTS_ZIP JACKET_ZIP MEDIDAS.json SIZE OUT.json

The waistband at 0.92 of the character's waist (MEDIDAS.json, medir_extra.py), as in molde_ajuste.py.
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import molde_ard as A
import molde_ajuste as MJ

shorts_zip, jacket_zip, medidas_path, size, out_path = sys.argv[1:6]
med = json.load(open(medidas_path))
body = dict(med["medidas_cm"])
body.update(med["novas_cm"])
(jk, jseams), (sh, sseams) = A.load(shorts_zip, jacket_zip, size)
band = MJ.add_band(sh, body["waist"])
out = {"personagem": med["personagem"], "corpo_cm": body, "tamanho": size,
       "casaco": {"tamanho_base": size, "log": ["Casaco: ARADEFE %s sem ajuste" % size], "original": copy.deepcopy(jk),
                  "ajustado": jk, "costuras": jseams},
       "shorts": {"tamanho_base": size, "log": ["Shorts: ARADEFE %s sem ajuste; cos %.1f cm (0.92 x cintura %.1f)" % (size, band, body["waist"])],
                  "original": copy.deepcopy(sh), "ajustado": sh, "costuras": sseams}}
json.dump(out, open(out_path, "w"), indent=1, ensure_ascii=False)
for g in ("casaco", "shorts"):
    print(g, {p: round(sum(A.length(pts) for _, pts in pc["edges"]), 1) for p, pc in out[g]["ajustado"].items()})
