"""FeedLab LSCX: feed + dish in one openEMS model (Bill KB2SA), KB2SA feed (N, two probes) on a prime-focus dish at
1296 MHz, 100 cells/λ in the feed, 20 cells/λ in the air and on the dish. DISH_D (mm, default 1000), DISH_PORT (probe
fed, 1 or 2), DISH_FOCUS (mm from the feed aperture, default −65: KB2SA found the focus 65 mm inside this feed;
FeedLab's fast model does not see the choke). Full results.json -> fdtd/runs/ (artifact), summary -> fdtd/results/dish_kb2sa_D<D>_p<port>.json."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from feedlab import deep_analysis, dish_fullwave, efficiency, geometry, modematch, openems_sim  # noqa: E402
from feedlab.waveguide import wavelength_mm  # noqa: E402

HERE = Path(__file__).resolve().parent
F0, FD = 1.296, 0.35
_args = [a for a in sys.argv[1:] if not a.startswith("--")]      # verify_dish.py [D_mm] [port] [air c/λ] [end dB]
D = float(_args[0] if _args else os.environ.get("DISH_D", "1000"))
PORT = int(_args[1] if len(_args) > 1 else os.environ.get("DISH_PORT", "1"))
CPL = int(os.environ.get("DISH_CPL", "100"))
AIR = int(_args[2] if len(_args) > 2 else os.environ.get("DISH_AIR", "20"))
END = float(_args[3] if len(_args) > 3 else os.environ.get("DISH_END", "40"))
geometry.COAX.update(connector="N", ports=2)
geo = geometry.build("kb2sa", F0, fD=FD)
mm = modematch.simulate(list(geo.staircase()), [F0], n_modes=16)
pat = modematch.aperture_pattern(mm, 0, F0, n_rho=48, n_phi=60, n_theta=361)
pc, _ = efficiency.phase_center_by_efficiency(pat, FD, span_lambda=1.5, step=0.01,
                                             block_diam_ratio=geo.blockage_diameter() / D)
focus_fast = float(pc * wavelength_mm(F0))
focus = float(os.environ.get("DISH_FOCUS", "-65"))
dp = openems_sim.dish_payload(geo, D, FD, focus, 4, 20.0, "metal")
cfg = openems_sim.DeepConfig(f_lo=0.95 * F0, f_hi=1.05 * F0, cells_per_lambda=CPL, air_cells_per_lambda=AIR,
                             ff_freqs=[0.95 * F0, F0, 1.05 * F0], n_freq=81, dish=dp, excite_port=PORT, end_db=END,
                             label=f"kb2sa D{D:g} p{PORT}", **openems_sim.DISH_FF)
est = openems_sim.mesh_estimate(geo, cfg)
print("focus %.1f mm (fast model %.1f), estimate" % (focus, focus_fast), est, flush=True)
if "--estimate" in sys.argv:
    sys.exit(0)
tag = f"dish_kb2sa_D{D:g}_p{PORT}_air{AIR}"
d = HERE / "runs" / f"{tag}_{CPL}cpl"
d.mkdir(parents=True, exist_ok=True)
s = openems_sim.make_deep_script(geo, d, cfg, name="sim.py")
t0 = time.time()
with open(d / "sim.log", "w") as fh:
    subprocess.run([sys.executable, "-u", s.name], cwd=d, stdout=fh, stderr=subprocess.STDOUT, check=True)
r = deep_analysis.load(d / "results.json")
a = dish_fullwave.analyze(r)
gt = dish_fullwave.gt_vs_elevation(a["field"], D, list(range(0, 91, 5)), nf_db=0.3, iso_db=a.get("iso_f0_db"))
out = {k: v for k, v in a.items() if k not in ("field", "s21_db")}
out.update(minutes=(time.time() - t0) / 60, focus_mm=focus, focus_fast_mm=focus_fast, mesh=r.mesh, cells_per_lambda=CPL, air_cells_per_lambda=AIR,
           freq_ghz=r.freq_ghz.tolist(), s11_db=r.s11_db.tolist(),
           s21_db=(20 * __import__("numpy").log10(abs(r.s21) + 1e-15)).tolist() if r.s21 is not None else None,
           gt_vs_elevation=gt, estimate=est)
(HERE / "results").mkdir(exist_ok=True)
(HERE / "results" / f"{tag}.json").write_text(json.dumps(out, indent=1, default=float))
# far field on the 1° grid of ANTC (θ fastest), to check our ANTC against the original Matlab code
ff = dish_fullwave.read_cst_farfield(dish_fullwave.write_cst_farfield(a["field"]))
(HERE / "results" / f"{tag}_farfield.json").write_text(json.dumps(
    {"theta": ff["theta"].tolist(), "phi": ff["phi"].tolist(),
     "dir_abs_dbi": [[round(10 * __import__("math").log10(max(v, 1e-30)), 3) for v in row] for row in ff["value"]]}))
print(tag, {k: out[k] for k in ("gain_dbi", "eta_ap", "s11_f0_db", "minutes")}, out.get("iso_f0_db"), flush=True)
