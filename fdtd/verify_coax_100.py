"""FeedLab LSCX: openEMS model with the coaxial input (backshort + SMA probe + 50 Ω lumped port) at 100 cells/λ,
W2IMU at 5.76 GHz, f/D 0.6, against the same horn fed by its circular guide (TE11 port, quarter model):
S11 seen from the connector and dish efficiency -> fdtd/results/coax_verify_100cpl.json.
COAX_CPL (default 100) for a quicker check; the coax model is always full (no symmetry wall)."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from feedlab import efficiency, geometry, openems_sim  # noqa: E402

HERE = Path(__file__).resolve().parent
F0, FD = 5.76, 0.6
CPL = int(os.environ.get("COAX_CPL", "100"))
out_p = HERE / "results" / "coax_verify_100cpl.json"
out = json.loads(out_p.read_text()) if out_p.exists() else {}
for tag, con, sym in (("coax_sma", "SMA", 1), ("te11_guide", None, 4)):
    geometry.COAX.update(connector=con, ports=1)            # None = no coaxial input: bare horn, TE11 port
    geo = geometry.build("w2imu", F0, fD=FD)
    geometry.COAX.update(connector="auto", ports=1)
    cfg = openems_sim.DeepConfig(f_lo=0.95 * F0, f_hi=1.05 * F0, cells_per_lambda=CPL, symmetry=sym, sphere=False,
                                 ff_freqs=[F0], n_freq=41, label=tag)
    print(tag, "estimate", openems_sim.mesh_estimate(geo, cfg), flush=True)
    d = HERE / "runs" / f"{tag}_{CPL}cpl"
    d.mkdir(parents=True, exist_ok=True)
    s = openems_sim.make_deep_script(geo, d, cfg, name="sim.py")
    t0 = time.time()
    with open(d / "sim.log", "w") as fh:
        subprocess.run([sys.executable, "-u", s.name], cwd=d, stdout=fh, stderr=subprocess.STDOUT, check=True)
    r = openems_sim.load_results(d / "results.json")
    e = efficiency.dish_efficiency(r["pattern"], FD)
    import numpy as np
    s11 = 20 * np.log10(np.abs(r["s11"]) + 1e-15)
    lau = getattr(geo, "coax", None)
    out[f"{tag} {CPL}cpl"] = dict(minutes=(time.time() - t0) / 60, freq_ghz=r["freq_ghz"].tolist(), s11_db=s11.tolist(),
                                  s11_f0_db=float(np.interp(F0, r["freq_ghz"], s11)), s11_min_db=float(s11.min()),
                                  f_s11_min_ghz=float(r["freq_ghz"][int(np.argmin(s11))]),
                                  eta=float(e.total), spillover=float(e.spillover), illumination=float(e.illumination),
                                  Dmax_dbi=float(r["Dmax_dbi"]),
                                  probe=dict(z=lau.probe_z, length=lau.probe_len, diam=lau.probe_diam) if lau else None)
    out_p.parent.mkdir(exist_ok=True)
    out_p.write_text(json.dumps(out, indent=1, default=float))
    print(tag, {k: v for k, v in out[f"{tag} {CPL}cpl"].items() if k not in ("freq_ghz", "s11_db")}, flush=True)
