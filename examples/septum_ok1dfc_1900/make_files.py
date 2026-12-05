"""Builds the files of this folder from the two openEMS runs (fdtd/results/septum_dish_ok1dfc_D1900_fD0.35_p*.json):
    python examples/septum_ok1dfc_1900/make_files.py"""
import csv
import math
from pathlib import Path

import numpy as np

from feedlab import cst_septum, deep_analysis, dish_fullwave, septum
from feedlab import openems_septum as oS

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RES = ROOT / "fdtd" / "results"
TAG = "septum_dish_ok1dfc_D1900_fD0.35_p{}_results.json"

feed = septum.design("ok1dfc", 1.296)
dish = oS.dish_payload(feed, 1900.0, 0.35, 0.0, 4, 20.0, "metal")
(OUT / "OK1DFC_septum_dish_1900mm_CST.zip").write_bytes(cst_septum.cst_zip(feed, dish))

runs = {p: deep_analysis.load(RES / TAG.format(p)) for p in (1, 2)}
ana = {p: dish_fullwave.analyze(runs[p], runs[3 - p]) for p in (1, 2)}
for p in (1,):                  # port 2 is the mirror image of port 1 (same numbers, other sense)
    (OUT / f"openEMS_OK1DFC_1900mm_port{p}_farfield_CST.txt").write_text(dish_fullwave.write_cst_farfield(ana[p]["field"]))

f = runs[1].freq_ghz
s = {p: (runs[p].s11_db, 20 * np.log10(np.abs(runs[p].s21) + 1e-15)) for p in (1, 2)}
with open(OUT / "openEMS_OK1DFC_1900mm_S11_S21.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["f_GHz", "S11_dB_port1", "S21_dB_port1", "S22_dB_port2", "S12_dB_port2"])
    for i, fi in enumerate(f):
        w.writerow([f"{fi:.5f}"] + [f"{v:.2f}" for v in (s[1][0][i], s[1][1][i], s[2][0][i], s[2][1][i])])

elev = list(range(0, 91, 5))
gt = {p: dish_fullwave.gt_vs_elevation(ana[p]["field"], 1900.0, elev, nf_db=0.3, iso_db=ana[p].get("iso_f0_db"))
      for p in (1, 2)}
with open(OUT / "openEMS_OK1DFC_1900mm_GT_vs_elevation.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["elevation_deg", "T_ant_K_port1", "T_sys_K_port1", "G/T_dB_port1", "T_ant_K_port2", "T_sys_K_port2",
                "G/T_dB_port2"])
    for a, b in zip(gt[1]["rows"], gt[2]["rows"]):
        w.writerow([f"{a['elev']:.0f}", f"{a['t_ant']:.1f}", f"{a['t_sys']:.1f}", f"{a['g_over_t_db']:.2f}",
                    f"{b['t_ant']:.1f}", f"{b['t_sys']:.1f}", f"{b['g_over_t_db']:.2f}"])

for p in (1, 2):
    a = ana[p]
    cp = {k: {kk: vv for kk, vv in v.items() if kk in ("ar_axis_db", "gain_co_dbi", "xpd_db")} for k, v in a["cp"].items()}
    print(p, f"G {a['gain_dbi']:.2f} dBi eta {a['eta_ap']:.3f} S11 {a['s11_f0_db']:.1f} iso {a.get('iso_f0_db'):.1f}",
          {k: round(v, 2) for k, v in a["E"].items()}, {k: round(v, 2) for k, v in a["H"].items()}, cp,
          "GT90", round(gt[p]["rows"][-1]["g_over_t_db"], 2), "Tant90", round(gt[p]["rows"][-1]["t_ant"], 1),
          "GT30", round(gt[p]["rows"][6]["g_over_t_db"], 2), "Tant30", round(gt[p]["rows"][6]["t_ant"], 1),
          "GT10", round(gt[p]["rows"][2]["g_over_t_db"], 2), "Tant10", round(gt[p]["rows"][2]["t_ant"], 1))
print("band S11 max", max(s[1][0][(f > 1.27) & (f < 1.32)]), "S21 max", max(s[1][1][(f > 1.27) & (f < 1.32)]))
