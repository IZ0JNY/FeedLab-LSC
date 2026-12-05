"""FeedLab LSCX: one working elevation for the app, the dish in the 3D at that elevation, and the openEMS / CST
scripts that give T antenna and G/T at it by the ANTC method of Bill KB2SA (Ivan, 2026-12-05)."""
import importlib.util
import io
import json
import math
import subprocess
import sys
import zipfile

import numpy as np
import pytest

from feedlab import deep_analysis, dish_fullwave, elevation, explore, geometry, modematch, noise, openems_sim, sim_export
from feedlab.waveguide import wavelength_mm


def _beam(theta, phi, hpbw=8.0, axis_deg=180.0, floor=1e-3):
    TH, PH = np.meshgrid(np.radians(theta), np.radians(phi), indexing="ij")
    off = np.degrees(np.abs(TH - math.radians(axis_deg)))
    a = 10 ** (-3 / 20 * (off / (hpbw / 2)) ** 2) + floor * (1 + np.cos(PH) ** 2)   # spillover not symmetric
    return a * np.cos(PH), -a * np.sin(PH)


def test_shared_elevation_widgets():
    S = {}
    assert elevation.get(S) == 30.0
    elevation.prime(S, "w3d")
    assert S["w3d"] == 30
    S["w3d"] = 12
    elevation.changed(S, "w3d")                       # moved in the 3D...
    assert S["lab_scenario"]["elev_deg"] == 12.0
    elevation.prime(S, "lab_sc_elev")                 # ...the Laboratory follows
    elevation.prime(S, "da_el", 1, 90)
    assert S["lab_sc_elev"] == 12 and S["da_el"] == 12
    elevation.put(S, 0)
    elevation.prime(S, "da_el", 1, 90)
    assert S["da_el"] == 1                            # within the widget's range
    S["lab_scenario"]["nf_db"] = 0.4
    elevation.put(S, 95)
    assert S["lab_scenario"] == {"elev_deg": 90.0, "nf_db": 0.4}     # the rest of the scenario stays


@pytest.fixture
def kb2sa():
    geometry.COAX.update(connector="N", ports=2)
    try:
        yield geometry.build("kb2sa", 1.296, fD=0.35)
    finally:
        geometry.COAX.update(connector="auto", ports=1)


@pytest.mark.parametrize("el", [0, 30, 90])
def test_3d_at_elevation(kb2sa, el):
    dp = openems_sim.dish_payload(kb2sa, 1900, 0.35, -65.0, 4, 20.0, "metal")
    fig = dish_fullwave.model_figure(kb2sa, dp, elev_deg=el)
    names = [t.name for t in fig.data]
    for n in ("parabola", "fascio principale", "spillover (oltre il bordo)", "terreno (290 K)"):
        assert n in names
    beam = next(t for t in fig.data if t.name == "fascio principale")
    v = np.stack([beam.x, beam.y, beam.z], 1)
    d = v[-64:].mean(0) - v[:64].mean(0)             # last ring minus first ring: the beam axis
    ang = math.degrees(math.atan2(d[2], d[0]))
    assert abs(ang - el) < 4                          # the beam points at the elevation
    dish = next(t for t in fig.data if t.name == "parabola")
    assert min(dish.z) > 0                            # never under the ground
    sp = next(t for t in fig.data if (t.name or "").startswith("spillover"))
    hot = np.mean(np.asarray(sp.intensity) < 0)       # the part of the spillover that looks at the ground
    # prime focus: the feed looks down at the dish, so the spillover goes more and more to the ground as the dish
    # rises (horizon: about half, zenith: all of it, 12° under the horizon for f/D 0.35)
    assert {0: 0.4 < hot < 0.6, 30: 0.5 < hot < 0.7, 90: hot == 1.0}[el]
    assert sp.meta is None                            # no helper data left in the figure
    txt = [t.text[0] for t in fig.data if getattr(t, "mode", None) == "text"]
    assert f"<b>{el}°</b>" in txt
    assert fig.layout.scene.zaxis.range[0] == 0.0     # fixed box: same zoom at every elevation


def test_fast_elevation_curve():
    geo = geometry.build("w2imu", 1.296, fD=0.4)
    f = 1.296
    r = modematch.simulate(geo.staircase(wavelength_mm(f) / 20), [f], n_modes=10)
    pat = modematch.aperture_pattern(r, 0, f, n_rho=28, n_phi=32, n_theta=181)
    sc = explore.Scenario("prime", 1900, 0.4, 30, noise.receiver_temp(0.3), 0.05, 290, 0.5, 0.1)
    base, rows = explore.elevation_curve("w2imu", f, sc, geo, pat, range(0, 91, 10))
    at30 = next(x for x in rows if x["elev"] == 30)
    assert abs(at30["t_ant"] - base.t_ant) < 1e-9 and abs(at30["g_over_t_db"] - base.g_over_t) < 1e-9
    assert rows[0]["t_ant"] > 3 * rows[3]["t_ant"]    # on the horizon half the beam is in the ground


def _load_script(tmp_path, geo, antc):
    dp = openems_sim.dish_payload(geo, 1900, 0.35, -65.0, 4, 20.0, "metal")
    import dataclasses
    cfg = dataclasses.replace(openems_sim.DeepConfig(), dish=dp, antc=antc, **openems_sim.DISH_FF)
    p = openems_sim.make_deep_script(geo, tmp_path, cfg)
    spec = importlib.util.spec_from_file_location("feedlab_sim_test", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.HERE = str(tmp_path)
    return m


def test_openems_script_antc_matches_feedlab(kb2sa, tmp_path):
    antc = openems_sim.antc_payload(25.0, nf_db=0.3, line_loss_db=0.1, rms_mm=0.5)
    m = _load_script(tmp_path, kb2sa, antc)
    th, ph = np.arange(0, 180.25, 0.5), np.arange(0, 360, 2.0)
    Et, Ep = _beam(th, ph, 8.0, 180.0)
    Et, Ep = Et * 50, Ep * 50
    sph = dict(theta=th.tolist(), phi=ph.tolist(), Et_re=Et.real.tolist(), Et_im=Et.imag.tolist(),
               Ep_re=Ep.real.tolist(), Ep_im=Ep.imag.tolist(), Pacc=1.0)
    rep = m.antc_report(sph, s21_db=-22.0)
    df = dish_fullwave.dish_frame(deep_analysis.Sphere(1.296, th, ph, Et, Ep, Prad=float("nan"), Pacc=1.0))
    ref = dish_fullwave.gt_vs_elevation(df, 1900.0, [25.0, 0.0, 90.0], "antc", 90.0, 0.3, 0.1, 0.5, 22.0)
    r25 = ref["rows"][0]
    assert abs(rep["t_ant_K"] - r25["t_ant"]) < 0.05
    assert abs(rep["t_sys_K"] - r25["t_sys"]) < 0.05
    assert abs(rep["g_over_t_db"] - r25["g_over_t_db"]) < 0.005
    assert abs(rep["gain_dbi"] - ref["gain_dbi"]) < 0.005
    assert abs(rep["curve"][0]["t_ant_K"] - ref["rows"][1]["t_ant"]) < 0.05
    csv = (tmp_path / "gt_vs_elevation.csv").read_text().splitlines()
    assert csv[0] == "elev_deg,t_ant_K,t_sys_K,g_over_t_dB" and len(csv) == 47
    # --antc --elev: again from results.json, without the simulation
    (tmp_path / "results.json").write_text(json.dumps({"sphere": sph, "antc": {"s21_db": -22.0}}))
    m.C["antc"]["elev_deg"] = 90.0
    m.antc_only(None)
    out = json.loads((tmp_path / "results.json").read_text())
    assert abs(out["antc"]["t_ant_K"] - ref["rows"][2]["t_ant"]) < 0.05 and out["antc"]["s21_db"] == -22.0


def test_openems_zip_and_cst_zip_at_elevation(kb2sa, tmp_path):
    dp = openems_sim.dish_payload(kb2sa, 1900, 0.35, -65.0, 4, 20.0, "metal")
    antc = openems_sim.antc_payload(18.0, 0.3, 0.1, 0.5)
    z = zipfile.ZipFile(io.BytesIO(sim_export.openems_zip(kb2sa, 10, 40, 3, dish=dp, antc=antc)))
    script = next(n for n in z.namelist() if n.endswith(".py"))
    src = z.read(script).decode()
    compile(src, script, "exec")
    cfg = json.loads(z.read("feed.json"))["config"]
    assert cfg["antc"]["elev_deg"] == 18.0 and len(cfg["antc"]["profile_K"]) == 181
    readme = z.read("LEGGIMI_README.txt").decode()
    assert "18 gradi" in readme and "--antc --elev" in readme
    # feed alone: nothing about the elevation
    z0 = zipfile.ZipFile(io.BytesIO(sim_export.openems_zip(kb2sa, 10, 40, 3)))
    assert "antc" not in z0.read("LEGGIMI_README.txt").decode().lower()

    zc = zipfile.ZipFile(io.BytesIO(sim_export.cst_zip(kb2sa, 10, 40, 3, dish=dp, antc=antc)))
    assert "antc_feedlab.py" in zc.namelist()
    (tmp_path / "antc_feedlab.py").write_bytes(zc.read("antc_feedlab.py"))
    # a CST far field of the whole antenna, beam to -z as the FeedLab macro builds it (1° grid, gain in dBi)
    th, ph = np.arange(0.0, 181.0), np.arange(0.0, 360.0)
    Et, Ep = _beam(th, ph, 8.0, 180.0)
    P = np.abs(Et) ** 2 + np.abs(Ep) ** 2
    w = noise._sphere_weights(th, ph)
    D = 4 * math.pi * P / (P * w).sum()
    T, PH = np.meshgrid(th, ph, indexing="ij")
    lines = ["Theta [deg.]  Phi   [deg.]  Abs(Gain)[dBi   ]", "-" * 40]
    for j in range(len(ph)):
        for i in range(len(th)):
            lines.append("%8.3f %8.3f %12.4f" % (th[i], ph[j], 10 * math.log10(D[i, j])))
    ff = tmp_path / "farfield.txt"
    ff.write_text("\n".join(lines) + "\n")
    out = subprocess.run([sys.executable, "-I", str(tmp_path / "antc_feedlab.py"), str(ff)], cwd=tmp_path,
                         capture_output=True, text=True, check=True).stdout
    assert "@ 18 deg" in out
    t_script = float(out.split("T antenna ")[1].split(" K")[0])
    # FeedLab's own reader (CST upload in ④ Results) turns the beam too and gives the same T antenna
    rd = dish_fullwave.read_cst_farfield(ff.read_text())
    assert rd["flipped"] and rd["theta"][np.unravel_index(np.argmax(rd["value"]), rd["value"].shape)[0]] == 0.0
    t_app = dish_fullwave.antenna_temp_curve(rd["theta"], rd["phi"], rd["value"], [18.0])[0]
    assert abs(t_script - t_app) < 0.1
    assert len((tmp_path / "gt_vs_elevation.csv").read_text().splitlines()) == 47
