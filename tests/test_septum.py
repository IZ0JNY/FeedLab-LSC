"""Septum feeds (FeedLab LSCX phase 2): designs on every band, septum outline, DXF, openEMS script (run with the fake
openEMS), results with RHCP/LHCP and axial ratio, feed + dish analysis of a septum run."""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from feedlab import openems_septum, septum, septum_cad, septum_results

FAKE = Path(__file__).resolve().parent / "fake_openems"
BANDS = [1.296, 2.304, 2.32, 3.4, 5.76]


@pytest.mark.parametrize("kind", list(septum.SEPTUM_TYPES))
@pytest.mark.parametrize("f", BANDS)
def test_designs_build_without_warnings(kind, f):
    fd = septum.design(kind, f)
    assert not fd.warnings, fd.warnings
    assert fd.steps[0][1] == pytest.approx(fd.size, abs=0.11)
    hs = [h for _, h in fd.steps]
    assert all(hs[i + 1] < hs[i] for i in range(len(hs) - 1))      # lower and lower towards the aperture
    assert 1.1 < fd.f_ghz / fd.cutoff_ghz < 1.6
    assert fd.connector == ("SMA" if f > 5 else "N")
    if kind == "w1ghz":
        assert fd.choke is not None and fd.choke.diam == pytest.approx(1.81 * fd.lam0, abs=0.2)


def test_ok1dfc_matches_his_sheet_at_1296():
    """OK1DFC calculation sheet at 1296 MHz: side 144.9, septum 370.4, feed 602, teeth 18.5/41.2/69.7/113.7."""
    fd = septum.design("ok1dfc", 1.296)
    k = fd.lam0 / 231.481
    assert fd.size == pytest.approx(144.9 * k, abs=0.15)
    assert fd.septum_len == pytest.approx(370.4 * k, abs=0.4)
    assert fd.length == pytest.approx(601.4 * k, abs=0.6)
    assert [h for _, h in fd.steps[1:]] == pytest.approx([113.7 * k, 69.7 * k, 41.2 * k, 18.5 * k], abs=0.15)


def test_outline_is_closed_staircase():
    fd = septum.design("om6aa", 2.32)
    out = fd.septum_outline()
    assert out[0] == (0.0, 0.0) and out[-1] == (0.0, pytest.approx(fd.septum_len))
    # shoelace area = sum of the steps' rectangles
    a = 0.5 * abs(sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1]
                      for i in range(len(out))))
    assert a == pytest.approx(sum(L * h for L, h in fd.steps), rel=1e-6)


def test_dxf_files():
    fd = septum.design("ok1dfc", 1.296)
    for txt in (septum_cad.septum_dxf(fd), septum_cad.development_dxf(fd), septum_cad.back_plate_dxf(fd)):
        assert txt.startswith("0\nSECTION") and txt.rstrip().endswith("EOF")
        lines = txt.splitlines()
        assert len(lines) % 2 == 0                         # group code / value pairs
    s = septum_cad.septum_dxf(fd)
    assert s.count("\nLINE\n") == len(fd.septum_outline())
    d = septum_cad.development_dxf(fd)
    assert d.count("\nCIRCLE\n") == 10                     # 2 connectors x (centre + 4 fixing holes)


def test_flat_pattern_holes_on_the_ports():
    fd = septum.design("om6aa", 1.296)
    dev = septum.sheet_development(fd)
    assert dev["width"] == pytest.approx(math.pi * (fd.size + fd.wall))
    c = [h for h in dev["holes"] if h["role"] == "centre"]
    assert [h["u"] for h in c] == pytest.approx([0.25 * dev["width"], 0.75 * dev["width"]])
    assert all(h["z"] == pytest.approx(fd.probe_z) for h in c)


def test_pdf_drawing():
    pytest.importorskip("matplotlib")
    pdf = septum_cad.drawing_pdf(septum.design("w1ghz", 2.32))
    assert pdf[:4] == b"%PDF" and pdf.count(b"/Type /Page") >= 3


def test_step_and_stl():
    pytest.importorskip("cadquery")
    fd = septum.design("om6aa", 5.76)
    assert b"ISO-10303-21" in septum_cad.step_bytes(fd)[:200]
    assert len(septum_cad.stl_bytes(fd)) > 1000


def _run_fake(tmp_path, feed, cfg, port):
    d = tmp_path / f"p{port}"
    import dataclasses
    s = openems_septum.make_script(feed, d, dataclasses.replace(cfg, excite_port=port), name="sim.py")
    env = dict(os.environ, PYTHONPATH=str(FAKE), FEEDLAB_HOME=str(tmp_path / "h"))
    p = subprocess.run([sys.executable, "-u", s.name], cwd=d, env=env, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    return d / "results.json"


def test_openems_script_runs_and_results_load(tmp_path):
    fd = septum.design("om6aa", 1.296)
    cfg = openems_septum.default_config(fd, cells_per_lambda=20, air_cells_per_lambda=8)
    assert cfg.cells_per_lambda == 20
    assert openems_septum.default_config(fd).cells_per_lambda == 100          # Ivan's rule
    res = _run_fake(tmp_path, fd, cfg, 1)
    d = json.loads(res.read_text())
    assert d["config"]["septum"] is True and d["config"]["symmetry_used"] == 1
    assert d["geometry"]["kind"] == "septum_om6aa" and "s21_re" in d
    m = septum_results.metrics(d)
    assert m["port"] == 1 and m["axis"] and m["sense"] in ("RHCP", "LHCP")
    cuts = septum_results.cp_cuts(d)
    assert cuts["cuts"]


def test_scripts_zip_has_both_ports():
    import io
    import zipfile
    fd = septum.design("ok1dfc", 2.32)
    z = zipfile.ZipFile(io.BytesIO(openems_septum.scripts_zip(fd, openems_septum.default_config(fd))))
    names = z.namelist()
    assert "porta1/sim_septum_ok1dfc.py" in names and "porta2/sim_septum_ok1dfc.py" in names
    assert "run_both.py" in names
    c1 = json.loads(z.read("porta1/feed.json"))["config"]
    c2 = json.loads(z.read("porta2/feed.json"))["config"]
    assert (c1["excite_port"], c2["excite_port"]) == (1, 2)
    compile(z.read("porta1/sim_septum_ok1dfc.py"), "sim.py", "exec")


def test_circular_senses_and_axial_ratio():
    # e^{jωt}: x̂ − jŷ turns from x to y, right hand around +z = RHCP (IEEE); at θ = 0, φ = 0: Eθ = 1, Eφ = −j
    er, el = septum_results.circular(np.array([1.0 + 0j]), np.array([-1j]))
    assert abs(el[0]) < 1e-12 and abs(er[0]) == pytest.approx(math.sqrt(2))
    assert septum_results.axial_ratio_db(np.array([1.0]), np.array([0.0]))[0] == pytest.approx(0.0)
    # θ̂ × φ̂ = r̂ in every direction: on the −z axis (dish beam) the same formula holds
    er2, el2 = septum_results.circular(np.array([1.0 + 0j]), np.array([-1j]), beam_minus_z=True)
    assert abs(el2[0]) < 1e-12


def test_dish_payload_and_partner():
    from types import SimpleNamespace
    from feedlab import dish_fullwave
    fd = septum.design("om6aa", 1.296)
    dp = openems_septum.dish_payload(fd, 1900, 0.35, 0.0)
    assert dp["z_focus"] == pytest.approx(fd.length) and dp["f"] == pytest.approx(665.0)
    g = openems_septum.geometry_payload(fd)
    a = SimpleNamespace(config={"dish": dp, "excite_port": 1, "septum": True}, geometry=g)
    b = SimpleNamespace(config={"dish": dp, "excite_port": 2, "septum": True}, geometry=g)
    assert dish_fullwave.same_model(a, b)


@pytest.mark.parametrize("kind", list(septum.SEPTUM_TYPES))
def test_cst_macro(kind):
    import io
    import zipfile
    from feedlab import cst_septum
    fd = septum.design(kind, 1.296)
    dp = openems_septum.dish_payload(fd, 1900, 0.35, 0.0, 4, 20.0, "metal")
    m = cst_septum.macro(fd, dp)
    assert m.count("define discrete port:") == 2 and "Sub Main" in m and "dish:paraboloid" in m
    assert m.count("define brick: feed:septum_") == len(fd.steps)
    assert ("feed:cup" in m) == (fd.choke is not None)
    z = zipfile.ZipFile(io.BytesIO(cst_septum.cst_zip(fd, dp)))
    assert any(n.endswith(".bas") for n in z.namelist())
