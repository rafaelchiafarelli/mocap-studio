"""Every garment point bound at rest to the skin region it lies on (roupas-parametricas roupa-na-armadura task 1,
Rafael 2026-12-08): the trunk or one thigh, so that contact projects it on that region only. Where two skins meet
(the crotch, between the thighs) the nearest skin in a frame can be the wrong one; the binding is a rule made once
at rest, never guessed per frame.

    ~/apps/garmentcode/venv/bin/python regioes_da_pele.py SHORTS.npz PELE.npz OUT.npz

SHORTS.npz: vestir_shorts_repouso.py's output (V, F, peca, nomes, n_pano). PELE.npz: exportar_pele_quadros.py's (repouso,
F, pesos, regioes), the same body. Writes OUT.npz (regiao per garment point, tri_da_regiao: per region the skin's
triangles) and prints the counts per piece.

The rule:
- a skin vertex belongs to the region it is weighted most to, if that weight passes PESO_MIN (spine to spine.003 and
  pelvis: trunk; a thigh and its twist bone: that thigh); a region's skin is every triangle with one corner weighted
  to it past PESO_MIN, so the regions overlap at their borders (the hip crease is in both);
- a garment point takes the region of its nearest regioned skin vertex at rest, but never the other side's thigh: a
  point of a left piece (name ending "_L") cannot be the right thigh, nor a right piece's the left one (a point on a
  centre seam belongs to both sides and may be either);
- the band's points (from n_pano on) are trunk.
"""
import sys
import numpy as np
from scipy.spatial import cKDTree

PESO_MIN = 0.05
TRONCO, COXA_E, COXA_D = 0, 1, 2


def regiao_da_pele(pesos):
    """Each skin vertex's region (-1: none, e.g. the knee or the arms)."""
    r = np.argmax(pesos, axis=0)
    r[pesos.max(axis=0) < PESO_MIN] = -1
    return r


def triangulos_da_regiao(F, pesos):
    """Per region, a mask over the skin's triangles: one corner weighted to it past PESO_MIN."""
    return [(pesos[k][F] >= PESO_MIN).any(axis=1) for k in range(len(pesos))]


def lados_do_ponto(Fg, peca, nomes, n):
    """Per garment point, the sides of the pieces it belongs to: bit 1 left, bit 2 right."""
    lado = np.zeros(n, dtype=np.int64)
    for pi, nome in enumerate(nomes):
        bit = 1 if str(nome).endswith("_L") else 2 if str(nome).endswith("_R") else 0
        if bit:
            ids = np.unique(Fg[peca == pi])
            lado[ids[ids < n]] |= bit
    return lado


def regioes_do_pano(Vg, n_pano, lado, pele_V, pesos):
    """The region of each garment point (the shell's n_pano first, then the band's)."""
    rp = regiao_da_pele(pesos)
    out = np.full(len(Vg), TRONCO, dtype=np.int64)
    proibida = {1: COXA_D, 2: COXA_E}           # a left-only point never on the right thigh, and the other way
    arvores = {}
    for ban in (None, COXA_D, COXA_E):
        ok = (rp >= 0) if ban is None else (rp >= 0) & (rp != ban)
        arvores[ban] = (cKDTree(pele_V[ok]), rp[ok])
    for i in range(n_pano):
        ban = proibida.get(int(lado[i]))
        tree, reg = arvores[ban]
        out[i] = reg[tree.query(Vg[i])[1]]
    return out


def main(shorts_path, pele_path, out_path):
    sh, pe = np.load(shorts_path), np.load(pele_path)
    Vg, Fg, peca, nomes, n_pano = sh["V"], sh["F"], sh["peca"], sh["nomes"], int(sh["n_pano"])
    lado = lados_do_ponto(Fg, peca, nomes, n_pano)
    reg = regioes_do_pano(Vg, n_pano, lado, pe["repouso"], pe["pesos"])
    tri = triangulos_da_regiao(pe["F"], pe["pesos"])
    np.savez(out_path, regiao=reg, tri_da_regiao=np.array(tri), regioes=pe["regioes"])
    nomes_r = [str(x) for x in pe["regioes"]]
    for pi, nome in enumerate(nomes):
        ids = np.unique(Fg[peca == pi])
        c = np.bincount(reg[ids], minlength=3)
        print("%-12s" % nome, {nomes_r[k]: int(c[k]) for k in range(3)})
    return reg


if __name__ == "__main__":
    main(*sys.argv[1:4])
