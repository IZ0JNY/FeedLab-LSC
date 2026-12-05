# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Final openEMS runs of the septum feeds, as FeedLab LSCX builds them (rounded sheets, real probe Ø, N/SMA).

    python fdtd/verify_septum.py feed om6aa 1.296 100 [port]          feed alone, 100 cells/λ in the feed
    python fdtd/verify_septum.py dish om6aa 1900 0.35 [port] [air] [end_db] [focus_mm]   feed + dish at 1296 MHz

Results: fdtd/results/septum_<tag>.json (numbers) and fdtd/results/septum_<tag>_results.json (the whole results.json,
to open in FeedLab LSCX, tab «Feed septum» or «Full-wave openEMS»). Several commands can be chained with « ; ».
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from feedlab import openems_septum as oS, septum, septum_results as SR  # noqa: E402


def _run(feed, cfg, tag):
    d = HERE / "runs" / tag
    d.mkdir(parents=True, exist_ok=True)
    s = oS.make_script(feed, d, cfg, name="sim.py")
    t0 = time.time()
    with open(d / "sim.log", "w") as fh:
        subprocess.run([sys.executable, "-u", s.name], cwd=d, stdout=fh, stderr=subprocess.STDOUT, check=True)
    res = json.loads((d / "results.json").read_text())
    m = SR.metrics(res)
    out = {"tag": tag, "kind": feed.kind, "f_ghz": feed.f_ghz, "port": m["port"], "cells": cfg.cells_per_lambda,
           "s11_f0_db": m["s11_f0_db"], "iso_f0_db": m.get("iso_f0_db"), "sense": m.get("sense"),
           "ar_f0_db": m.get("ar_f0_db"), "band_2pct": SR.band_worst(m, 0.04), "band_4pct": SR.band_worst(m, 0.08),
           "axis": m["axis"], "Dmax_dbi": res.get("Dmax_dbi"), "mesh": res.get("mesh"), "timing": res.get("timing"),
           "feed": {k: v for k, v in feed.to_dict().items() if k not in ("notes", "warnings")},
           "wall_s": time.time() - t0}
    if not cfg.dish:                     # dish efficiency from the feed pattern (best focus), f/D 0.30-0.55
        out["eta"] = [SR.dish_efficiency(res, fD) for fD in (0.30, 0.33, 0.35, 0.38, 0.40, 0.43, 0.45, 0.50, 0.55)]
    if cfg.dish:
        from feedlab import deep_analysis, dish_fullwave
        r = deep_analysis.load(d / "results.json")
        a = dish_fullwave.analyze(r)
        gt = dish_fullwave.gt_vs_elevation(a["field"], cfg.dish["D"], list(range(0, 91, 5)), nf_db=0.3,
                                           iso_db=a.get("iso_f0_db"))
        out["dish"] = {"gain_dbi": a["gain_dbi"], "eta_ap": a["eta_ap"], "E": a["E"], "H": a["H"],
                       "cp": {k: {kk: vv for kk, vv in v.items() if kk not in ("ar", "field")}
                              for k, v in (a.get("cp") or {}).items()},
                       "gt": gt["rows"], "D": cfg.dish["D"], "fD": cfg.dish["fD"], "focus_mm": cfg.dish["focus_mm"]}
    (HERE / "results" / f"septum_{tag}.json").write_text(json.dumps(out, indent=1, default=float))
    shutil.copy(d / "results.json", HERE / "results" / f"septum_{tag}_results.json")
    shutil.rmtree(d / "sim_data", ignore_errors=True)
    print(json.dumps({k: out[k] for k in ("tag", "s11_f0_db", "iso_f0_db", "sense", "ar_f0_db", "band_2pct")},
                     default=float), flush=True)


def feed_run(kind, f, cells=100, port=1):
    feed = septum.design(kind, float(f))
    cfg = oS.default_config(feed, cells_per_lambda=int(cells), excite_port=int(port), sphere_step=3.0)
    _run(feed, cfg, f"verify_{kind}_{float(f) * 1000:.0f}_{int(cells)}cpl_p{int(port)}")


def dish_run(kind, D, fD, port=1, air=16, end=35.0, focus=0.0):
    feed = septum.design(kind, 1.296)
    dp = oS.dish_payload(feed, float(D), float(fD), float(focus), 4, 20.0, "metal")
    cfg = oS.default_config(feed, dp, excite_port=int(port), air_cells_per_lambda=int(air), end_db=float(end),
                            f_lo=0.95 * 1.296, f_hi=1.05 * 1.296, ff_freqs=[0.95 * 1.296, 1.296, 1.05 * 1.296],
                            n_freq=81)
    _run(feed, cfg, f"dish_{kind}_D{float(D):g}_fD{float(fD):g}_p{int(port)}")


if __name__ == "__main__":
    for cmd in " ".join(sys.argv[1:]).split(";"):
        a = cmd.split()
        if not a:
            continue
        {"feed": feed_run, "dish": dish_run}[a[0]](*a[1:])
