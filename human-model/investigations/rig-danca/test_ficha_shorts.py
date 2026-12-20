"""Sheet v3 rules on synthetic shorts pieces (no ARADEFE data in the repository): the hip difference shared by every
piece by its width at the hip line, seams kept; the ease flags."""
import pytest
import copy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import molde_ard as A
import molde_ajuste as J


def poly(names, pts):
    """A piece from its corners in order; edge k runs from corner k to corner k+1."""
    return {"edges": [(n, [pts[k], pts[(k + 1) % len(pts)]]) for k, n in enumerate(names)]}


def side(s):
    """One side's three pieces, flat, waist at y = 30: front 20 wide, strip 7, back 24 (its waist rising to 32)."""
    return {"Dianteiro_" + s: poly(["side", "waist", "crotch", "inseam", "hem"], [(0, 0), (0, 30), (20, 30), (25, 5), (25, 0)]),
            "Lateral_" + s: poly(["back", "waist_back", "waist_front", "front", "hem"], [(0, 0), (0, 30), (3.5, 30), (7, 30), (7, 0)]),
            "Traseiro_" + s: poly(["inseam", "crotch", "waist", "side", "hem"], [(0, 0), (0, 5), (4, 32), (24, 30), (24, 0)])}


def shorts():
    p = side("L")
    p.update(side("R"))
    return p


def width(p, hip_line):
    return sum(J.width_under_side_top(p[n + "L"], n, hip_line) for n in J.SHORTS_PIECES)


def test_hip_difference_spread_by_width_seams_kept():
    p, log = shorts(), []
    before = copy.deepcopy(p)
    w0 = {n: J.width_under_side_top(p[n + "L"], n, 10.0) for n in J.SHORTS_PIECES}
    d = J.share_hip(p, 6.0, 10.0, log)["L"]
    assert abs(sum(d.values()) - 3.0) < 1e-9                          # half the difference per side
    for n in J.SHORTS_PIECES:
        assert d[n] > 0 and abs(d[n] / 3.0 - w0[n] / sum(w0.values())) < 1e-9
    assert abs(width(p, 10.0) - width(before, 10.0) - 3.0) < 1e-6       # every piece widened by its share
    for name, e in (("Dianteiro_L", "side"), ("Lateral_L", "front"), ("Lateral_L", "back"), ("Traseiro_L", "side")):
        assert abs(A.length(A.edge(p[name], e)) - A.length(A.edge(before[name], e))) < 1e-9
    assert all(r["ok"] for r in J.seam_match(before, p, [("Dianteiro_L", "side", "Lateral_L", "front", True),
                                                          ("Traseiro_L", "side", "Lateral_L", "back", True)]))


def test_the_back_is_measured_from_its_side_top_not_its_peak():
    p = shorts()
    full = 24 - 4 * (29 - 5) / 27                                       # 1 cm under the side's top (y = 29)
    assert abs(J.width_under_side_top(p["Traseiro_L"], "Traseiro_L", 1.0) - full) < 1e-6
    assert J.width_at(p["Traseiro_L"], J.top_y(p["Traseiro_L"]) - 1.0) < full / 1.8   # from the peak: only the tip


def test_ease_flags():
    assert J.ease_flag(80.0, 80.05)[1] == "erro"
    assert J.ease_flag(80.0, 80.5)[1] == "aviso"
    assert J.ease_flag(80.0, 80.5, tight=True)[1] == ""
    assert J.ease_flag(80.0, 80.1, rule=True)[1] == ""
    assert J.ease_flag(80.0, 81.5)[1] == ""


def test_medida_do_tamanho_maior_volta_com_folga():
    import math
    import ficha_shorts as FS
    fs = {"medida_que_escolhe_o_tamanho": "maior_volta_com_folga", "vestir": {"folga_pele_mm": 8}}
    med, _, prof = FS.medida_do_tamanho(fs, {"hip": 90.9}, {"maior_volta_cm": 94.4, "maior_volta_abaixo_da_costura_do_cos_cm": 15.0})
    assert abs(med - (94.4 + 2 * math.pi * 0.8)) < 1e-9 and prof == 15.0
    assert FS.medida_do_tamanho({"medida_que_escolhe_o_tamanho": "hip"}, {"hip": 90.9}, None)[0] == 90.9
    with pytest.raises(SystemExit):
        FS.medida_do_tamanho(fs, {"hip": 90.9}, None)


def test_hip_tapered_to_the_waist():
    """Rafael 2026-12-08: the whole difference from the hip line down, none at the waist."""
    p, log = shorts(), []
    before = copy.deepcopy(p)
    J.share_hip(p, 6.0, 10.0, log, taper=True)
    # the true-up drops the wider pieces' top corners a little, which shifts the lines measured from them: 0.5 mm
    assert abs(width(p, 10.5) - width(before, 10.5) - 3.0) < 0.05       # just under the hip line, all of it
    assert abs(width(p, 20.0) - width(before, 20.0) - 3.0) < 0.05       # and further down
    assert abs(width(p, 5.0) - width(before, 5.0) - 1.5) < 0.05         # halfway up, half
    assert abs(J.shell_waist(p, 0.0) - J.shell_waist(before, 0.0)) < 0.05  # the waist as it was (the true-up tilts it)
    assert all(r["ok"] for r in J.seam_match(before, p, [("Dianteiro_L", "side", "Lateral_L", "front", True),
                                                          ("Traseiro_L", "side", "Lateral_L", "back", True)]))


def test_taper_stops_at_the_body():
    """The waist never goes under the body's floor: the shell keeps what the body needs of the difference."""
    p, log = shorts(), []
    base = J.shell_waist(p, 0.0)
    J.share_hip(p, 6.0, 10.0, log, taper=True, waist_floor_cm=base + 2.0, margin=0.0)
    assert abs(J.shell_waist(p, 0.0) - (base + 2.0)) < 0.05
