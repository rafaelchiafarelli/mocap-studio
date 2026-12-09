"""linhas_corpo.py on synthetic sections (roupas-parametricas vestir-no-repouso task 1)."""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import linhas_corpo as LC


def elipse(a, b, n=720, cx=0.0, cy=0.0, z=1.0, inicio=0.3):
    t = inicio + np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([cx + a * np.cos(t), cy + b * np.sin(t), np.full(n, z)])


def test_lateral_de_uma_elipse_fica_no_eixo_maior():
    loop = elipse(0.16, 0.11)
    frente = LC.mais_proximo(loop, (0.0, -0.11))
    costas = LC.mais_proximo(loop, (0.0, 0.11))
    esq = LC.ponto_lateral(loop, frente, costas, +1)
    dir_ = LC.ponto_lateral(loop, frente, costas, -1)
    assert np.allclose(esq[:2], (0.16, 0.0), atol=2e-3)
    assert np.allclose(dir_[:2], (-0.16, 0.0), atol=2e-3)


def test_lateral_no_sentido_inverso_do_laco():
    loop = elipse(0.16, 0.11)[::-1]
    frente = LC.mais_proximo(loop, (0.0, -0.11))
    costas = LC.mais_proximo(loop, (0.0, 0.11))
    assert np.allclose(LC.ponto_lateral(loop, frente, costas, +1)[:2], (0.16, 0.0), atol=2e-3)


def test_circulo_dividido_de_qualquer_ponto_da_o_oposto():
    loop = elipse(0.08, 0.08, cx=0.1, cy=0.02)
    for k in (0, 100, 517):
        q = LC.ponto_no_arco(loop, k, LC.comprimento(loop, fechado=True) / 2)
        assert np.allclose(q[:2], 2 * np.array((0.1, 0.02)) - loop[k, :2], atol=2e-3)


def test_entreperna_de_uma_perna_e_o_ponto_voltado_para_o_meio():
    for cx in (0.1, -0.1):
        loop = elipse(0.08, 0.08, cx=cx)
        dentro, fora = LC.lados_da_perna(loop)
        assert np.allclose(dentro[:2], (cx - np.sign(cx) * 0.08, 0.0), atol=1e-3)
        assert np.allclose(fora[:2], (cx + np.sign(cx) * 0.08, 0.0), atol=2e-3)


def test_corte_por_comprimento():
    linha = np.array([[0, 0, 0], [0, 0, -1.0], [0, 0, -2.0]])
    cortada = LC.ate_comprimento(linha, 1.5)
    assert np.allclose(cortada[-1], (0, 0, -1.5)) and LC.comprimento(cortada) == 1.5


def test_meio_inserido_exatamente_no_plano():
    loop = elipse(0.16, 0.11, n=37, inicio=0.05)
    novo, frente, costas = LC.com_meio(loop)
    assert np.allclose(novo[frente, :2], (0.0, -0.11), atol=3e-3) and abs(novo[frente, 0]) < 1e-12
    assert abs(novo[costas, 0]) < 1e-12 and novo[costas, 1] > 0.1
    esq = LC.ponto_lateral(novo, frente, costas, +1)
    assert esq[0] > 0.155


def test_suavizar_mantem_reta_e_amacia_degrau():
    z = np.arange(0, -0.3, -0.005)
    reta = np.column_stack([0.1 + 0.2 * z, np.zeros_like(z), z])
    assert np.allclose(LC.suaviza(reta, 4)[4:-4], reta[4:-4])
    degrau = np.column_stack([np.where(z > -0.15, 0.15, 0.16), np.zeros_like(z), z])
    suave = LC.suaviza(degrau, 4)
    assert np.abs(np.diff(suave[:, 0])).max() < 0.0015 and np.allclose(suave[:, 2], z)
