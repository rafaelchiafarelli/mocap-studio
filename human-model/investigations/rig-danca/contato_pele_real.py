"""The dressed shorts moving with a body, in contact with its real skin, frame by frame (roupas-parametricas
roupa-na-armadura task 2, Rafael 2026-12-08).

    ~/apps/garmentcode/venv/bin/python contato_pele_real.py SHORTS.npz PELE.npz OUT_DIR NAME [--sem-contato]
        [--cede-mm MM] [--rodadas N]

SHORTS.npz: vestir_shorts_repouso.py's output (with rest, n_pano, presos), dressed on the body PELE.npz was
exported from (exportar_pele_quadros.py: the skin per frame, the regions' weights, the carrier bones).

Per frame:
1. **the carrier** (provisional, Rafael 2026-12-08, until task 3 gives the shorts their own armature): every
   garment point moves rigidly with its region's bone (regioes_da_pele.py: trunk -> the pelvis bone `spine`, a
   leg of the shorts -> that thigh), from the rest pose;
2. with --sem-contato that is all (the baseline: how far the skin goes through the carried cloth);
3. otherwise, from the carried cloth, the points the dressing held (SHORTS.npz `presos`: the waist edges, the centre
   seams, the hems) held where their bones carry them, the rest as-rigid-as-possible against the flat pattern
   (costura_shorts.Arap; ITER0 rounds from a harmonic start, so the carrier's tears between regions close), then RODADAS rounds of: every point deeper in the skin than the skin yields (the
   whole skin's sign; measured on its own region's skin where the nearest skin is another region's) (`fichas_ard.json` `vestir.pele_cede_mm`, 3 mm, Rafael) moved out to that depth along the skin's normal,
   one ARAP round; then a last move out. The band is carried with the pelvis and moved out the same way.

Writes OUT_DIR/NAME.pc2 (every garment point per frame, world, for Blender's Mesh Cache: the shell's then the
band's points, as SHORTS.npz's V) and OUT_DIR/NAME.json (per frame and in all: points inside the skin, past the
yield, the deepest, stretch and compression per piece).
"""
import json, os, struct, sys
import igl
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import costura_shorts as C
import regioes_da_pele as RP

SHORTS, PELE, OUT, NAME = sys.argv[1:5]
CFG = json.load(open(os.path.join(HERE, "fichas_ard.json"), encoding="utf-8"))["shorts_ARD031"]["vestir"]
SEM = "--sem-contato" in sys.argv
CEDE = (float(sys.argv[sys.argv.index("--cede-mm") + 1]) if "--cede-mm" in sys.argv else CFG["pele_cede_mm"]) / 1000.0
RODADAS = int(sys.argv[sys.argv.index("--rodadas") + 1]) if "--rodadas" in sys.argv else 6
ITER0 = 10

sh, pe = np.load(SHORTS), np.load(PELE)
V0, Fall, peca, nomes = sh["V"].astype(np.float64), sh["F"], sh["peca"], [str(x) for x in sh["nomes"]]
n_pano, rest, presos = int(sh["n_pano"]), sh["rest"], sh["presos"]
Fs = Fall[:len(rest)]                               # the shell's triangles (the band's come after)
lado = RP.lados_do_ponto(Fall, peca, sh["nomes"], n_pano)
reg = RP.regioes_do_pano(V0, n_pano, lado, pe["repouso"].astype(np.float64), pe["pesos"])
tri_r = RP.triangulos_da_regiao(pe["F"], pe["pesos"])
Fr = [pe["F"][m] for m in tri_r]
FT = pe["F"]
TRI_REG = np.array(tri_r)            # region x skin triangle
Brest = pe["ossos_repouso"]
Bq = pe["ossos_quadros"]
quadros = pe["quadros"]
VS = pe["V"]

# the dressing's skin and this body's rest must be the same (vestir_shorts_repouso.py dressed on medir_linhas_shorts.py's
# skin): checked on the nearest skin point of every garment point
d0, _, _, _ = igl.signed_distance(V0, pe["repouso"].astype(np.float64), pe["F"])
if d0.min() < -0.001:
    raise SystemExit("the shorts are %.1f mm inside this body at rest: not the body they were dressed on" % (-d0.min() * 1000))


def carregado(f_idx):
    """Every point carried rigidly by its region's bone from rest to frame f_idx."""
    X = np.empty_like(V0)
    for r in range(3):
        T = Bq[f_idx, r] @ np.linalg.inv(Brest[r])
        m = reg == r
        X[m] = V0[m] @ T[:3, :3].T + T[:3, 3]
    return X


def na_pele(X, Vf):
    """Signed distance of every point to the skin (positive outside), with the closest point and normal. The sign is
    the whole skin's (a closed surface: a region alone is open and its border gave false insides, 2026-12-08); where
    the closest skin is not the point's own region (between the thighs, the other thigh), the point is measured on
    its own region's skin instead, so it is never pushed out of the wrong one."""
    X = np.ascontiguousarray(X)
    S, I, Cp, N = igl.signed_distance(X, Vf, FT, sign_type=igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)
    alheio = ~TRI_REG[reg, I]
    for r in range(3):
        m = alheio & (reg == r)
        if m.any():
            s, _, c, n = igl.signed_distance(X[m], Vf, Fr[r], sign_type=igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)
            S[m], Cp[m], N[m] = s, c, n
    return S, Cp, N, int(alheio.sum())


def para_fora(X, Vf):
    S, Cp, N, _ = na_pele(X, Vf)
    bad = S < -CEDE
    X = X.copy()
    X[bad] = Cp[bad] - N[bad] * CEDE
    return X, int(bad.sum())


ar = C.Arap(n_pano, Fs, rest)
pc = np.zeros((len(quadros), len(V0), 3), dtype=np.float32)
por_quadro = []
X = None
for fi, f in enumerate(quadros):
    Vf = VS[fi].astype(np.float64)
    Xc = carregado(fi)
    if SEM:
        X = Xc
        movidos = 0
    else:
        X = Xc.copy()
        X[:n_pano] = ar.resolve(Xc[:n_pano], presos, Xc[presos], iter=ITER0, harmonico=True)
        movidos = 0
        for _ in range(RODADAS):
            X, k = para_fora(X, Vf)
            movidos += k
            X[presos] = Xc[presos]
            X[:n_pano] = ar.resolve(X[:n_pano], presos, Xc[presos], iter=1, harmonico=False)
        X, k = para_fora(X, Vf)
        movidos += k
    S, _, _, alheios = na_pele(X, Vf)
    st = C.esticamento(X[:n_pano], Fs, rest).reshape(3, -1)
    pq = {"quadro": int(f), "dentro": int((S < 0).sum()), "na_pele_cedendo": int(((S < 0) & (S >= -CEDE - 0.0005)).sum()), "alem_do_cede": int((S < -CEDE - 0.0005).sum()),
          "mais_fundo_mm": round(max(0.0, float(-S.min() * 1000)), 1), "movidos": movidos, "na_regiao_propria_nao_na_mais_perto": alheios}
    for pi, nome in enumerate(nomes[:len(nomes) - 1]):
        e = st[:, peca[:len(rest)] == pi]
        pq[nome] = (round(float(e.max() * 100), 1), round(float(-e.min() * 100), 1))
    por_quadro.append(pq)
    pc[fi] = X

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, NAME + ".pc2"), "wb") as fh:
    fh.write(b"POINTCACHE2\0" + struct.pack("<iiffi", 1, len(V0), float(quadros[0]), 1.0, len(quadros)))
    fh.write(pc.astype("<f4").tobytes())
q = lambda k: [p[k] for p in por_quadro]
pecas = {nome: {"esticamento_max_pct": max(p[nome][0] for p in por_quadro),
                "esticamento_p95_dos_quadros_pct": round(float(np.percentile([p[nome][0] for p in por_quadro], 95)), 1),
                "compressao_max_pct": max(p[nome][1] for p in por_quadro),
                "compressao_p95_dos_quadros_pct": round(float(np.percentile([p[nome][1] for p in por_quadro], 95)), 1)}
         for nome in nomes[:len(nomes) - 1]}
rec = {"nome": NAME, "contato": not SEM, "pele_cede_mm": CEDE * 1000, "rodadas": RODADAS, "quadros": len(quadros),
       "pontos": len(V0), "regioes": {str(pe["regioes"][r]): int((reg == r).sum()) for r in range(3)},
       "carregador": {str(pe["regioes"][r]): str(pe["ossos"][r]) for r in range(3)},
       "quadros_com_ponto_dentro": int(sum(1 for x in q("dentro") if x)),
       "quadros_com_ponto_alem_do_cede": int(sum(1 for x in q("alem_do_cede") if x)),
       "dentro_max": max(q("dentro")), "dentro_media": round(float(np.mean(q("dentro"))), 1),
       "mais_fundo_mm": max(q("mais_fundo_mm")), "pecas": pecas, "por_quadro": por_quadro}
json.dump(rec, open(os.path.join(OUT, NAME + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in rec.items() if k != "por_quadro"}, indent=1, ensure_ascii=False))
