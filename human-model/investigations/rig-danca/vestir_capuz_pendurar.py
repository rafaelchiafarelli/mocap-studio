"""The hood thrown back to hang behind the head (Rafael 2026-11-30: "não é um capuz para ser vestido realmente, é um
capuz que ele fica pendurado. Então pode jogar a abertura do capuz para trás da cabeça").

The hood is sewn round the head as vestir_capuz_inicio.py starts it (its seams close in the first second). Then, still
in T, rigid pins take the face edge (its upper part: the lower part, next to the neck seam, stays free so the neck
seam is not torn) over the top of the head and down behind it, on an arc about the head's left-right axis kept
CLEAR outside the head, and let go: gravity hangs the hood on the back.

    python vestir_capuz_pendurar.py ENTRADA_DIR NAME GARMENT [--tempos 1.0 2.0 2.1] [--giro 200] [--folga 6]
        [--pe-livre 10] [--forca 10] [--sem-cabeca]

ENTRADA_DIR holds NAME_GARMENT.npz (vestir_juntar.py's or vestir_capuz_inicio.py's), NAME_corpo.npz and, if present,
NAME_GARMENT_alfinetes.json (its pins are kept; the hood's are added). Writes capuz_pendurar.json.
"""
import json, math, os, sys
import numpy as np

argv = sys.argv[1:]
ENT, NAME, GAR = argv[:3]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
T = [float(argv[argv.index("--tempos") + 1 + i]) for i in range(3)] if "--tempos" in argv else [1.0, 2.0, 2.1]
TURN = math.radians(opt("--giro", 200.0))      # degrees over the top: 180 = straight behind
CLEAR = opt("--folga", 6.0) / 100               # the arc's least distance from the head's centre past its radius
FOOT = opt("--pe-livre", 10.0) / 100            # the face edge's lowest FOOT (flat height above the neck) left free
STEPS = 12
PULL = opt("--forca", 10.0)                       # a pull pin (rigid ones squeezed the crossover: CCD at 1.04 s)

g = np.load(os.path.join(ENT, "%s_%s.npz" % (NAME, GAR)))
bd = np.load(os.path.join(ENT, "%s_corpo.npz" % NAME))
V, F, P, FL = g["V"], g["F"], g["piece"], g["flat_cm"] / 100
names = list(g["piece_names"])
sn = [str(s) for s in g["seam_names"]]
B = bd["frames"][0].astype(np.float64)

# the hood's face edge: its boundary points that are in no seam
hood = np.isin(P, [names.index("Capuz_L"), names.index("Capuz_R")])
Fh = F[np.all(hood[F], axis=1)]
E = np.sort(np.concatenate([Fh[:, [0, 1]], Fh[:, [1, 2]], Fh[:, [2, 0]]]), 1)
u, c = np.unique(E, axis=0, return_counts=True)
boundary = np.unique(u[c == 1])
in_seam = np.unique(np.concatenate([g["seam_%d" % k].ravel() for k in range(len(sn))]))
face = np.setdiff1d(boundary, in_seam)
rec = {"borda_do_rosto": int(len(face))}
neck_rows = np.concatenate([g["seam_%d" % k][:, 0] for k, n in enumerate(sn) if n.startswith("Capuz") and ".neck_" in n])
y_neck = float(FL[neck_rows, 1].mean())
face = face[FL[face, 1] > y_neck + FOOT]
rec["alfinetados"] = int(len(face))

# the arc about the head's left-right axis
head = B[B[:, 2] > 1.45]
C = np.array([(head[:, 1].min() + head[:, 1].max()) / 2, (head[:, 2].min() + head[:, 2].max()) / 2])   # (y, z)
R_head = float(np.linalg.norm(head[:, 1:] - C, axis=1).max())
rec["cabeca"] = {"centro_yz": C.round(3).tolist(), "raio_cm": round(R_head * 100, 1)}
rel = V[face][:, 1:] - C
r0 = np.linalg.norm(rel, axis=1)
a0 = np.arctan2(rel[:, 1], rel[:, 0])           # angle in (y, z): pi = front (-y), pi/2 = top, 0 = back
times, way = [T[0]], [V[face].copy()]
for k in range(1, STEPS + 1):
    s = k / STEPS
    a = a0 - TURN * s                            # front -> top -> back
    # one offset for every point, grown over the first third (2026-11-30, pendurado_v1: max(r0, R+CLEAR) put both
    # crossover layers on one radius in the first step and the solver failed CCD at 1.04 s)
    r = r0 + max(0.0, R_head + CLEAR - float(r0.min())) * min(1.0, 3 * s)
    if "--sem-cabeca" in argv:      # the head is not in the collider (vestir_zozo_rodar.py --colisor-ate): the
        r = r0 * (1 - 0.5 * s)      # arc closes in behind the head's centre, the face edge is ~32 cm from the neck
    p = V[face].copy()
    p[:, 1] = C[0] + r * np.cos(a)
    p[:, 2] = C[1] + r * np.sin(a)
    times.append(T[0] + (T[1] - T[0]) * s)
    way.append(p)
if "--sem-cabeca" in argv:
    # then down behind the nape and held while gravity comes on (pendurado_v5: let go over the head's centre, the hood
    # fell forward again). Target: the back neckline's middle, NAPE_OUT behind it and NAPE_UP above it; across the
    # back the points keep their order, at a share of their width
    nape = np.concatenate([g["seam_%d" % k][:, 1] for k, n in enumerate(sn) if n.startswith("Capuz") and "Costas" in n])
    yb, zb = float(V[nape, 1].max()), float(V[nape, 2].mean())
    tgt = V[face].copy()
    tgt[:, 0] *= 0.6
    tgt[:, 1] = yb + opt("--nuca-fora", 6.0) / 100
    tgt[:, 2] = zb + opt("--nuca-acima", 4.0) / 100
    times.append(T[1] + 0.25)
    way.append(tgt)
    rec["nuca_alvo_yz"] = [round(yb + opt("--nuca-fora", 6.0) / 100, 3), round(zb + opt("--nuca-acima", 4.0) / 100, 3)]
rec["fim_yz_medio"] = way[-1][:, 1:].mean(0).round(3).tolist()

pin_file = os.path.join(ENT, "%s_%s_alfinetes.json" % (NAME, GAR))
pj = json.load(open(pin_file)) if os.path.exists(pin_file) else {"forca": 1.0, "t_mover": T[1], "t_soltar": T[2], "alfinetes": []}
pj["alfinetes"] = [p for p in pj["alfinetes"] if p["nome"] != "capuz para tras"]
# vestir_zozo_rodar.py releases every pin at pj["t_soltar"]: the sleeves' pins are released at their own time only
# if it is the same, so keep the later one; the sleeves' paths end earlier and they are held where they arrived
pj["t_soltar"] = max(pj["t_soltar"], T[2])
pj["alfinetes"].append({"nome": "capuz para tras", "indices": face.tolist(), "forca": PULL, "caminho_t": times,
                        "caminho": [w.tolist() for w in way]})
json.dump(pj, open(pin_file, "w"), indent=1)
rec["tempos"] = {"inicio": T[0], "fim": T[1], "solta": pj["t_soltar"]}
json.dump(rec, open(os.path.join(ENT, "capuz_pendurar.json"), "w"), indent=1)
print(json.dumps(rec, indent=1))
