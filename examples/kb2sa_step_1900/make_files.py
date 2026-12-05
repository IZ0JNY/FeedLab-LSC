"""Builds the files of this folder from the two openEMS runs of Bill KB2SA's STEP model
(fdtd/results/step_kb2sa_1p9m_100cpl_p*_results.json):
    python examples/kb2sa_step_1900/make_files.py [results_dir]"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from feedlab import deep_analysis, dish_fullwave

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RES = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "fdtd" / "results"
TAG = "step_kb2sa_1p9m_100cpl_a24_e40_p{}_results.json"
NAME = "openEMS_KB2SA_STEP_1900mm"

runs = {p: deep_analysis.load(RES / TAG.format(p)) for p in (1, 2) if (RES / TAG.format(p)).exists()}
ana = {p: dish_fullwave.analyze(runs[p], runs.get(3 - p)) for p in runs}
for p in runs:
    (OUT / f"{NAME}_port{p}_farfield_CST.txt").write_text(dish_fullwave.write_cst_farfield(ana[p]["field"]))

f = runs[1].freq_ghz
s = {p: (runs[p].s11_db, 20 * np.log10(np.abs(runs[p].s21) + 1e-15)) for p in runs}
with open(OUT / f"{NAME}_S11_S21.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["f_GHz", "S11_dB_port1", "S21_dB_port1"] + (["S22_dB_port2", "S12_dB_port2"] if 2 in runs else []))
    for i, fi in enumerate(f):
        row = [s[1][0][i], s[1][1][i]] + ([s[2][0][i], s[2][1][i]] if 2 in runs else [])
        w.writerow([f"{fi:.5f}"] + [f"{v:.2f}" for v in row])

elev = list(range(0, 91, 5))
gt = {p: dish_fullwave.gt_vs_elevation(ana[p]["field"], 1900.0, elev, nf_db=0.3, iso_db=ana[p].get("iso_f0_db"))
      for p in runs}
with open(OUT / f"{NAME}_GT_vs_elevation.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    hdr = ["elevation_deg"]
    for p in runs:
        hdr += [f"T_ant_K_port{p}", f"T_sys_K_port{p}", f"G/T_dB_port{p}"]
    w.writerow(hdr)
    for k, e in enumerate(elev):
        row = [f"{e:.0f}"]
        for p in runs:
            x = gt[p]["rows"][k]
            row += [f"{x['t_ant']:.1f}", f"{x['t_sys']:.1f}", f"{x['g_over_t_db']:.2f}"]
        w.writerow(row)

summary = {}
for p in runs:
    a = ana[p]
    cp = {k: {kk: round(vv, 2) for kk, vv in v.items() if kk in ("ar_axis_db", "gain_co_dbi", "xpd_db")}
          for k, v in a["cp"].items()}
    band = (f > 0.98 * 1.296) & (f < 1.02 * 1.296)
    summary[p] = {"gain_dbi": a["gain_dbi"], "eta_ap": a["eta_ap"], "s11_f0_db": a["s11_f0_db"],
                  "s11_band_max_db": float(s[p][0][band].max()), "iso_f0_db": a.get("iso_f0_db"),
                  "iso_band_min_db": float(-s[p][1][band].max()), "E": a["E"], "H": a["H"], "cp": cp,
                  "gt": {r["elev"]: {"t_ant": r["t_ant"], "g_over_t_db": r["g_over_t_db"]} for r in gt[p]["rows"]},
                  "mesh": runs[p].raw.get("mesh") if hasattr(runs[p], "raw") else None}
(OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
for p, v in summary.items():
    print(p, json.dumps({k: v[k] for k in ("gain_dbi", "eta_ap", "s11_f0_db", "s11_band_max_db", "iso_f0_db",
                                           "iso_band_min_db", "cp")}, default=lambda x: round(float(x), 2)))
    print("  E", {k: round(x, 2) for k, x in v["E"].items()}, "H", {k: round(x, 2) for k, x in v["H"].items()})
    print("  GT", {e: (round(x["t_ant"], 1), round(x["g_over_t_db"], 2)) for e, x in v["gt"].items() if e in (10, 30, 90)})
