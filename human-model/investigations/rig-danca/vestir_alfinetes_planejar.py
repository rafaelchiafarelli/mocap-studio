"""Rafael's pins as data (2026-11-29: "the pins would work like buttons"), for vestir_zozo_rodar.py --alfinetes.

His words, each side:
  1. sleeve start: the corners under the arm dragged towards the armpit (the sleeve's underarm corner and the body's
     armhole corner meet there), the corners on top dragged to the shoulder (sleeve cap top and the body's shoulder
     end meet on it);
  2. sleeve end: the two cuff corners together, under the hand;
  3. sleeve middle: the two edges of the underarm seam together, under the arm;
  4. over the shoulder: front and back together (three points along the shoulder seam).
Each pin is a seam point plus its neighbours on the same piece within RING cm, moved by the same delta, so a single
point is never yanked alone. Targets are on Cibele's T-posed skin (`cibele_corpo.npz` frame 0), OUT cm off it.
The run is the T pose only: pins pull from 0 to T_MOVE s, let go at T_RELEASE s, gravity at T_GRAVITY s.

    python vestir_alfinetes_planejar.py ENTRADA_DIR SAIDA_ENTRADA_DIR [--forca 1] [--anel 1.5] [--fora 1.5]
        [--axila-abaixo 2] [--mover 1.0] [--soltar 1.5] [--gravidade 2.0] [--fim 3.0]

ENTRADA_DIR is vestir_t_exportar.py's (cibele_casaco.npz, cibele_corpo.npz, cibele_casaco_plano.json).
Writes SAIDA_ENTRADA_DIR with the same garment, the body held in T, a plan (costura, assentar) and
cibele_casaco_alfinetes.json.
"""
import json, os, sys
import numpy as np

argv = sys.argv[1:]
ENT, OUT = argv[:2]
opt = lambda k, d, c=float: c(argv[argv.index(k) + 1]) if k in argv else d
STRENGTH, RING, OFF, ARMPIT_DROP = opt("--forca", 1.0), opt("--anel", 1.5) / 100, opt("--fora", 1.5) / 100, opt("--axila-abaixo", 2.0) / 100
T_MOVE, T_RELEASE, T_GRAVITY, T_END = opt("--mover", 1.0), opt("--soltar", 1.5), opt("--gravidade", 2.0), opt("--fim", 3.0)

g = np.load(os.path.join(ENT, "cibele_casaco.npz"))
bd = np.load(os.path.join(ENT, "cibele_corpo.npz"))
plan = json.load(open(os.path.join(ENT, "cibele_casaco_plano.json")))
V, P = g["V"], g["piece"]
B = bd["frames"][0].astype(np.float64)
names = [str(n) for n in g["seam_names"]]
seam = lambda n: g["seam_%d" % names.index(n)]


def section(x0, zmin=1.1, zmax=1.45, y0=None, dy=None):
    s = B[(np.abs(B[:, 0] - x0) < 0.006) & (B[:, 2] > zmin) & (B[:, 2] < zmax)]
    if y0 is not None:
        s = s[np.abs(s[:, 1] - y0) < dy]
    if not len(s):
        raise ValueError("no skin at x=%.3f" % x0)
    return s


def below(x0):
    s = section(x0)
    low = s[s[:, 2] < s[:, 2].min() + 0.01]
    return np.array([x0, low[:, 1].mean(), s[:, 2].min() - OFF])


def above(x0, y0=None, dy=None):
    s = section(x0, y0=y0, dy=dy)
    top = s[s[:, 2] > s[:, 2].max() - 0.01]
    return np.array([x0, top[:, 1].mean(), s[:, 2].max() + OFF])


# the trunk's side: the last x (from the middle out) where the body still reaches down to the waist
trunk_x = max(x for x in np.arange(0.10, 0.25, 0.005) if len(B[(np.abs(B[:, 0] - x) < 0.004) & (B[:, 2] < 1.0) & (B[:, 2] > 0.9)]))
arm_end = B[:, 0].max()
pins = []


def add(name, vertex, target):
    p = V[vertex]
    ring = np.where((P == P[vertex]) & (np.linalg.norm(V - p, axis=1) < RING))[0]
    pins.append({"nome": name, "vertice": int(vertex), "indices": ring.tolist(), "delta": (np.asarray(target) - p).tolist(),
                 "alvo": np.asarray(target).round(4).tolist(), "distancia_cm": round(float(np.linalg.norm(target - p) * 100), 1)})


for side, sx in (("R", -1.0), ("L", 1.0)):
    m = lambda x: np.array([sx * abs(x[0]), x[1], x[2]])
    cf, cb = seam("Manga_%s.cap_front + Frente.arm_%s" % (side, side)), seam("Manga_%s.cap_back + Costas.arm_%s" % (side, side))
    under = seam("Manga_%s.under_front + Manga_%s.under_back" % (side, side))
    sh = seam("Frente.shoulder_%s + Costas.shoulder_%s" % (side, side))
    # 1. under the arm: sleeve underarm corners and the body's armhole corners, towards the armpit
    ax = below(sx * (trunk_x + 0.02))
    ax[2] -= ARMPIT_DROP
    for k, (v, who) in enumerate(((cf[0, 0], "manga frente"), (cb[-1, 0], "manga costas"), (cf[0, 1], "corpo frente"), (cb[-1, 1], "corpo costas"))):
        add("%s axila %s" % (side, who), v, ax)
    # 1. on top: sleeve cap top and the body's shoulder end, onto the shoulder
    top_x = abs(V[cf[-1, 0], 0])
    on = above(sx * top_x)
    for v, who in ((cf[-1, 0], "manga"), (cf[-1, 1], "corpo frente"), (cb[0, 1], "corpo costas")):
        add("%s ombro %s" % (side, who), v, on)
    # 2. cuff corners together under the hand
    cx = min(abs(V[under[0, 0], 0]), arm_end - 0.01)
    t = below(sx * cx)
    t[0] = V[under[0, 0], 0]
    add("%s punho frente" % side, under[0, 0], t)
    add("%s punho costas" % side, under[0, 1], t)
    # 3. middle of the sleeve together under the arm
    mid = under[len(under) // 2]
    t = below(V[mid[0], 0])
    add("%s meio da manga frente" % side, mid[0], t)
    add("%s meio da manga costas" % side, mid[1], t)
    # 4. over the shoulder: front and back together at three points
    for k in (1, len(sh) // 2, len(sh) - 2):
        a, b = sh[k]
        c = (V[a] + V[b]) / 2
        t = above(c[0], y0=c[1], dy=0.08)
        add("%s ombro costura %d frente" % (side, k), a, t)
        add("%s ombro costura %d costas" % (side, k), b, t)

FPS = plan["fps"]
phases = ["costura"] * int(round(T_GRAVITY * FPS)) + ["assentar"] * int(round((T_END - T_GRAVITY) * FPS))
os.makedirs(OUT, exist_ok=True)
np.savez(os.path.join(OUT, "cibele_casaco.npz"), **{k: g[k] for k in g.files})
np.savez(os.path.join(OUT, "cibele_corpo.npz"), F=bd["F"], frames=np.repeat(B[None].astype(np.float32), len(phases), 0))
json.dump({"fps": FPS, "fase_por_quadro": phases, "origem": "vestir_alfinetes_planejar.py", "entrada": ENT},
          open(os.path.join(OUT, "cibele_casaco_plano.json"), "w"), indent=1)
json.dump({"forca": STRENGTH, "t_mover": T_MOVE, "t_soltar": T_RELEASE, "tronco_x": round(float(trunk_x), 3),
           "alfinetes": pins}, open(os.path.join(OUT, "cibele_casaco_alfinetes.json"), "w"), indent=1, ensure_ascii=False)
for p in pins:
    print("%-34s %3d pontos  %5.1f cm  alvo %s" % (p["nome"], len(p["indices"]), p["distancia_cm"], p["alvo"]))
