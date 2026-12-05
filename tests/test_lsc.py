"""FeedLab LSCX (23/13/9/6 cm): bands, sheet wall, coaxial probe input with the connector holes, custom dish with
wire mesh."""
import math

import pytest

from feedlab import geometry, probe, reflector, wizard
from feedlab.waveguide import F_MAX_GHZ, F_MIN_GHZ, HAM_BANDS_GHZ, wavelength_mm

BANDS = [1.296, 2.32, 2.304, 3.4, 5.76]


def test_bands_and_free_range():
    assert sorted(HAM_BANDS_GHZ.values()) == sorted(BANDS + [10.368])          # FeedLab LSCX: + 3 cm
    assert (F_MIN_GHZ, F_MAX_GHZ) == (1.2, 10.5)
    assert set(geometry.FEED_TYPES) == {"w2imu", "ve4ma", "chaparral", "kb2sa"}
    for f in BANDS + [9.5]:
        assert geometry.feed_types(f) is geometry.FEED_TYPES


def test_3cm_is_feedlab():
    """3 cm (Ivan 5/12/2026): FeedLab 1.1.0's feeds, only there; WR + plate, never a coaxial probe; machined wall."""
    assert set(geometry.feed_types(10.368)) == {"open_circular", "w2imu", "w2imu_oe2igl", "large_w2imu", "skobelev",
                                                "pickett_potter", "ve4ma", "chaparral", "axial_corrugated", "iz0jny"}
    assert geometry.feed_types(10.0) is geometry.FEED_TYPES_X and geometry.feed_types(10.45) is geometry.FEED_TYPES_X
    g = geometry.build("w2imu", 10.368, fD=0.6)
    assert getattr(g, "coax", None) is None and g.params["wall"] == geometry.wall_default(10.368) == 2.0
    for kind in geometry.FEED_TYPES_X:                   # every 3 cm feed, the corrugated one too: no probe
        g = geometry.build(kind, 10.368, fD=0.6)
        assert getattr(g, "coax", None) is None, kind
    lau = probe.design(10.368, 20.0, "N")
    assert any("al limite" in w for w in lau.warnings)
    for f in BANDS:
        assert not set(geometry.FEED_TYPES_X) - set(geometry.FEED_TYPES) & \
            {c.kind for c in wizard.recommend(wizard.dish_from_prime(2400, 0.4), f, quick_sim=False)}


@pytest.mark.parametrize("f", BANDS)
def test_sheet_wall_and_backshort(f):
    assert geometry.wall_default(f) == 2.5           # Ivan 5/12/2026: 2.5 mm sheet on every band
    g = geometry.build("ve4ma", f, fD=0.4)
    assert g.params["wall"] == geometry.wall_default(f)
    assert g.params["backshort"] is True and g.params["flange_thickness"] == geometry.backshort_default(f)


@pytest.mark.parametrize("kind,fD", [("w2imu", 0.6), ("ve4ma", 0.4), ("chaparral", 0.35), ("kb2sa", 0.35)])
@pytest.mark.parametrize("f", BANDS)
@pytest.mark.parametrize("ports", [1, 2])
def test_probe_position_and_guide_length(kind, fD, f, ports):
    """Probe(s) λg/4 (and 3λg/4) from the inner face of the backshort, λg/2 of plain guide after the last one."""
    geometry.COAX.update(connector="auto", ports=ports)
    try:
        g = geometry.build(kind, f, fD=fD)
    finally:
        geometry.COAX.update(connector="auto", ports=1)
    lau = g.coax
    assert lau.connector == ("SMA" if f > 5 else "N") and lau.ports == ports
    lg = probe.guide_wavelength(f, 2 * g.r_input)
    assert lau.probe_z == pytest.approx([lg / 4, 3 * lg / 4][:ports])
    t0 = g.params["flange_thickness"]
    assert [h["z"] for h in g.coax_holes] == pytest.approx([t0 + z for z in lau.probe_z])
    assert [h["angle_deg"] for h in g.coax_holes] == [0.0, 90.0][:ports]
    assert probe.input_length_of(g) >= t0 + lau.min_guide_len - 1e-6       # lengthened when needed
    assert lau.probe_len == pytest.approx(0.23 * wavelength_mm(f)) and lau.probe_len < g.r_input
    assert not [w for w in probe.check_feed(g, lau) if "allungata" in w or "servono" in w]


def test_connector_data():
    n, sma = probe.CONNECTORS["N"], probe.CONNECTORS["SMA"]
    assert (n.flange, n.spacing, n.ptfe_diam, n.screw) == (25.4, 18.25, 7.0, "M3")
    # SMA: M2 (5/12/2026): the Ø 2.59 holes of the Pasternack/Fairview flanges leave no play to an M2.5
    assert (sma.flange, sma.spacing, sma.ptfe_diam, sma.screw, sma.tap_drill) == (12.7, 8.64, 4.1, "M2", 1.6)
    for c in (n, sma):
        assert len(c.parts) >= 2 and all(u.startswith("https://") for u in c.sources)
        assert c.fix_hole > c.tap_drill and c.spacing + c.fix_hole < c.flange


def test_connector_holes_in_the_3d_model():
    pytest.importorskip("cadquery")
    from feedlab import cad
    geometry.COAX.update(connector="SMA", ports=2)
    try:
        g = geometry.build("w2imu", 5.76, fD=0.6)
        plain = geometry.build("w2imu", 5.76, fD=0.6)
    finally:
        geometry.COAX.update(connector="auto", ports=1)
    plain.coax_holes = []
    v_holes, v_plain = cad.solid(g).val().Volume(), cad.solid(plain).val().Volume()
    t = g.params["wall"]
    c = probe.CONNECTORS["SMA"]
    removed = 2 * t * math.pi / 4 * (c.ptfe_diam ** 2 + 4 * c.tap_drill ** 2)
    assert v_plain - v_holes == pytest.approx(removed, rel=0.15)


def test_drawing_has_the_drilling_sheet(tmp_path):
    pytest.importorskip("matplotlib")
    from pypdf import PdfReader
    from feedlab import drawing
    g = geometry.build("chaparral", 2.32, fD=0.35)
    pdf = drawing.drawing_pdf(g, tmp_path / "c.pdf")
    r = PdfReader(str(pdf))
    assert len(r.pages) == 2
    txt = r.pages[1].extract_text()
    assert "connettore N" in txt.replace("CONNETTORE", "connettore") or "FORI PER IL CONNETTORE N" in txt


def test_mesh_loss_and_leakage():
    lam23, lam6 = wavelength_mm(1.296), wavelength_mm(5.76)
    assert -0.15 < reflector.mesh_loss_db(12.7, 1.0, lam23) < -0.05            # 1/2" mesh is fine on 23 cm
    assert reflector.mesh_leakage(12.7, 1.0, lam6) > 0.2                         # ... and useless on 6 cm
    assert reflector.mesh_loss_db(3.2, 0.5, lam6) > -0.08                        # Otoshi: 1/8" on 6 cm ≈ −0.06 dB
    assert reflector.mesh_loss_db(6.35, 0.8, lam6) > reflector.mesh_loss_db(12.7, 0.8, lam6)


def test_dish_defaults_and_losses():
    for f in BANDS:
        d = wizard.dish_defaults(f)
        assert 1500 <= d["D_prime"] <= 3000 and 0.35 <= d["fD"] <= 0.45 and d["mesh_mm"] < wavelength_mm(f) / 10
    dish = wizard.dish_from_prime(3000, 0.4)
    dish.surface, dish.mesh_mm, dish.wire_mm, dish.rms_mm = "mesh", 12.7, 1.0, 3.0
    loss = dish.surface_losses_db(1.296)
    assert loss["mesh"] < 0 and loss["ruze"] < 0 and 0 < loss["leak"] < 0.05
    assert wizard.Dish("prime", 1000, 0.4).surface_losses_db(5.76) == {"ruze": 0.0, "mesh": 0.0, "leak": 0.0}


def test_w2imu_on_a_deep_dish_does_not_fail():
    """f/D 0.4 is below the W2IMU range: the horn is still built (smallest aperture) and says why."""
    g = geometry.build("w2imu", 1.296, fD=0.4)
    assert g.params["B_aperture"] == pytest.approx(1.25 * wavelength_mm(1.296))
    assert any("VE4MA o Chaparral" in n for n in g.notes)


@pytest.mark.parametrize("variant,flange,spacing", [("25.4", 25.4, 18.25), ("17.5", 17.5, 12.7), (None, 25.4, 18.25)])
def test_n_flange_variants(variant, flange, spacing):
    """N panel jacks come with different flanges (Ivan): the holes follow the variant chosen."""
    geometry.COAX.update(connector="N", ports=1, flange=variant, custom=None)
    try:
        g = geometry.build("ve4ma", 1.296, fD=0.4)
    finally:
        geometry.COAX.update(connector="auto", ports=1, flange=None, custom=None)
    assert (g.coax.con.flange, g.coax.con.spacing) == (flange, spacing)
    assert g.coax_holes[0]["fix"][2] == pytest.approx((spacing / 2, spacing / 2))
    assert not probe.flange_check(probe.flange_of("N", variant), probe.CONNECTORS["N"].ptfe_diam)


def test_custom_flange_from_the_datasheet():
    cu = {"flange": 22.2, "spacing": 17.5, "fix_hole": 3.2, "tap_drill": 2.5, "screw": "M3"}
    geometry.COAX.update(connector="N", ports=1, flange=probe.CUSTOM, custom=cu)
    try:
        g = geometry.build("w2imu", 2.32, fD=0.6)
        bad = geometry.COAX.update(custom={**cu, "spacing": 21.0}) or geometry.build("w2imu", 2.32, fD=0.6)
    finally:
        geometry.COAX.update(connector="auto", ports=1, flange=None, custom=None)
    assert g.coax.con.spacing == 17.5 and g.coax_holes[0]["fix_diam"] == 3.2
    assert any("bordo della flangia" in w for w in probe.check_feed(bad, bad.coax))
    # a variant of the other connector falls back to the default flange of the one in use
    assert probe.design(5.76, 40.0, "SMA", flange="17.5").con.flange == 12.7


@pytest.mark.parametrize("ports,sym_used", [(1, 1), (2, 1)])
def test_openems_model_is_fed_by_the_coaxial_probe(tmp_path, ports, sym_used):
    """openEMS: backshort disc, probe wire(s) and a 50 Ω lumped port instead of the TE11 guide port."""
    from feedlab import openems_sim
    geometry.COAX.update(connector="N", ports=ports)
    try:
        g = geometry.build("w2imu", 2.32, fD=0.6)
    finally:
        geometry.COAX.update(connector="auto", ports=1)
    cx = openems_sim.geometry_payload(g)["coax"]
    assert cx["probe_z"] == pytest.approx([h["z"] for h in g.coax_holes]) and cx["angles"] == [0.0, 90.0][:ports]
    assert cx["probe_len"] == pytest.approx(g.coax.probe_len) and cx["z0_ohm"] == 50.0
    assert cx["backshort_t"] == g.params["flange_thickness"] and 0 < cx["gap"] < cx["probe_len"]
    src = openems_sim.make_deep_script(g, tmp_path, openems_sim.DeepConfig(symmetry=4)).read_text()
    assert "AddLumpedPort" in src and "backshort disc" in src
    assert openems_sim.effective_symmetry(g, 4) == sym_used
    bare = geometry.build("w2imu", 10.368, fD=0.6)                     # FeedLab band: no coax, TE11 as before
    assert openems_sim.geometry_payload(bare)["coax"] == {} and openems_sim.effective_symmetry(bare, 4) == 4


def test_otoshi_mesh_formula():
    # T. Y. Otoshi, square mesh: attenuation 20·log10(λ / (2 g ln(1/(1 − e^(−πd/g))))) → 1/2" mesh, 1 mm wire,
    # 23 cm ≈ 15.6 dB (about 3% of the power goes through)
    t = reflector.mesh_transmission_db(12.7, 1.0, wavelength_mm(1.296))
    assert 14 < t < 17
    assert reflector.mesh_transmission_db(6.35, 1.0, 230) > t                  # smaller holes leak less


def test_rxchain_kb2sa_values():
    from feedlab import rxchain
    assert abs(rxchain.isolation_noise_K(14) - 11.5) < 0.5                     # KB2SA §8.6: 14 dB → ≈ 12 K
    assert rxchain.isolation_noise_K(None) == 0
    assert abs(rxchain.loss_noise_K(0.1) - 6.8) < 0.2                           # 0.1 dB → ≈ 7 K
    assert 0.8 < rxchain.gt_cost_of_loss_db(0.1, 12.0, 15.0) < 1.1              # KB2SA §5.2: ≈ 1 dB on a quiet system
    s = rxchain.Struts(4, 25, "metal")
    assert 2.0 < s.noise_K(1900) < 5.0                                          # ≈ 3 K on 1.9 m (KB2SA §6.4)
    assert rxchain.Struts(4, 25, "fiberglass").noise_K(1900) < 0.5
    assert 0.9 < s.efficiency(1900) < 1.0
    x = rxchain.extras(wizard.dish_from_prime(3000, 0.4), {"iso_db": 20.0}, ports=2)
    assert x["struts_n"] == 4 and x["port_iso_db"] == 20.0
    assert rxchain.extras(wizard.dish_from_prime(3000, 0.4), None, ports=1)["port_iso_db"] is None


def test_rxchain_lowers_gt():
    from feedlab import explore, noise
    base = dict(dish_kind="prime", D_mm=3000, fD=0.4, t_rx_K=noise.receiver_temp(0.3))
    r0 = explore.evaluate("w2imu", 1.296, explore.Scenario(**base), with_s11=False)
    r1 = explore.evaluate("w2imu", 1.296, explore.Scenario(**base, mesh_mm=12.7, wire_mm=1.0, struts_n=4,
                                                           strut_w_mm=25, strut_mat="metal", port_iso_db=14),
                          with_s11=False)
    assert r1.g_over_t < r0.g_over_t - 0.5 and r1.tsys["iso"] > 10 and r1.tsys["struts"] > 0


def test_focus_scan_rx_differs_from_tx():
    import math
    from feedlab import deep_analysis as da, patterns
    p = patterns.cosq_pattern(3.6)                                              # ≈ −11 dB at the rim of f/D 0.6
    d = da.DishSpec(kind="prime", D_mm=1900, fD=0.6)
    fo = da.focus_scan(p, 1.296, d, da.phase_center(p, 0.6, wavelength_mm(1.296), 0)["d_lambda"])
    assert not fo["edge"]
    assert fo["best_rx_mm"] < fo["best_tx_mm"]                                  # RX: closer to the dish, less spill
    assert fo["tx_drop_10mm_db"] >= 0 and fo["rx_cost_at_tx_db"] >= 0
    assert all(math.isfinite(v) for v in fo["gain_fit"])


def test_fit_parabola_from_points():
    f = 1200.0
    pts = [(r, 1500 ** 2 / (4 * f) - r * r / (4 * f)) for r in (0, 300, 600, 900, 1200, 1450)]
    fit = wizard.fit_parabola(pts)
    assert abs(fit["f_mm"] - f) < 0.5 and fit["rms_mm"] < 1e-6
    noisy = [(r, h + (1.0 if i % 2 else -1.0)) for i, (r, h) in enumerate(pts)]
    assert abs(wizard.fit_parabola(noisy)["f_mm"] - f) < 30 and wizard.fit_parabola(noisy)["rms_mm"] > 0.5
    with pytest.raises(ValueError):
        wizard.fit_parabola([(0, 10), (100, 9)])


def test_kb2sa_feed_dimensions():
    lam = wavelength_mm(1.296)
    g = geometry.build("kb2sa", 1.296, fD=0.35)
    p = g.params
    assert p["rings"] == 1 and abs(p["horn_diam"] - 200) < 2                    # KB2SA §8: horn Ø 200 mm
    assert abs(p["horn_diam"] + 2 * (p["wall"] + p["ring_width"]) - 460) < 2    # choke Ø 460 mm (inner)
    assert abs(p["ring_depth"] - 110) < 2 and abs(p["ring_setback"] - 0.13 * lam) < 0.1
    assert "kb2sa" in [c.kind for c in wizard.recommend(wizard.dish_from_prime(1900, 0.35), 1.296, quick_sim=False)]


@pytest.mark.parametrize("kind", ["ve4ma", "chaparral", "kb2sa"])
def test_choke_sweep_parameters_for_openems(kind):
    from feedlab import explore
    assert kind not in explore.TUNABLE                                         # no fast model: the Lab says so
    g = geometry.build(kind, 1.296, fD=0.35)
    for k, _, _ in explore.OEMS_TUNABLE[kind]:
        v = float(g.params[explore.PARAM_FROM_GEOM[k]])
        g2 = geometry.build(kind, 1.296, fD=0.35, **{k: v * 1.1})
        assert abs(float(g2.params[explore.PARAM_FROM_GEOM[k]]) - v * 1.1) < 1e-6


@pytest.mark.parametrize("kind,fD", [("w2imu", 0.6), ("ve4ma", 0.4), ("chaparral", 0.35), ("kb2sa", 0.35)])
@pytest.mark.parametrize("f", [7.5, 8.4, 9.5])
def test_free_frequency_up_to_9500_mhz(kind, fD, f):
    """Ivan 4/12/2026: any frequency up to 9.5 GHz (e.g. 8400 MHz), still sheet metal and coaxial output."""
    assert F_MIN_GHZ <= f <= F_MAX_GHZ
    g = geometry.build(kind, f, fD=fD)
    assert g.params["wall"] == geometry.wall_default(f) == 2.5
    assert g.coax is not None and g.coax.connector == "SMA"
