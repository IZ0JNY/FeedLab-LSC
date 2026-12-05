"""Fixing holes: standard flange patterns, plate counterbores/pocket, drilled feed flange, STEP and PDF."""
import math

import pytest

from feedlab import cad, credits, drawing, flanges, geometry, plate
from feedlab.waveguide import RECT_WG


@pytest.fixture(autouse=True)
def _no_mount():
    yield
    geometry.MOUNT.update(wg=None, system="metric", pol="V")


def test_flann_patterns():
    f = flanges.FLANGES["WR-90"]
    assert (f.A, f.E, f.F, f.hole) == (41.40, 16.26, 15.49, 4.255)          # UBR 100, Flann
    u = flanges.FLANGES["WR-12"]
    assert u.shape == "round" and u.pcd == pytest.approx(14.29) and u.imperial == "4-40 UNC"   # UG-387/U
    assert set(RECT_WG) <= set(flanges.FLANGES)


@pytest.mark.parametrize("wg", list(RECT_WG))
@pytest.mark.parametrize("system", ["metric", "imperial"])
def test_mount_every_waveguide(wg, system):
    d_circ = 1.1 * RECT_WG[wg].a_mm
    square = flanges.FLANGES[wg].shape == "square"
    fit = square
    m = flanges.mount(wg, system, "V", d_circ, plate_screw="M2.5" if square else None)
    kinds = [h.kind for h in m.plate_holes]
    # the 4 holes of the flange, same size and position in plate and feed base
    assert kinds.count("clear") == 4
    # metric: the flange hole rounded to 0.1 mm; UNC: the standard inch drill (round MIL Ø3.05 → #31 0.120")
    want = flanges.flange_hole(wg) if system == "metric" else flanges.clear_drill_in(flanges.flange_hole(wg), wg)[2]
    assert all(h.dia == pytest.approx(want) for h in m.plate_holes if h.kind == "clear")
    assert flanges.flange_hole(wg) == pytest.approx(math.ceil((flanges.FLANGES[wg].hole or flanges.MIL_HOLE) * 10 - 1e-6) / 10)
    assert sum(h.kind == "cbore_back" for h in m.feed_holes) == 4
    if square and fit:                           # + 4 optional plate→feed flat-head screws, countersunk in the plate
        assert kinds.count("cbore") == 4 and kinds.count("dowel") == 0
        assert m.plate_screw.startswith("M") == (system == "metric")
        assert m.screw.startswith("M") == (system == "metric")
    elif not square:                             # round MIL: no plate screws, the 4 alignment-pin holes
        assert not m.plate_screw and kinds.count("dowel") == 4 and kinds.count("cbore") == 0
        assert m.screw == ("4-40 UNC" if system == "imperial" else "M2.5")   # metric: M2.5 in the Ø3.05 holes
    # every plate hole keeps clear of the others and of the circular guide
    hs = m.plate_holes
    for i, a in enumerate(hs):
        ra = max(a.dia, a.cb_dia) / 2
        assert math.hypot(a.x, a.y) - ra > d_circ / 2
        for b in hs[i + 1:]:
            assert math.hypot(a.x - b.x, a.y - b.y) > ra + max(b.dia, b.cb_dia) / 2
    # screws of the standard pass through the standard's holes
    if flanges.FLANGES[wg].hole:
        assert flanges.SCREWS[m.screw][0] < flanges.FLANGES[wg].hole
    assert not [w for w in m.warnings if "troppo vicino" in w]


def test_horizontal_polarisation_rotates_pattern():
    v = flanges.mount("WR-42", "metric", "V", 12.0)
    h = flanges.mount("WR-42", "metric", "H", 12.0)
    pv = sorted((round(x.x, 3), round(x.y, 3)) for x in v.plate_holes if x.kind == "clear")
    ph = sorted((round(-x.y, 3), round(x.x, 3)) for x in h.plate_holes if x.kind == "clear")
    assert sorted(pv) == sorted(ph)


def test_plate_with_holes_counterbores_and_pocket(tmp_path):
    p0 = plate.design_plate(24.048, "WR-42", 9.47, "V")
    p1 = plate.design_plate(24.048, "WR-42", 9.47, "V", holes="metric", plate_screw="M2", plate_t=5.0)
    assert p1.thickness == pytest.approx(p0.thickness)                       # λ/4 section unchanged
    assert p1.body_t >= p1.mount.plate_body_min() and p1.pocket_depth >= 0
    assert p1.outer >= flanges.FLANGES["WR-42"].A
    s = plate.plate_solid(p1).val()
    plain = p1.outer ** 2 * p1.body_t
    assert s.Volume() < plain - 10                                           # holes, counterbores, pocket cut
    assert plate.export_step(p1, tmp_path / "p.step").stat().st_size > 10000
    assert plate.drawing_pdf(p1, tmp_path / "p.pdf").stat().st_size > 5000


def test_feed_flange_drilled_in_step_and_pdf(tmp_path):
    g0 = geometry.build("pickett_potter", 47.088, fD=0.7)
    faces0 = len(cad.solid(g0).faces().vals())
    geometry.MOUNT.update(wg="WR-22", system="imperial", pol="V")
    g1 = geometry.build("pickett_potter", 47.088, fD=0.7)
    m = g1.mount
    d_need, t_need = m.feed_flange_min()
    assert g1.params["flange_diam"] >= flanges.FLANGES["WR-22"].A - 1e-9      # base as large as the round flange
    assert g1.params["flange_thickness"] >= t_need - 1e-9
    assert g1.z_aperture - g0.z_aperture == pytest.approx(g1.params["input_length"] - g0.params["input_length"])
    assert sum(h.kind == "cbore_back" for h in m.feed_holes) == 4            # the flange holes, through
    assert sum(h.kind == "dowel" for h in m.feed_holes) == 4                 # standard dowels align the stack
    sol = cad.solid(g1)
    assert len(sol.faces().vals()) > faces0                                  # hole walls
    pdf = drawing.drawing_pdf(g1, tmp_path / "f.pdf")
    import re
    assert len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes())) == 2       # two sheets


def test_issue_url():
    u = credits.issue_url("w2imu", 10.368)
    assert u.startswith(credits.REPO + "/issues/new?") and "FeedLab" in u


def test_iz0jny_24ghz_plate():
    """IZ0JNY's WR-42 plate (his CAD): aperture 9.50 × 6.21 R2, thickness 3.59, flange holes at (±8.13, ±8.51),
    4 M2.5 socket screws Ø2.8 in Ø5.5 × 2.5 counterbores on the axes at 9.00; the plate is larger than the flange."""
    p = plate.design_plate(24.048, "WR-42", 9.5, "V", 2.0, True, holes="metric", plate_screw="M2.5", plate_tap=True)
    assert p.a == pytest.approx(9.50, abs=0.01) and p.b == pytest.approx(6.21, abs=0.01)
    assert p.thickness == pytest.approx(3.59, abs=0.02) and p.body_t == pytest.approx(p.thickness, abs=0.01)
    assert p.mount.screw == "M3" and p.mount.plate_screw == "M2.5"
    taps = [h for h in p.mount.plate_holes if h.kind == "tap"]
    assert sorted({(abs(round(h.x, 2)), abs(round(h.y, 2))) for h in taps}) == [(8.13, 8.51)] and len(taps) == 4
    cb = [h for h in p.mount.plate_holes if h.kind == "cbore"]
    assert len(cb) == 4 and all(h.dia == 2.8 and h.cb_dia == 5.5 and h.cb_depth == 2.5 for h in cb)
    assert sorted({(abs(round(h.x, 2)), abs(round(h.y, 2))) for h in cb}) == [(0.0, 9.0), (9.0, 0.0)]
    assert p.outer >= 2 * (9.0 + 2.75 + 1.0) - 1e-9 > flanges.FLANGES["WR-42"].A
    p2 = plate.design_plate(24.048, "WR-42", 9.5, "V", 2.0, True, holes="metric", plate_screw="M2.5", outer_mm=27.86, outer_r=2)
    assert p2.outer == pytest.approx(27.86) and p2.outer_r == 2
    p3 = plate.design_plate(24.048, "WR-42", 9.5, "V", 2.0, True, holes="metric", plate_screw="M2", plate_head="flat")
    assert all(h.kind == "csk" for h in p3.mount.plate_holes if "FISSAGGIO" in h.callout)
    assert not [h for h in p.mount.plate_holes if h.kind == "pin"]           # below 47 GHz: no pins


def test_from_47ghz_the_flange_dowels_align_the_stack():
    """Round MIL flanges: the 4 standard dowel holes go through the plate into the feed base and align the
    whole stack; no extra plate–feed pins and no plate screws."""
    for f, wg, d in [(47.0, "WR-22", 6.5), (76.0, "WR-12", 3.2), (122.25, "WR-8", 2.2)]:
        m = flanges.mount(wg, "metric", "V", d, f)
        assert not [h for h in m.plate_holes + m.feed_holes if h.kind == "pin"]
        assert sum(h.kind == "dowel" for h in m.plate_holes) == 4 and sum(h.kind == "dowel" for h in m.feed_holes) == 4
        assert not [w for w in m.warnings if "troppo vicino" in w or "nessuna" in w]


def test_pawlan_tm11_ratio_pickett_potter():
    from feedlab import explore
    r = explore.evaluate("pickett_potter", 24.048, explore.Scenario(D_mm=630, fD=0.79))
    q = explore.tm11_power_ratio(r.modes)
    assert explore.TM11_TARGET[0] <= q <= explore.TM11_TARGET[1]            # Pawlan WA6KBL: ≈ 15 %


def test_plate_screw_choices_and_length():
    from feedlab import flanges, plate
    assert flanges.plate_screw_options(10.368) == ["M3", "M4"]
    assert flanges.plate_screw_options(24.048) == ["M2.5", "M2"]
    assert flanges.screw_length(3.67) == (10.0, "10 mm")          # 7.3 -> 10 (shortest)
    assert flanges.screw_length(7.5)[0] == 16.0                   # 15 -> 16 (tie 14/16 goes up)
    assert flanges.screw_length(8.85)[0] == 18.0                  # 17.7 -> 18
    assert flanges.screw_length(14.0)[0] == 25.0                  # beyond the list: 25
    assert flanges.screw_length(6.0, "imperial")[1] == '1/2"'
    for f, wg, d in ((10.368, "WR-90", 21.0), (24.048, "WR-42", 9.2)):
        for system in ("metric", "imperial"):
            for sc in flanges.plate_screw_options(f):
                p = plate.design_plate(f, wg, d, "V", None, True, holes=system, plate_screw=sc)
                m = p.mount
                assert m.plate_screw == (sc if system == "metric" else flanges.UNC_FOR_METRIC[sc])
                assert m.screw_len == pytest.approx(flanges.screw_length(p.body_t, system)[0])
                # the screw reaches the end of the thread minus margin: length = grip + thread
                cb = flanges.CBORE[m.plate_screw][1]
                assert m.screw_in == pytest.approx(m.screw_len - (p.body_t - cb), abs=1e-6)
                taps = [h for h in m.feed_holes if h.kind == "tap" and m.plate_screw in h.callout]
                assert len(taps) == 4
                for h in taps:          # blind hole: even whole millimetres, thread reaches the screw end
                    assert h.depth % 2 == 0 and m.screw_in <= m.tap_depth < h.depth
                    assert h.depth - m.screw_in < 2 + max(1.0, 3 * flanges.PITCH[m.plate_screw]) + 1e-9


@pytest.mark.parametrize("wg,d", [("WR-90", 22.0), ("WR-90", 15.0), ("WR-75", 22.0), ("WR-62", 16.0)])
def test_plate_screws_symmetric(wg, d):
    """The 4 plate→feed screws sit on the axes or on the diagonals (WR-90 used to get a crooked 40° pattern)."""
    import math
    for pol in "VH":
        m = flanges.mount(wg, "metric", pol, d, 10.368, plate_screw="M3", plate_t=4.0)
        cb = [h for h in m.plate_holes if h.kind == "cbore"]
        ang = math.degrees(math.atan2(cb[0].y, cb[0].x)) % 90
        assert min(abs(ang), abs(ang - 45), abs(ang - 90)) < 1e-6, (wg, pol, ang)


@pytest.mark.parametrize("f,wg,shape,side", [(10.368, "WR-90", "square", 41.40), (10.368, "WR-75", "square", 38.30),
                                             (24.048, "WR-42", "square", 22.41), (47.088, "WR-22", "round", 28.55),
                                             (47.088, "WR-19", "round", 28.55), (76.032, "WR-12", "round", 19.05)])
def test_plate_has_the_shape_and_size_of_the_flange(f, wg, shape, side):
    """Square WR-90/75/42 flanges → square plate; from 47 GHz the MIL flanges are round → round plate,
    as large as the flange (without holes; with holes larger only if the counterbores do not fit)."""
    from feedlab import plate
    d = 0.76 * 299.792458 / f
    p = plate.design_plate(f, wg, d, "V")
    assert p.shape == shape and p.outer == pytest.approx(side)
    ph = plate.design_plate(f, wg, d, "V", holes="metric", plate_screw="M2")
    assert ph.shape == shape and ph.outer >= side - 1e-9        # larger than the flange only for the fixing screws


def test_round_flange_stack_no_plate_screws():
    """From 47 GHz (round MIL flanges): the plate rests on the feed base, the guide's 4-40 screws pass through
    the plate; threaded option: tapped through the base. No plate→feed screws."""
    from feedlab import geometry, plate
    p = plate.design_plate(47.088, "WR-22", 4.84, "V", holes="metric")
    m = p.mount
    assert m.stack and not m.plate_screw and p.shape == "round" and p.outer == pytest.approx(28.55)
    assert {h.kind for h in m.plate_holes} == {"clear", "dowel"}
    assert all(h.depth is None for h in m.feed_holes if h.kind == "tap")
    assert p.body_t == pytest.approx(p.thickness, abs=0.01)
    try:
        geometry.MOUNT.update({"wg": "WR-22", "system": "imperial", "pol": "V", "base_holes": "tap"})   # 4-40 (default)
        for th, expect in ((None, 4.3), (2.0, 2.0), (0.4, 1.0)):
            geometry.BASE.update({"shape": "round", "wg": None, "thickness": th})
            g = geometry.build("iz0jny", 47.088, fD=0.65)
            assert g.params["flange_thickness"] == pytest.approx(expect)
            assert g.params["flange_diam"] == pytest.approx(28.55)
            assert g.mount.guide_in == pytest.approx(expect)        # thread = base thickness
    finally:
        geometry.BASE.update({"shape": "round", "wg": None, "thickness": None})
        geometry.MOUNT.update({"wg": None, "base_holes": "flange"})


def test_iz0jny_cone_angles_in_lab():
    from feedlab import explore, geometry
    assert {"a1", "a2"} <= {k for k, _, _ in explore.TUNABLE["iz0jny"]}
    g = geometry.build("iz0jny", 24.048, fD=0.65, a1=20, a2=6)
    assert g.params["cone1_half_deg"] == pytest.approx(20) and g.params["cone2_half_deg"] == pytest.approx(6)


def test_round_flange_feed_side_counterbores(tmp_path):
    """Option for round MIL flanges: screws from the feed side, heads in counterbores of the feed base (STEP + PDF)."""
    from feedlab import cad, drawing, geometry, plate
    try:
        geometry.MOUNT.update({"wg": "WR-22", "system": "metric", "pol": "V", "cbore": True})
        g = geometry.build("pickett_potter", 47.088, fD=0.65)
        m = g.mount
        assert m.feed_cbore and sum(h.kind == "cbore_back" for h in m.feed_holes) == 4
        cb = max(h.cb_depth for h in m.feed_holes if h.kind == "cbore_back")
        assert g.params["flange_thickness"] >= cb + 1.5 - 1e-9
        edge = max(math.hypot(h.x, h.y) + h.cb_dia / 2 for h in m.feed_holes)
        assert g.params["flange_diam"] / 2 >= edge
        v1 = cad.solid(g).val().Volume()
        geometry.MOUNT.update({"cbore": False})
        g0 = geometry.build("pickett_potter", 47.088, fD=0.65)
        assert v1 != pytest.approx(cad.solid(g0).val().Volume(), rel=1e-4)
        geometry.MOUNT.update({"cbore": True})
        drawing.drawing_pdf(g, tmp_path / "f.pdf")
    finally:
        geometry.MOUNT.update({"wg": None, "cbore": False})
    v, f = plate.mesh(plate.design_plate(47.088, "WR-22", 4.84, "V", holes="metric"))
    assert len(v) > 100 and len(f) > 100


@pytest.mark.parametrize("wg,f", [("WR-90", 10.368), ("WR-42", 24.048), ("WR-22", 47.088)])
def test_base_hole_modes(wg, f, tmp_path):
    """Feed-base holes at the flange positions: as the flange, enlarged (plate too) or threaded through."""
    d = 0.76 * 299.792458 / f
    fl = flanges.flange_hole(wg)
    m = flanges.mount(wg, "metric", "V", d, f)                                      # as the flange
    assert {round(h.dia, 3) for h in m.feed_holes if h.kind == "cbore_back"} == {round(fl, 3)}
    dmax = flanges.max_hole_dia(wg, d)
    want = min(fl + 0.2, dmax)
    m = flanges.mount(wg, "metric", "V", d, f, base_holes="clear", hole_dia=want)
    assert all(h.dia == pytest.approx(want, abs=0.006) for h in m.plate_holes + m.feed_holes if h.kind in ("clear", "cbore_back"))
    m = flanges.mount(wg, "metric", "V", d, f, base_holes="clear", hole_dia=99)          # capped: 1 mm to the edge
    assert max(h.dia for h in m.plate_holes if h.kind == "clear") == pytest.approx(dmax)
    opts = flanges.base_thread_options(wg, f)
    assert opts == {"WR-90": ["M4", "M3"], "WR-42": ["M3", "M2.5", "M2"], "WR-22": ["M2.5", "M2"]}[wg]
    if wg == "WR-22":
        assert flanges.base_thread_options(wg, f, "imperial") == ["4-40 UNC", "3-48 UNC", "2-56 UNC"]
    else:
        assert flanges.base_thread_options(wg, f, "imperial") == [flanges.UNC_FOR_METRIC[x] for x in opts]
    m = flanges.mount(wg, "metric", "V", d, f, base_holes="tap", thread=opts[-1])
    assert m.thread == opts[-1] and all(h.depth is None for h in m.feed_holes if h.kind == "tap")
    assert all(h.dia == pytest.approx(fl) for h in m.plate_holes if h.kind == "clear")   # plate keeps the flange holes
    if wg == "WR-22":
        assert not [h for h in flanges.mount(wg, "metric", "V", d, f, pins=False).plate_holes if h.kind == "dowel"]
    p = plate.design_plate(f, wg, d, "V", holes="metric", base_holes="clear")
    assert plate.drawing_pdf(p, tmp_path / "p.pdf").stat().st_size > 5000


def test_flange_screws_unc_default_and_metric_that_fits():
    """UNC is the screw of every standard flange; «Metriche» gives the metric screw that passes the standard
    holes with play: M4 on WR-90, M3 on WR-75…WR-34, M2.5 on UG-599 (Ø2.98) and the round MIL flanges (Ø3.05)."""
    want = {"WR-90": "M4", "WR-75": "M3", "WR-42": "M3", "WR-34": "M3", "WR-28": "M2.5", "WR-22": "M2.5",
            "WR-15": "M2.5", "WR-12": "M2.5", "WR-8": "M2.5"}
    for wg, m in want.items():
        assert flanges.screw_for(wg, "metric") == m
        assert flanges.screw_for(wg, "imperial") == flanges.FLANGES[wg].imperial
        assert all(flanges.SCREWS[t][0] < (flanges.FLANGES[wg].hole or flanges.MIL_HOLE)
                   for t in flanges.base_thread_options(wg, 47.088, "metric"))
    fl = flanges.FLANGES["WR-28"]                      # Flann 12/2025: UG-599/U 19.05 mm, 4 × Ø2.98, 4-40
    assert (fl.A, fl.E, fl.F, fl.hole, fl.imperial) == (19.05, 6.73, 6.35, 2.98, "4-40 UNC")


def test_round_guide_side_thread_follows_the_screw_system():
    """«Viti della guida filettate nella base + pin»: 4-40 UNC by default, M2.5 with metric screws (not 4-40)."""
    from feedlab import mounting
    assert mounting.defaults("round_guide_side", "WR-22", 47.088, "imperial")["thread"] == "4-40 UNC"
    assert mounting.defaults("round_guide_side", "WR-12", 76.032, "metric")["thread"] == "M2.5"


def test_unc_holes_are_standard_inch_drills():
    """Ivan: with UNC screws every hole is a standard inch drill (number drills / tap drills)."""
    m = flanges.mount("WR-12", "imperial")
    assert {round(h.dia, 3) for h in m.plate_holes if h.kind == "clear"} == {3.048}       # #31 = 0.120"
    assert all("punta #31" in h.callout for h in m.plate_holes if h.kind == "clear")
    t = flanges.mount("WR-75", "imperial", plate_tap=True, base_holes="none")
    taps = [h for h in t.plate_holes if h.kind == "tap"]
    assert taps and all(h.dia == pytest.approx(0.1065 * 25.4, abs=1e-3) and "punta #36" in h.callout for h in taps)
    assert flanges.inch_drill(0, flanges.TAP_DRILL_IN["4-40 UNC"])[0] == "#43"
    mm = flanges.mount("WR-12", "metric")                 # metric: unchanged, no inch drill
    assert not [h for h in mm.plate_holes + mm.feed_holes if "punta" in h.callout]


def test_round_flange_pins_are_short():
    """MIL round flanges: the pins stick out ~2.54 mm, so the dowel hole in the feed base is only what is left after
    the plate (Ivan, 2026-12-04: «the alignment pins are MUCH shorter»)."""
    from feedlab import flanges
    m = flanges.mount("WR-22", "imperial", "V", 4.0, 47.088, plate_t=1.72)
    dw = [h for h in m.feed_holes if h.kind == "dowel"]
    assert dw and all(h.depth == pytest.approx(round(2.54 - 1.72 + 0.5, 1)) for h in dw)
    thick = flanges.mount("WR-22", "imperial", "V", 4.0, 47.088, plate_t=3.0)
    assert not [h for h in thick.feed_holes if h.kind == "dowel"]


def test_guide_screw_can_be_chosen():
    """Any metric or UNC waveguide screw (Ivan, 2026-12-04), yellow warning when it does not pass the flange holes."""
    from feedlab import flanges
    m = flanges.mount("WR-42", "metric", "V", 9.0, 24.048, guide_screw="4-40 UNC")
    assert m.screw == "4-40 UNC"
    big = flanges.mount("WR-42", "metric", "V", 9.0, 24.048, guide_screw="M4")
    assert big.screw == "M4" and any("M4" in w for w in big.warnings)



def test_counterbore_warning_70_percent_or_1_mm_at_24ghz():
    """Ivan, 2026-12-05: the deep-counterbore warning starts at 70 % of the plate (was 40 %); at 24 GHz (light feeds)
    when less than 1 mm is left under the head. His WR-42 plate with M2.5 Ø5.5 × 2.5 in 3.59 mm (1.09 mm left) and
    the manual's M2 Ø4.4 × 2.1 have no warning; 3.4 mm with M2.5 (0.9 mm left) has it."""
    def warned(screw, t, f=24.048, wg="WR-42"):
        m = flanges.mount(wg, "metric", "V", 9.5, f, plate_screw=screw, plate_t=t, plate_head="allen")
        return any("restano" in w or "%" in w for w in m.warnings)
    assert not warned("M2.5", 3.59) and not warned("M2", 3.59) and warned("M2.5", 3.4)
    assert flanges.cbore_too_deep(2.5, 3.5, 10.368) and not flanges.cbore_too_deep(2.4, 3.5, 10.368)   # 71 % / 69 %


def test_auto_head_at_24ghz_uses_the_same_1_mm():
    """The automatic plate→feed screw choice switches to M2 Phillips pan heads with the same 1 mm left under the head
    as the counterbore warning (24 GHz): the axial corrugated 3.40 mm plate no longer keeps M2.5 with a warning;
    Ivan's 3.59 mm plate keeps M2.5 socket heads."""
    m = flanges.mount("WR-42", "metric", "V", 9.5, 24.048, plate_screw="M2.5", plate_t=3.40, plate_head="auto")
    assert not any("restano" in w or "%" in w for w in m.warnings)
    assert any("Phillips" in w for w in m.warnings)
    m = flanges.mount("WR-42", "metric", "V", 9.5, 24.048, plate_screw="M2.5", plate_t=3.59, plate_head="auto")
    assert not any("Phillips" in w or "restano" in w for w in m.warnings)
