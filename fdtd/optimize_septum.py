# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""openEMS optimisation of the septum feeds (feedlab.septum), in wavelengths: the result scales to 23/13/9/6 cm.

    python fdtd/optimize_septum.py --kind om6aa --budget 120            # steps + probe (coarse mesh)
    python fdtd/optimize_septum.py --kind ok1dfc --probe-only            # OK1DFC septum kept, probe only
    python fdtd/optimize_septum.py --kind om6aa --confirm --cells 100    # best point again, fine mesh

Objective, over f0 ± bw/2 (default ±2.5 %): worst S11 and worst coupling to the other port below −25 dB, axial
ratio on the axis below 0.5 dB at f0 and the band edges. One port is enough (the other one is its mirror image).
Every run is cached in fdtd/runs/sep_<hash>/; every evaluation goes to fdtd/results/septum_<kind>.jsonl, the best
one to septum_<kind>_best.json (+ _confirm.json for --confirm).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from feedlab import openems_septum as oS, septum, septum_results as SR  # noqa: E402

RESULTS = HERE / "results"
RUNS = HERE / "runs"
F0 = 1.296


def start(kind: str) -> dict:
    if kind == "om6aa":
        return {"size": septum.OM6AA_DIAM, "steps": [list(s) for s in septum.OM6AA_STEPS],
                "front": septum.OM6AA_FRONT, "probe": list(septum.OM6AA_PROBE)}
    return {"size": septum.OK1DFC_SIDE, "steps": [list(s) for s in septum.OK1DFC_STEPS],
            "front": septum.OK1DFC_FRONT, "probe": list(septum.OK1DFC_PROBE)}


def to_x(p: dict, probe_only: bool) -> np.ndarray:
    if probe_only:
        return np.array(p["probe"], float)
    st = p["steps"]
    return np.array([L for L, _ in st] + [h for _, h in st[1:]] + list(p["probe"]), float)


def from_x(x, base: dict, probe_only: bool) -> dict:
    p = json.loads(json.dumps(base))
    x = [float(v) for v in x]
    if probe_only:
        p["probe"] = x[:2]
        return p
    n = len(p["steps"])
    Ls, hs, pr = x[:n], x[n:2 * n - 1], x[2 * n - 1:]
    p["steps"] = [[Ls[0], 1.0]] + [[Ls[i], hs[i - 1]] for i in range(1, n)]
    p["probe"] = pr
    return p


def feasible(p: dict) -> bool:
    st = p["steps"]
    hs = [h for _, h in st]
    if any(L < 0.02 for L, _ in st) or any(not (0.03 < h <= 1.0) for h in hs[1:]):
        return False
    if any(hs[i + 1] >= hs[i] for i in range(len(hs) - 1)):       # the septum gets lower towards the aperture
        return False
    z, l = p["probe"]
    if not (0.06 < z < st[0][0] - 0.06) or not (0.05 < l < 0.36 * p["size"]):
        return False
    return True


def evaluate(kind: str, p: dict, cells: int, bw: float, end_db: float, choke: bool | None = None) -> dict:
    feed = septum.design(kind, F0, opt=p, choke=choke)
    f_lo, f_hi = F0 * (1 - 0.5 * bw), F0 * (1 + 0.5 * bw)
    cfg = oS.default_config(feed, cells_per_lambda=cells, air_cells_per_lambda=min(cells, 15 if cells < 60 else 20),
                            end_db=end_db, sphere=False, theta_step=1.0, f_lo=F0 * (1 - 0.6 * bw),
                            f_hi=F0 * (1 + 0.6 * bw), ff_freqs=[f_lo, F0, f_hi], n_freq=121,
                            phi_cuts=[0.0, 90.0])
    key = hashlib.sha1(json.dumps([kind, p, cells, bw, end_db, choke], sort_keys=True).encode()).hexdigest()[:12]
    d = RUNS / f"sep_{key}"
    res = d / "results.json"
    if not res.exists():
        d.mkdir(parents=True, exist_ok=True)
        script = oS.make_script(feed, d, cfg, name="sim.py")
        t0 = time.time()
        with open(d / "sim.log", "w") as fh:
            subprocess.run([sys.executable, "-u", str(script)], cwd=str(d), stdout=fh, stderr=subprocess.STDOUT)
        print(f"  run {key}: {time.time() - t0:.0f} s", flush=True)
        for sub in ("sim_data",):                 # keep the disk small: the results are in results.json
            subprocess.run(["rm", "-rf", str(d / sub)])
    if not res.exists():
        return {"ok": False, "key": key}
    m = SR.metrics(SR.load(res))
    w = SR.band_worst(m, bw)
    ar = max(r["ar_db"] for r in m["axis"])
    return {"ok": True, "key": key, "s11": w["s11_db"], "iso": w.get("iso_db", 0.0), "ar_max": ar,
            "ar_f0": m.get("ar_f0_db"), "s11_f0": m["s11_f0_db"], "iso_f0": m.get("iso_f0_db"),
            "sense": m.get("sense"), "gain_f0": next((r["gain_co_dbi"] for r in m["axis"]
                                                       if abs(r["f_ghz"] - F0) < 1e-6), None)}


def cost(r: dict, target: float = 25.0) -> float:
    if not r.get("ok"):
        return 1e3
    return (max(0.0, r["s11"] + target) + max(0.0, target - r["iso"]) + 6.0 * max(0.0, r["ar_max"] - 0.5)
            + 0.05 * r["s11"] - 0.05 * r["iso"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", default="om6aa", choices=["om6aa", "ok1dfc", "w1ghz"])
    ap.add_argument("--budget", type=int, default=120)
    ap.add_argument("--cells", type=int, default=30)
    ap.add_argument("--bw", type=float, default=0.05)
    ap.add_argument("--end-db", type=float, default=35.0)
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--hours", type=float, default=5.3, help="stop before the job limit")
    a = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)
    tag = a.kind + ("_probe" if a.probe_only else "")
    log = RESULTS / f"septum_{tag}.jsonl"
    best_f = RESULTS / f"septum_{tag}_best.json"
    base = start(a.kind)
    if best_f.exists():
        base = json.loads(best_f.read_text())["params"]
    if a.confirm:
        r = evaluate(a.kind, base, a.cells, a.bw, 40.0)
        out = {"params": base, "result": r, "cells": a.cells, "bw": a.bw}
        (RESULTS / f"septum_{tag}_confirm_{a.cells}.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
        return
    t_end = time.time() + a.hours * 3600
    best = {"cost": float("inf")}
    n = [0]
    hist = []

    def f(x):
        p = from_x(x, base, a.probe_only)
        if not feasible(p):
            return 1e3 + float(np.sum(np.abs(x)))
        if time.time() > t_end or n[0] >= a.budget:
            raise StopIteration
        n[0] += 1
        r = evaluate(a.kind, p, a.cells, a.bw, a.end_db)
        c = cost(r)
        row = {"n": n[0], "cost": c, "params": p, "result": r, "cells": a.cells, "bw": a.bw}
        with open(log, "a") as fh:
            fh.write(json.dumps(row) + "\n")
        hist.append(row)                          # the workflow commits only *.json: history as one json too
        (RESULTS / f"septum_{tag}_history.json").write_text(json.dumps(hist))
        print(f"#{n[0]} cost {c:.2f} S11 {r.get('s11', 0):.1f} iso {r.get('iso', 0):.1f} "
              f"AR {r.get('ar_max', 0):.2f} {r.get('sense')}", flush=True)
        if c < best["cost"]:
            best.update(row)
            best_f.write_text(json.dumps(row, indent=1))
        return c

    from scipy.optimize import minimize
    x0 = to_x(base, a.probe_only)
    simplex = [x0] + [x0 + np.eye(len(x0))[i] * (0.12 * x0[i] if a.probe_only else 0.08 * x0[i])
                      for i in range(len(x0))]
    try:
        minimize(f, x0, method="Nelder-Mead",
                 options={"initial_simplex": np.array(simplex), "maxfev": a.budget, "xatol": 2e-3, "fatol": 0.05})
    except StopIteration:
        pass
    print("best:", json.dumps(best, indent=1))


if __name__ == "__main__":
    main()
