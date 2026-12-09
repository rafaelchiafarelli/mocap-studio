"""costura_shorts.py on synthetic pieces (roupas-parametricas vestir-no-repouso task 2)."""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import costura_shorts as C


def retangulo(w, h):
    return {"edges": [("side", [(0, 0), (0, h)]), ("waist", [(0, h), (w, h)]), ("crotch", [(w, h), (w, 0)]),
                      ("hem", [(w, 0), (0, 0)])]}


def test_margem_sai_das_bordas_costuradas_e_nao_da_barra():
    for p in (retangulo(10, 20), {"edges": retangulo(10, 20)["edges"][::-1]}):
        if p["edges"][0][0] == "hem":       # the reversed outline: each edge reversed too
            p = {"edges": [(n, e[::-1]) for n, e in p["edges"]]}
        a = C.acabada(p, 1.0)
        pts = np.concatenate([np.asarray(e) for _, e in a["edges"]])
        assert np.allclose(pts.min(0), (1, 0)) and np.allclose(pts.max(0), (9, 19))


def test_bordas_de_comprimentos_diferentes_se_encontram_nos_piques():
    sa, sb = C.amostra_par(30.0, 30.6, [6.0], [6.15])
    assert len(sa) == len(sb) and sa[-1] == 30.0 and sb[-1] == 30.6
    k = int(np.argmin(np.abs(sa - 6.0)))
    assert abs(sa[k] - 6.0) < 1e-9 and abs(sb[k] - 6.15) < 1e-9
    d = np.diff(sb)[k:]
    assert np.allclose(d, d[0])       # the extra spread evenly over the stretch


def malha_quadrado(n=9, lado=0.2):
    t = np.linspace(0, lado, n)[:-1]
    z, l = np.zeros_like(t), np.full_like(t, lado)
    contorno = np.vstack([np.column_stack([t, z]), np.column_stack([l, t]), np.column_stack([lado - t, l]),
                          np.column_stack([z, lado - t])])
    return C.triangula(contorno, passo=lado / (n - 1))


def test_arap_mantem_plano_com_cantos_no_lugar():
    pts, tri = malha_quadrado()
    rest = pts[tri]
    X0 = np.column_stack([pts, np.zeros(len(pts))])
    ar = C.Arap(len(pts), tri, rest)
    ruido = np.random.default_rng(0).normal(0, 0.002, X0.shape)
    cantos = [0, 8, 16, 24]
    X = ar.resolve(X0 + ruido, cantos, X0[cantos], iter=200)
    assert np.abs(C.esticamento(X, tri, rest)).max() < 0.01     # bending costs nothing: only stretch is checked


def test_arap_dobra_num_cilindro_sem_esticar():
    pts, tri = malha_quadrado()
    rest = pts[tri]
    r = 0.15
    cil = lambda p: np.column_stack([r * np.sin(p[:, 0] / r), p[:, 1], r * (1 - np.cos(p[:, 0] / r))])
    borda = np.where((np.abs(pts[:, 0]) < 1e-9) | (np.abs(pts[:, 0] - 0.2) < 1e-9))[0]
    ar = C.Arap(len(pts), tri, rest)
    X0 = np.column_stack([pts, np.zeros(len(pts))])
    X0[:, 2] = 0.03 * np.sin(np.pi * pts[:, 0] / 0.2)     # bulging the way it will bend: flat, it is a saddle
    X = ar.resolve(X0, borda, cil(pts[borda]), iter=200)
    assert np.abs(C.esticamento(X, tri, rest)).max() < 0.03


def test_barra_sobe_prende_a_costura_inteira_e_gancho_solto_deixa_a_sobra():
    d = np.linspace(0.0, 28.0, 57)                 # a 28 cm seam on a 24 cm line
    solto = C.centro_preso(d, 28.0, 24.0, "gancho_solto")
    sobe = C.centro_preso(d, 28.0, 24.0, "barra_sobe")
    assert max(a for _, a in solto) <= 24.0 and len(solto) < len(d)      # the last 4 cm hang loose
    assert len(sobe) == len(d) and abs(sobe[-1][1] - 24.0) < 1e-9       # the crotch end on the crotch point
    assert np.allclose(np.diff([a for _, a in sobe]), 24.0 / 28.0 * 0.5)   # eased in evenly
    curta = C.centro_preso(d, 28.0, 30.0, "barra_sobe")                   # a seam shorter than its line
    assert [a for _, a in curta] == list(d)


def test_barra_na_volta_gira_para_onde_menos_mexe():
    t = np.linspace(0, 2 * np.pi, 201)
    volta = np.c_[0.1 * np.cos(t), 0.1 * np.sin(t), np.zeros_like(t)]      # a 10 cm radius leg, closed
    arcos = np.linspace(0.0, 70.0, 36)[:-1]                               # a 70 cm hem, 35 points
    giro = 0.3                                                            # where the rounds left it: turned 0.3 rad
    atual = np.c_[0.1 * np.cos(giro + arcos / 70 * 2 * np.pi), 0.1 * np.sin(giro + arcos / 70 * 2 * np.pi), np.full(35, 0.5)]
    P, g = C.na_volta(volta, arcos, 70.0, atual, passo=0.001)
    assert abs(g - 0.1 * giro) < 0.002                                    # the turn found, in metres along the path
    assert np.linalg.norm((P - atual)[:, :2], axis=1).max() < 0.002
