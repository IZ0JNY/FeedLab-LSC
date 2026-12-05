# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""openEMS run of a model imported from a STEP file (feedlab.openems_step), feed + dish, one port per run.

    python fdtd/verify_step.py step/kb2sa_1p9m.json 1 [cells] [air] [end_db]

The JSON is the geometry that openems_step.import_step made from the STEP (made in the cloud session, where gmsh
is installed; the runner only needs openEMS). Results: fdtd/results/step_<name>_p<port>.json (numbers) and
step_<name>_p<port>_results.json (the whole results.json, to open in FeedLab LSC, tab «Full-wave openEMS»).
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
from feedlab import openems_step as oS  # noqa: E402


def run(geo, port=1, cells=100, air=16, end=35.0):
    G = json.loads((HERE / geo).read_text())
    name = Path(geo).stem
    cfg = oS.default_config(G, cells_per_lambda=int(cells), air_cells_per_lambda=int(air), end_db=float(end),
                            excite_port=int(port))
    tag = f"{name}_{int(cells)}cpl_a{int(air)}_e{float(end):g}_p{int(port)}"
    d = HERE / "runs" / tag
    d.mkdir(parents=True, exist_ok=True)
    s = oS.make_script(G, d, cfg, name="sim.py")
    t0 = time.time()
    with open(d / "sim.log", "w") as fh:
        subprocess.run([sys.executable, "-u", s.name], cwd=d, stdout=fh, stderr=subprocess.STDOUT, check=True)
    from feedlab import deep_analysis, dish_fullwave
    res = json.loads((d / "results.json").read_text())
    r = deep_analysis.load(d / "results.json")
    a = dish_fullwave.analyze(r)
    gt = dish_fullwave.gt_vs_elevation(a["field"], cfg.dish["D"], list(range(0, 91, 5)), nf_db=0.3,
                                       iso_db=a.get("iso_f0_db"))
    out = {"tag": tag, "port": int(port), "cells": int(cells), "air": int(air), "end_db": float(end),
           "mesh": res.get("mesh"), "timing": res.get("timing"), "wall_s": time.time() - t0,
           "s11_f0_db": a["s11_f0_db"], "iso_f0_db": a.get("iso_f0_db"), "gain_dbi": a["gain_dbi"],
           "eta_ap": a["eta_ap"], "E": a["E"], "H": a["H"],
           "cp": {k: {kk: vv for kk, vv in v.items() if kk not in ("ar", "field")} for k, v in (a.get("cp") or {}).items()},
           "gt": gt["rows"]}
    (HERE / "results" / f"step_{tag}.json").write_text(json.dumps(out, indent=1, default=float))
    shutil.copy(d / "results.json", HERE / "results" / f"step_{tag}_results.json")
    shutil.rmtree(d / "sim_data", ignore_errors=True)
    print(json.dumps({k: out[k] for k in ("tag", "s11_f0_db", "iso_f0_db", "gain_dbi", "eta_ap")}, default=float),
          flush=True)


if __name__ == "__main__":
    for cmd in " ".join(sys.argv[1:]).split(";"):
        a = cmd.split()
        if a:
            run(*a)
