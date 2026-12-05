"""Diagonal horn (A.W. Love): aperture model, efficiency, lab, drawing and CAD. Taken out of the feed list in
1.0.3 (geometry.RETIRED_FEED_TYPES): the builder stays for the code that still uses it."""
import math

import numpy as np
import pytest

from feedlab import efficiency, explore, geometry, i18n, patterns, wizard
from feedlab.waveguide import wavelength_mm


def test_out_of_feed_list_and_wizard():
    for kind in ("conical", "rect_horn", "diagonal_horn"):
        assert kind not in geometry.FEED_TYPES and kind in geometry.RETIRED_FEED_TYPES
    assert i18n.tr(geometry.RETIRED_FEED_TYPES["diagonal_horn"], "en") == "Diagonal horn, Love"
    for fD in (0.35, 0.6, 1.0):
        for pol in ("linear", "circular"):
            c = wizard.recommend(wizard.dish_from_prime(1200, fD), 10.368, polarization=pol, quick_sim=False)
            assert {x.kind for x in c} <= set(geometry.feed_types(10.368))
            assert not {x.kind for x in c} & {"conical", "rect_horn", "diagonal_horn"}


@pytest.mark.parametrize("fD", [0.45, 0.6, 0.8, 1.0])
def test_side_follows_love_and_square(fD):
    f = 10.368
    g = geometry.build_diagonal(f, fD)
    lam = wavelength_mm(f)
    psi0 = 2 * math.degrees(math.atan(1 / (4 * fD)))
    assert g.params["side"] == pytest.approx(101 * lam / (2 * psi0))
    assert g.params["aperture_H"] == g.params["aperture_E"] == g.params["side"]
    assert g.params["a"] == g.params["b"] == g.params["side_in"]
    assert 0.5 * lam < g.params["side_in"] < 0.707 * lam      # only TE10/TE01 in the input guide
    assert g.blockage_diameter() == pytest.approx(math.sqrt(2) * g.params["side"] + 2 * g.params["wall"])


def test_overrides():
    g = geometry.build_rect_kind("diagonal_horn", 24.048, 0.6, side=20.0, axial_length=30.0, side_in=8.0)
    assert (g.params["side"], g.params["axial_length"], g.params["side_in"]) == (20.0, 30.0, 8.0)
    assert g.params["aperture_H"] == g.params["aperture_E"] == 20.0


def test_beamwidth_matches_love_formula():
    for s in (1.2, 1.6, 2.0):
        p = patterns.diagonal_aperture_pattern(s, None)
        bw10 = 2 * p.angle_at_level(-10, "avg")
        assert bw10 == pytest.approx(101 / s, rel=0.06)


def test_cross_polar_power_counted():
    p = patterns.diagonal_aperture_pattern(1.3, 4.0)
    frac = p.meta["m1_power_fraction"]
    assert 0.9 < frac < 0.995                                 # some power in the m = 3 harmonic
    e = efficiency.dish_efficiency(p, 0.6)
    q = patterns.Pattern(p.theta_deg, p.E, p.H)               # same m = 1 field, no lost power
    e1 = efficiency.dish_efficiency(q, 0.6)
    assert e.total == pytest.approx(e1.total * frac, rel=1e-9)
    assert e.polarization == pytest.approx(e1.polarization * frac, rel=1e-9)
    assert e.spillover == pytest.approx(e1.spillover, rel=1e-9)
    assert e.illumination == pytest.approx(e1.illumination, rel=1e-9)


@pytest.mark.parametrize("fD", [0.5, 0.6, 0.8, 1.0])
def test_efficiency_plausible_and_best_fD_near_design(fD):
    g = geometry.build_diagonal(10.368, fD)
    p = geometry.rect_pattern(g)
    pc, eta = efficiency.phase_center_by_efficiency(p, fD, span_lambda=1.0, step=0.02)
    assert 0.66 < eta < 0.76                                  # W1GHZ: a few points below the dual-mode feeds
    best = efficiency.best_fD(p.shifted(pc), np.arange(0.3, 1.6, 0.01))
    assert best.fD == pytest.approx(fD, rel=0.2)


def test_lab():
    sc = explore.Scenario(D_mm=1200, fD=0.6)
    r = explore.evaluate("diagonal_horn", 10.368, sc)
    assert 0.6 < r.eta < 0.8
    assert set(explore.base_values("diagonal_horn", 10.368, 0.6)) == {"side", "axial_length"}


def test_drawing_and_cad(tmp_path):
    from feedlab import drawing
    g = geometry.build_diagonal(10.368, 0.6)
    assert drawing.drawing_pdf(g, tmp_path / "d.pdf").stat().st_size > 5000
    pytest.importorskip("cadquery")
    from feedlab import cad
    assert cad.export_step(g, tmp_path / "d.step").stat().st_size > 5000


def test_rect_horns_quarter_cut_and_real_flange():
    """VE4MA (0.4.35): the quarter cut works on rectangular/diagonal horns and their base is the WR flange."""
    import pytest
    cad = pytest.importorskip("feedlab.cad")
    pytest.importorskip("cadquery")
    from feedlab import flanges
    for kind in ("rect_horn", "diagonal_horn"):
        g = geometry.build_rect_kind(kind, 47.088, 0.6, "WR-22")
        assert g.params["wg"] == "WR-22"
        holes = cad.rect_flange_holes(g)
        assert len(holes) == 8                                  # 4 screws + 4 dowels (round MIL flange)
        r = flanges.FLANGES["WR-22"].pcd / 2
        assert all(abs(math.hypot(x, y) - r) < 1e-6 for x, y, _, _ in holes)
        v_full, f_full = cad.mesh(g)
        v_cut, f_cut = cad.mesh(g, cut=True)
        assert len(f_cut) != len(f_full)
        assert abs(v_full[:, 0].max() - flanges.FLANGES["WR-22"].A / 2) < 0.05      # round Ø28.55 flange
    # the diagonal horn's flange is rotated 45° (WR E field along the square's diagonal)
    hd = cad.rect_flange_holes(geometry.build_rect_kind("diagonal_horn", 47.088, 0.6, "WR-22"))
    assert abs(math.degrees(math.atan2(hd[0][1], hd[0][0])) - 45.0) < 1e-6
    # no guide given: diagonal horn keeps the plain plate, no holes
    assert cad.rect_flange_holes(geometry.build_rect_kind("diagonal_horn", 24.048, 0.6)) == []


def test_oe2igl_note_gives_the_opening_angle():
    """VE4MA (0.4.35): no 'use the opening angle, not f/D' on prime focus: the note gives the computed angle."""
    g = geometry.build("w2imu_oe2igl", 10.368, fD=0.6)
    txt = " ".join(g.notes)
    assert "non l'f/D" not in txt
    assert "90.5°" in txt
