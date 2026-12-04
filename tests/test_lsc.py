"""FeedLab LSC (23/13/9/6 cm): bands, sheet wall, coaxial probe input with the connector holes, custom dish with
wire mesh."""
import math

import pytest

from feedlab import geometry, probe, reflector, wizard
from feedlab.waveguide import F_MAX_GHZ, F_MIN_GHZ, HAM_BANDS_GHZ, wavelength_mm

BANDS = [1.296, 2.32, 2.304, 3.4, 5.76]


def test_bands_and_free_range():
    assert sorted(HAM_BANDS_GHZ.values()) == sorted(BANDS)
    assert (F_MIN_GHZ, F_MAX_GHZ) == (1.2, 6.0)
    assert set(geometry.FEED_TYPES) == {"w2imu", "ve4ma", "chaparral"}


@pytest.mark.parametrize("f", BANDS)
def test_sheet_wall_and_backshort(f):
    assert 1.0 <= geometry.wall_default(f) <= 2.0
    g = geometry.build("ve4ma", f, fD=0.4)
    assert g.params["wall"] == geometry.wall_default(f)
    assert g.params["backshort"] is True and g.params["flange_thickness"] == geometry.backshort_default(f)


@pytest.mark.parametrize("kind,fD", [("w2imu", 0.6), ("ve4ma", 0.4), ("chaparral", 0.35)])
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
    assert (sma.flange, sma.spacing, sma.ptfe_diam, sma.screw) == (12.7, 8.64, 4.1, "M2.5")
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
    assert reflector.mesh_loss_db(3.2, 0.5, lam6) > -0.05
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
