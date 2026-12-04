"""Tab "Measurements vs simulation": file parsing, S11 / pattern / noise comparisons, project file round trip."""
import math

import numpy as np
import pytest

from feedlab import measure, noise, patterns


def _s1p(fmt, unit="GHz"):
    f = np.linspace(23.5, 24.5, 11)
    g = 0.1 * np.exp(1j * np.radians(30.0))
    scale = {"GHz": 1, "MHz": 1e3, "Hz": 1e9}[unit]
    lines = ["! NanoVNA", f"# {unit} S {fmt} R 50"]
    for x in f:
        if fmt == "RI":
            lines.append(f"{x * scale:.6f} {g.real:.6f} {g.imag:.6f}")
        elif fmt == "MA":
            lines.append(f"{x * scale:.6f} {abs(g):.6f} 30")
        else:
            lines.append(f"{x * scale:.6f} {20 * math.log10(abs(g)):.6f} 30")
    return "\n".join(lines)


@pytest.mark.parametrize("fmt,unit", [("RI", "GHz"), ("MA", "MHz"), ("DB", "Hz")])
def test_touchstone_formats(fmt, unit):
    d = measure.parse_touchstone(_s1p(fmt, unit))
    assert d["f_ghz"][0] == pytest.approx(23.5) and d["f_ghz"][-1] == pytest.approx(24.5)
    assert np.allclose(d["s11_db"], -20.0, atol=1e-3)
    assert np.allclose(np.angle(d["s11"], deg=True), 30.0, atol=1e-3)


def test_s2p_takes_s11_and_csv_with_decimal_comma():
    s2p = "# GHz S RI R 50\n10.0 0.1 0 0.9 0 0.9 0 0.1 0\n10.5 0.1 0 0.9 0 0.9 0 0.1 0\n"
    assert np.allclose(measure.parse_touchstone(s2p)["s11_db"], -20.0)
    csv = "frequenza;S11\n10368000000;-18,5\n10400000000;-21,0\n"
    d = measure.parse_touchstone(csv)
    assert d["f_ghz"].tolist() == pytest.approx([10.368, 10.4]) and d["s11_db"].tolist() == [-18.5, -21.0]
    rl = measure.parse_touchstone("10.3,18\n10.4,22\n")             # return loss as positive numbers
    assert rl["s11_db"].tolist() == [-18.0, -22.0]
    with pytest.raises(ValueError):
        measure.parse_touchstone("! nothing\n")


def test_cable_correction():
    assert measure.correct_cable([-20.0, -1.0], 1.0).tolist() == [-18.0, 0.0]


def test_s11_compare_finds_the_resonance_shift():
    f = np.linspace(9.8, 10.9, 221)
    sim = -30 + 20 * ((f - 10.368) / 0.3) ** 2
    meas = -30 + 20 * ((f - 10.30) / 0.3) ** 2
    c = measure.s11_compare(f, meas, f, sim, 10.368)
    assert c["shift_mhz"] == pytest.approx(-68, abs=6)
    assert c["meas_bw15"] is not None and c["sim_bw15"] is not None
    lvl, causes = measure.s11_verdict(c)
    assert lvl in ("buono", "discreto", "scarso")
    same = measure.s11_compare(f, sim, f, sim, 10.368)
    assert same["rms_db"] == pytest.approx(0) and same["shift_mhz"] == pytest.approx(0)
    assert measure.s11_verdict(same) == ("buono", [])
    mono = measure.s11_compare(f, -10 - (f - 9.8) * 10, f, -12 - (f - 9.8) * 10, 10.368)
    assert mono["shift_mhz"] is None                      # minimum at the edge: no resonance to compare
    with pytest.raises(ValueError):
        measure.s11_compare(f, sim, f + 5, sim, 10.368)


def test_pattern_compare_corrects_the_rotator_zero():
    sim = patterns.gaussian_pattern(12.0, 60.0)
    se, _ = sim.db()
    th = np.arange(-90, 91, 2.0)
    meas = np.interp(np.abs(th - 4.0), sim.theta_deg, se) - 7.0          # 4° zero error, absolute dBm
    txt = "\n".join(f"{t:g}; {m:.3f}".replace(".", ",") for t, m in zip(th, meas))
    d = measure.parse_pattern(txt)
    assert d["H"] is None and len(d["theta"]) == len(th)
    c = measure.pattern_compare(d["theta"], d["E"], sim.theta_deg, se, 60.0)
    assert c["offset_deg"] == pytest.approx(4.0, abs=0.3)
    assert c["rms_db"] < 0.3 and abs(c["asym_deg"]) < 1.0
    assert c["w10_meas"] == pytest.approx(c["w10_sim"], rel=0.05)
    assert c["rim_meas_db"] == pytest.approx(-12.0, abs=0.5)
    assert measure.pattern_verdict(c)[0] == "buono"


def test_measured_pattern_gives_the_simulated_efficiency():
    sim = patterns.gaussian_pattern(11.0, 64.0)
    se, sh = sim.db()
    th = np.arange(-120, 121, 2.0)
    cuts = [measure.pattern_compare(th, np.interp(np.abs(th), sim.theta_deg, y), sim.theta_deg, y, 64.0)
            for y in (se, sh)]
    pm = measure.measured_pattern(cuts[0], cuts[1], sim)
    assert measure.amplitude_efficiency(pm, 0.4) == pytest.approx(measure.amplitude_efficiency(sim, 0.4), abs=0.01)


def test_linear_power_levels():
    d = measure.parse_pattern("\n".join(f"{t} {10 ** (-abs(t) / 30):.6g}" for t in range(-60, 61, 10)), True)
    assert d["E"].max() == pytest.approx(0.0) and d["E"][0] == pytest.approx(-20.0, abs=0.01)


def test_noise_inverses():
    t_rx = noise.receiver_temp(1.0)
    y = measure.cold_ground_y_db(40.0, t_rx)
    assert measure.t_ant_from_cold_ground(y, t_rx) == pytest.approx(40.0)
    ysun = noise.sun_noise_expected_db(600, 2.4, 0.66, 24.048, 120.0, hpbw_deg=0.36)
    assert measure.eta_from_sun(ysun, 600, 2.4, 120.0, 0.36) == pytest.approx(0.66)
    assert measure.sun_flux_at(8.8, 300, 600) == pytest.approx(300)
    assert measure.sun_flux_at(15.4, 300, 600) == pytest.approx(600)
    assert 300 < measure.sun_flux_at(10.368, 300, 600) < 600
    assert measure.noise_verdict(0.2, 3.0) == ("buono", [])
    assert measure.noise_verdict(-2.0, 30.0)[0] == "scarso"


def test_far_field_distance():
    assert measure.far_field_distance_m(100.0, 10.368) == pytest.approx(2 * 0.1 ** 2 / (0.299792458 / 10.368), rel=1e-6)


def test_project_keeps_the_measurements():
    from feedlab import app_measure, project
    from feedlab.wizard import Dish
    m = {"s11": {"name": "feed.s1p", "f_ghz": [1.29, 1.30], "s11_db": [-20.0, -22.0], "cable_loss_db": 0.5},
         "pattern": {"text": "0; 0; 0"}, "noise": {"y_sun": 12.3, "nf": 0.6}}
    assert "measurements" in project.INPUT_KEYS
    p = {"inputs": {"f_ghz": 1.296, "feed_kind": "w2imu", "measurements": m,
                    "dish": {"kind": "prime", "D_mm": 1200, "fD": 0.4}}}
    S = {"measurements": {"s11": {"old": 1}}}
    project.apply(S, p)
    app_measure.restore_widgets(S)
    assert S["measurements"] == m
    assert S["meas_y_sun"] == 12.3 and S["meas_nf"] == 0.6 and S["meas_pat_text"] == "0; 0; 0" and S["meas_cable"] == 0.5
    p["inputs"].pop("measurements")
    project.apply(S, p)
    assert S["measurements"] == {}              # a project without measurements does not keep the old ones


def test_sun_flux_lsc_rstn_frequencies():
    v = {1.415: 60, 2.695: 90, 4.995: 140}
    assert measure.sun_flux_interp(2.695, v) == pytest.approx(90)
    assert measure.sun_flux_interp(1.296, v) < 60                    # below 1415 MHz: the 1415-2695 law
    assert 90 < measure.sun_flux_interp(3.4, v) < 140
    assert measure.sun_flux_interp(5.76, v) > 140                    # extended with the 2695-4995 pair
    assert measure.sun_flux_interp(2.32, {2.695: 90}) == 90
