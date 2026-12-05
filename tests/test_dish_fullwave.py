"""FeedLab LSCX: feed + dish in one openEMS model (Bill KB2SA), CST macro with dish and coax ports, antenna
temperature against elevation from the whole pattern (ANTC method)."""
import math

import numpy as np
import pytest

from feedlab import deep_analysis, dish_fullwave, geometry, noise, openems_sim, sim_export


@pytest.fixture
def kb2sa_2p():
    geometry.COAX.update(connector="N", ports=2)
    try:
        yield geometry.build("kb2sa", 1.296, fD=0.35)
    finally:
        geometry.COAX.update(connector="auto", ports=1)


def _beam(theta, phi, hpbw=8.0, pol="x", axis_deg=0.0):
    """Gaussian beam towards theta = axis_deg (0 or 180), linear polarisation; returns (Et, Ep) on the grid."""
    TH, PH = np.meshgrid(np.radians(theta), np.radians(phi), indexing="ij")
    off = np.degrees(np.abs(TH - math.radians(axis_deg)))
    a = 10 ** (-3 / 20 * (off / (hpbw / 2)) ** 2) + 1e-4
    # x-polarised field projected on theta/phi (Ludwig 3)
    if pol == "x":
        return a * np.cos(PH), -a * np.sin(PH)
    return a * np.sin(PH), a * np.cos(PH)


def test_antc_profile_and_isotropic():
    prof = noise.brightness_profile("antc")
    assert len(prof) == 181 and prof[0] == 3.0 and prof[90] == 170.0 and prof[180] == 290.0
    th, ph = np.arange(0, 180.5, 1.0), np.arange(0, 360, 5.0)
    iso = np.ones((len(th), len(ph)))
    t = noise.antenna_temp_pattern(th, ph, iso, 45.0, prof)
    # half the sphere sky (≈ 6 K), half ground (290 K), whatever the pointing
    assert 145 < t < 160
    assert abs(noise.antenna_temp_pattern(th, ph, iso, 5.0, prof) - t) < 1.0


def test_narrow_beam_against_elevation():
    th, ph = np.arange(0, 180.25, 0.5), np.arange(0, 360, 2.0)
    Et, Ep = _beam(th, ph, 6.0)
    P = np.abs(Et) ** 2 + np.abs(Ep) ** 2
    ts = [noise.antenna_temp_pattern(th, ph, P, el) for el in (90, 30, 10, 0)]
    assert ts[0] < 6 and ts[1] < 10 and ts[2] < ts[3]
    assert 130 < ts[3] < 200            # beam on the horizon: half ground, half the horizon
    feedlab_sky = noise.brightness_profile("feedlab", 1.296, 0.05)
    assert feedlab_sky[0] < 10 and feedlab_sky[-1] == 290.0


def test_sphere_weights_uneven_theta():
    th = np.concatenate([np.arange(0, 20, 0.25), np.arange(20, 180.1, 2.0)])
    w = noise._sphere_weights(th, np.arange(0, 360, 5.0))
    assert abs(w.sum() - 4 * math.pi) < 1e-9


def _sphere(theta, phi, Et, Ep, pacc=1.0):
    return deep_analysis.Sphere(1.296, theta, phi, Et, Ep, Prad=float("nan"), Pacc=pacc)


def test_dish_frame_turns_the_beam():
    th, ph = np.arange(0, 180.25, 0.5), np.arange(0, 360, 2.0)
    Et, Ep = _beam(th, ph, 8.0, "x", axis_deg=180.0)          # script frame: beam to -z
    df = dish_fullwave.dish_frame(_sphere(th, ph, Et, Ep))
    P = df.power()
    i, j = np.unravel_index(int(np.argmax(P)), P.shape)
    assert df.theta[i] == 0.0
    ang, co, cr = df.plane_cut(0.0)
    assert np.abs(co).max() > 100 * np.abs(cr).max()          # still x-polarised
    m = dish_fullwave.cut_metrics(df, 0.0)
    assert abs(m["hpbw_deg"] - 8.0) < 0.3 and abs(m["squint_deg"]) < 0.3


def test_hybrid_gives_circular():
    th, ph = np.arange(0, 180.25, 0.5), np.arange(0, 360, 2.0)
    df1 = dish_fullwave.dish_frame(_sphere(th, ph, *_beam(th, ph, 8.0, "x", 180.0)))
    df2 = dish_fullwave.dish_frame(_sphere(th, ph, *_beam(th, ph, 8.0, "y", 180.0)))
    c = dish_fullwave.combine_cp(df1, df2, "R")
    ER, EL = c.circular()
    ar = dish_fullwave.axial_ratio_db(ER, EL)
    assert ar[0, 0] < 0.1
    # the other sense of the hybrid gives the other hand
    c2 = dish_fullwave.combine_cp(df1, df2, "L")
    ER2, EL2 = c2.circular()
    assert (np.abs(ER[0, 0]) > 10 * np.abs(EL[0, 0])) != (np.abs(ER2[0, 0]) > 10 * np.abs(EL2[0, 0]))


def test_gt_vs_elevation_rows():
    th, ph = np.arange(0, 180.25, 0.5), np.arange(0, 360, 2.0)
    Et, Ep = _beam(th, ph, 8.0, "x", 180.0)
    df = dish_fullwave.dish_frame(_sphere(th, ph, Et * 50, Ep * 50, pacc=1.0))
    g = dish_fullwave.gt_vs_elevation(df, 1900.0, [5, 30, 90], nf_db=0.3)
    t = [r["t_ant"] for r in g["rows"]]
    assert t[0] > t[1] > t[2] and g["rows"][2]["g_over_t_db"] > g["rows"][0]["g_over_t_db"]


def test_openems_script_with_dish(kb2sa_2p, tmp_path):
    geo = kb2sa_2p
    dp = openems_sim.dish_payload(geo, 1900, 0.35, -65.0, 4, 20.0, "metal")
    assert dp["f"] == pytest.approx(665.0) and dp["z_focus"] == pytest.approx(geo.z_aperture - 65.0)
    assert dp["struts"]["n"] == 4
    base = openems_sim.DeepConfig(f_lo=1.23, f_hi=1.36)
    cfg = openems_sim.DeepConfig(f_lo=1.23, f_hi=1.36, dish=dp, excite_port=2, **openems_sim.DISH_FF)
    e0, e1 = openems_sim.mesh_estimate(geo, base), openems_sim.mesh_estimate(geo, cfg)
    assert e1["cells"] > 2 * e0["cells"]
    p = openems_sim.make_deep_script(geo, tmp_path, cfg)
    src = p.read_text()
    compile(src, str(p), "exec")
    assert '"dish"' in src and "AddMetal(\"dish\")" in src and "--port" in src and "s21_re" in src
    # no dish: the feed alone, as before
    assert openems_sim.dish_payload(geo, 1900, 0.35, 0.0)["struts"] == {}


def test_cst_macro_coax_and_dish(kb2sa_2p):
    geo = kb2sa_2p
    dp = openems_sim.dish_payload(geo, 1900, 0.35, -65.0, 4, 20.0, "metal")
    m = sim_export.cst_macro(geo, dish=dp)
    assert m.count("With DiscretePort") == 2 and "With Port" not in m
    assert "dish:paraboloid" in m and m.count("define cylinder: struts:") == 4
    assert "WCS.ActivateWCS \"\"global\"\"" in m
    # feed alone: no dish, still the coax ports
    m0 = sim_export.cst_macro(geo)
    assert "paraboloid" not in m0 and m0.count("With DiscretePort") == 2


def test_cst_farfield_old_and_new_layouts():
    """CST 2008 export (θ fastest, dBi) and the newer layout (Abs(Dir.), φ fastest, 0-360) read the same."""
    th, ph = np.arange(0.0, 181.0, 5.0), np.arange(0.0, 360.0, 5.0)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    D = 10 * np.log10(np.maximum(np.cos(np.radians(TH)), 0) ** 8 * 400 + 1e-3)
    old = ["Theta [deg.]    Phi [deg.]     Dir.Abs [dBi  ]", "-" * 40]
    old += ["%g %g %.6e" % (t, p, D[i, j]) for j, p in enumerate(ph) for i, t in enumerate(th)]
    ph360 = np.append(ph, 360.0)
    new = [" Theta [deg.]  Phi   [deg.]  Abs(Dir.)[dBi   ]   Abs(Theta)[dBi   ]  Phase(Theta)[deg.]", "-" * 60]
    new += ["%g %g %.6e 0 0" % (t, p, D[i, j % len(ph)]) for i, t in enumerate(th) for j, p in enumerate(ph360)]
    a = dish_fullwave.read_cst_farfield("\n".join(old))
    b = dish_fullwave.read_cst_farfield("\r\n".join(new))
    assert a["value"].shape == b["value"].shape == (len(th), len(ph))
    assert np.allclose(a["value"], b["value"]) and abs(10 * np.log10(a["value"].max()) - D.max()) < 1e-6
    lin = dish_fullwave.read_cst_farfield("\n".join(["Theta Phi Gain"] + [
        "%g %g %.6e" % (t, p, 10 ** (D[i, j] / 10)) for j, p in enumerate(ph) for i, t in enumerate(th)]))
    assert lin["quantity"] == "gain" and np.allclose(lin["value"], a["value"])
