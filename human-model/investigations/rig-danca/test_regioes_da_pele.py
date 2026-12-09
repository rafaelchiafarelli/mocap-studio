"""regioes_da_pele.py on a synthetic skin (roupas-parametricas roupa-na-armadura task 1)."""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regioes_da_pele as RP


def test_ponto_toma_a_regiao_da_pele_mais_perto_mas_nunca_a_coxa_do_outro_lado():
    # skin: a trunk vertex up, a left thigh vertex (+x) and a right thigh vertex (-x) down, an unweighted knee
    pele = np.array([[0.0, 0, 1.0], [0.1, 0, 0.5], [-0.1, 0, 0.5], [0.1, 0, 0.1]])
    pesos = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.01], [0.0, 0.0, 1.0, 0.0]])
    assert list(RP.regiao_da_pele(pesos)) == [0, 1, 2, -1]
    pano = np.array([[0.0, 0, 0.95],      # by the trunk
                     [0.1, 0, 0.15],      # by the knee: no region there, the nearest regioned is the left thigh
                     [-0.08, 0, 0.5],     # a left piece's point that wandered beside the right thigh
                     [-0.08, 0, 0.5],     # the same place, a right piece's point
                     [0.0, 0, 0.0]])      # the band
    lado = np.array([1, 1, 1, 2])
    reg = RP.regioes_do_pano(pano, 4, lado, pele, pesos)
    assert list(reg) == [RP.TRONCO, RP.COXA_E, RP.COXA_E, RP.COXA_D, RP.TRONCO]


def test_regioes_da_pele_se_sobrepoem_na_borda():
    F = np.array([[0, 1, 2], [1, 2, 3]])
    pesos = np.array([[1.0, 0.5, 0.0, 0.0], [0.0, 0.5, 1.0, 1.0], [0.0, 0.0, 0.0, 0.0]])
    t = RP.triangulos_da_regiao(F, pesos)
    assert list(t[0]) == [True, True]          # triangle 1 has vertex 1 at 0.5 trunk: on the border, in both
    assert list(t[1]) == [True, True]
    assert not t[2].any()
