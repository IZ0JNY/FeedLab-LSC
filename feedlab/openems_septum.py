# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""openEMS script of a septum feed (feedlab.septum), alone or in front of a prime-focus dish.

The model is always full 3D (the septum has no symmetry): guide (square or round) closed by the back plate,
stepped septum, the two probes on their 50 Ω lumped ports (the probe not fed ends on 50 Ω, like the LNA or the
PA on the other port), optional choke and dish. One run feeds one probe: ``--port 2`` feeds the other one.
Each port of a septum radiates one circular polarisation by itself (no hybrid).

The script is the same as the one of the other feeds (openems_sim._TEMPLATE) with its own ``build``: same
status.json, same results.json (format "feedlab-openems-results" v2, with S21 = coupling to the other port), so
the tab «Full-wave openEMS» opens it, with feed + dish and G/T vs elevation. ``config["septum"]`` tells the
analysis that each run is already circular (dish_fullwave.analyze).
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .openems_sim import DISH_FF, DeepConfig, _TEMPLATE
from .septum import SeptumFeed, probe_points


def geometry_payload(feed: SeptumFeed) -> dict:
    """Everything the script needs, plus the outline polygons (r, z) of the outside, for the 3D previews."""
    R_out = feed.half + feed.wall
    L = feed.length
    poly = [[0.0, R_out, R_out, 0.0], [-feed.back_t, -feed.back_t, L, L]]
    params = {"size": feed.size, "wall": feed.wall, "septum_t": feed.septum_t, "length": L,
              "probe_len": feed.probe_len, "probe_z": feed.probe_z, "probe_diam": feed.probe_diam,
              "connector": feed.connector}
    ch = None
    if feed.choke is not None:
        c = feed.choke
        ch = {"diam": c.diam, "depth": c.depth, "setback": c.setback, "wall": c.wall}
        params.update(choke_diam=c.diam, choke_depth=c.depth, choke_setback=c.setback)
    return {"kind": f"septum_{feed.kind}", "f0_ghz": float(feed.f_ghz), "params": params,
            "polys": [poly], "r_input": feed.half, "z_aperture": L, "outer_radius": feed.outer_radius,
            "r_aperture": feed.half,
            "septum": {"shape": feed.shape, "size": feed.size, "half": feed.half, "wall": feed.wall,
                       "back_t": feed.back_t, "t": feed.septum_t, "steps": [list(s) for s in feed.steps],
                       "length": L, "choke": ch,
                       "probes": [{"port": p["port"], "y": p["y"], "z": p["z"]} for p in probe_points(feed)],
                       "probe_len": feed.probe_len, "rod_diam": feed.probe_diam, "gap": feed.gap,
                       "connector": feed.connector, "z0_ohm": 50.0},
            "coax": {}}


def default_config(feed: SeptumFeed, dish: dict | None = None, **kw) -> DeepConfig:
    """Run settings: 100 cells/λ in the feed (Ivan's rule), ±4 % band, end at −40 dB (−35 with the dish, as the
    feed + dish runs of the other feeds)."""
    base = dict(cells_per_lambda=100, air_cells_per_lambda=20, f_lo=0.96 * feed.f_ghz, f_hi=1.04 * feed.f_ghz,
                end_db=40.0, symmetry=1, label=f"septum {feed.kind} {feed.f_ghz * 1000:.0f} MHz", nr_ts=1500000)
    if dish:
        base.update(DISH_FF)
        base.update(dish=dish, air_cells_per_lambda=16, end_db=35.0)
    base.update(kw)
    return DeepConfig(**base)


def make_script(feed: SeptumFeed, out_dir: str | Path, cfg: DeepConfig | None = None, name: str | None = None) -> Path:
    cfg = (cfg or default_config(feed)).resolved(feed.f_ghz)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    c = asdict(cfg)
    c["septum"] = True
    payload = {"format": "feedlab-openems-config", "version": 2, "geometry": geometry_payload(feed), "config": c,
               "notes": list(feed.notes)}
    (out_dir / "feed.json").write_text(json.dumps(payload, indent=1))
    js = json.dumps(payload, ensure_ascii=True).replace("'", "\\u0027")
    path = out_dir / (name or f"sim_septum_{feed.kind}.py")
    path.write_text(template().replace("@@CONFIG@@", js).replace("@@NAME@@", path.name), encoding="utf-8")
    return path


def template() -> str:
    """openems_sim's script with the septum build in place of the rotational one."""
    a = _TEMPLATE.index("def build(sim_path):")
    b = _TEMPLATE.index("def preview():")
    head = _TEMPLATE[:a].replace('"""FeedLab - openEMS full-wave "deep analysis" of a dish feed. Auto-generated.',
                                 '"""FeedLab LSC - openEMS model of a septum feed (two coaxial ports, RHCP/LHCP). '
                                 'Auto-generated.')
    return head + _BUILD + "\n\n" + _TEMPLATE[b:]


_BUILD = r'''def build(sim_path):
    import numpy as np
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    from openEMS.physical_constants import C0

    unit = 1e-3
    SP = G["septum"]
    f0, f_lo, f_hi = G["f0_ghz"] * 1e9, C["f_lo"] * 1e9, C["f_hi"] * 1e9
    lam_min = C0 / f_hi / unit
    lam0 = C0 / f0 / unit
    if int(C["cells_per_lambda"]) < 20:            # the 50 ohm ports need the probe to be a few cells wide
        raise RuntimeError("septum feed: at least 20 cells per wavelength (30 for a quick test, 100 for results)")
    res = lam_min / C["cells_per_lambda"]
    air = int(C.get("air_cells_per_lambda") or 0)
    res_air = lam_min / air if 0 < air < C["cells_per_lambda"] else res
    GR = float(C.get("grading") or 1.4)
    SQ = SP["shape"] == "square"
    H, L, TB = float(SP["half"]), float(SP["length"]), float(SP["back_t"])
    # walls thinner than 1.5 cells leak through the mesh: thickened outward (the inner surfaces stay put)
    TW = max(float(SP["wall"]), MIN_WALL_CELLS * res)
    C["wall_thickened_mm"] = TW - float(SP["wall"])
    TS = float(SP["t"])
    LP, RW, GAP = float(SP["probe_len"]), 0.5 * float(SP["rod_diam"]), float(SP["gap"])
    GAP = min(GAP, 0.5 * LP)
    CH = SP.get("choke") or {}
    C["symmetry_used"] = 1
    EXC = min(max(int(C.get("excite_port") or 1), 1), 2) - 1
    C["excite_port"] = EXC + 1

    FDTD = openEMS(NrTS=int(C["nr_ts"]), EndCriteria=10 ** (-C["end_db"] / 10.0))
    FDTD.SetGaussExcite(0.5 * (f_lo + f_hi), 0.5 * (f_hi - f_lo))
    FDTD.SetBoundaryCond(["PML_8"] * 6)
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(unit)

    pad = C["pad_lambda"] * lam0 + 10 * res_air
    R_FEED = (H + TW) * (2 ** 0.5 if SQ else 1.0)
    if CH:
        R_FEED = max(R_FEED, 0.5 * float(CH["diam"]) + TW)
    R_END, Z_END, Z_BACK = R_FEED + pad, L + pad, -TB - pad

    # ---- dish (as in the other feeds' script): beam to -z, theta = 180 deg
    DSH = C.get("dish") or {}
    xy_d, z_d = [], []
    if DSH:
        T_D = 2.0 * res_air
        R_D, F_D = 0.5 * float(DSH["D"]), float(DSH["f"])
        Z_V = float(DSH["z_focus"]) + F_D
        r_d = np.linspace(0.0, R_D, 241)
        z_s = Z_V - r_d ** 2 / (4 * F_D)
        DISH_POLY = [list(r_d) + list(r_d[::-1]), list(z_s) + list(z_s[::-1] + T_D)]
        R_END = max(R_END, R_D + pad)
        Z_END = max(Z_END, Z_V + T_D + pad)
        xy_d = [R_D]
        z_d = [float(z_s[-1]), Z_V, Z_V + T_D]
        C["dish_thickness_mm"] = T_D

    # ---- mesh: fine (res) over the feed, graded to res_air out to the PML
    try:
        from CSXCAD.SmoothMeshLines import SmoothMeshLines
    except ImportError:
        def SmoothMeshLines(lines, max_res, ratio=1.4):
            v = sorted(set(float(x) for x in lines))
            out = [v[0]]
            for b in v[1:]:
                n = max(1, int(np.ceil((b - out[-1]) / max_res - 1e-9)))
                a0 = out[-1]
                out += [a0 + (b - a0) * k / n for k in range(1, n + 1)]
            return np.array(out)
    dmin = float(C.get("min_cell_frac") or 0.0) * res

    def merge(lines, keep=()):
        out = []
        for v in sorted(set(float(x) for x in lines)):
            if out and v - out[-1] < dmin:
                if v in keep:
                    out[-1] = v
                continue
            out.append(v)
        return out

    def graded(key, lo, hi, ends, far=(), keep=()):
        inner = merge([v for v in key if lo <= v <= hi] + [lo, hi], keep)
        inner = list(SmoothMeshLines(np.array(inner), res, ratio=GR))
        allv = np.array(sorted(set(inner + [float(e) for e in ends] + [float(v) for v in far])))
        return SmoothMeshLines(allv, res_air, ratio=GR)

    steps = [(float(a), float(b)) for a, b in SP["steps"]]
    m_f = 2 * res
    kx = [0.0, -H, H, -(H + TW), H + TW, -RW, RW] + [-H + h for _, h in steps]
    ky = [0.0, -H, H, -(H + TW), H + TW, -0.5 * TS, 0.5 * TS]
    for p in SP["probes"]:
        s = 1.0 if p["y"] > 0 else -1.0
        ky += [s * (abs(p["y"]) - LP), s * (abs(p["y"]) - GAP), s * abs(p["y"])]
    if CH:
        rc = 0.5 * float(CH["diam"])
        kx += [-rc, rc, -(rc + TW), rc + TW]
        ky += [-rc, rc, -(rc + TW), rc + TW]
    kz = [-TB, 0.0, L]
    z = 0.0
    for Ls, _ in steps:
        z += Ls
        kz.append(z)
    for p in SP["probes"]:
        kz += [p["z"] - RW, p["z"], p["z"] + RW]
    if CH:
        z_rim = L - float(CH["setback"])
        kz += [z_rim, z_rim - float(CH["depth"]), z_rim - float(CH["depth"]) - TW]
    keep_xy = (0.0, -H, H)
    fx = [s * v for v in xy_d for s in (1, -1)]
    mesh.SetLines("x", graded(kx, -R_FEED - m_f, R_FEED + m_f, (-R_END, R_END), fx, keep_xy))
    mesh.SetLines("y", graded(ky, -R_FEED - m_f, R_FEED + m_f, (-R_END, R_END), fx, keep_xy))
    mesh.SetLines("z", graded(kz, min(kz) - m_f, L + m_f, (Z_BACK, Z_END), z_d, (0.0, L)))
    x_lines, y_lines, z_lines = mesh.GetLines("x"), mesh.GetLines("y"), mesh.GetLines("z")

    # ---- metal: outer body (priority 10) hollowed by the inner air (11); septum and probes on top (20)
    metal = CSX.AddMetal("feed")
    hole = CSX.AddMaterial("guide_air", epsilon=1.0)
    if CH:
        rc, dep, sb = 0.5 * float(CH["diam"]), float(CH["depth"]), float(CH["setback"])
        z_rim = L - sb
        cm = CSX.AddMetal("choke")
        cm.AddCylinder([0, 0, z_rim - dep - TW], [0, 0, z_rim], rc + TW, priority=5)
        CSX.AddMaterial("choke_air", epsilon=1.0).AddCylinder([0, 0, z_rim - dep], [0, 0, z_rim + 0.01], rc,
                                                              priority=6)
    if SQ:
        metal.AddBox([-(H + TW), -(H + TW), -TB], [H + TW, H + TW, L], priority=10)
        hole.AddBox([-H, -H, 0.0], [H, H, L + 0.01], priority=11)
    else:
        metal.AddCylinder([0, 0, -TB], [0, 0, L], H + TW, priority=10)
        hole.AddCylinder([0, 0, 0.0], [0, 0, L + 0.01], H, priority=11)
    # septum: one box per step, standing on the wall at x = -H (it runs into the wall, which is metal anyway)
    z = 0.0
    for Ls, h in steps:
        x1 = -H + h if h < 2 * H - 1e-6 else H + TW
        metal.AddBox([-(H + TW), -0.5 * TS, z], [x1, 0.5 * TS, z + Ls], priority=20)
        z += Ls
    # probes: rod from the wall (beyond the port gap) towards the septum
    for p in SP["probes"]:
        s = 1.0 if p["y"] > 0 else -1.0
        yw = abs(p["y"])
        metal.AddCylinder([0, s * (yw - LP), p["z"]], [0, s * (yw - GAP), p["z"]], RW, priority=20)
    if DSH:
        CSX.AddMetal("dish").AddRotPoly(points=np.array(DISH_POLY), norm_dir="x", elevation=0, rot_axis="z",
                                        angle=[0, 2 * np.pi], priority=10)
        stc = DSH.get("struts") or {}
        if stc:
            prop = (CSX.AddMetal("struts") if stc["mat"] == "metal"
                    else CSX.AddMaterial("struts", epsilon=4.5, kappa=2 * np.pi * f0 * 8.854e-12 * 4.5 * 0.015))
            r_rim = R_D - 0.5 * stc["w"]
            z_rim_d = Z_V - r_rim ** 2 / (4 * F_D) + 0.5 * T_D
            for k in range(int(stc["n"])):
                a = np.radians(stc["angle0"] + 360.0 * k / int(stc["n"]))
                prop.AddCylinder([r_rim * np.cos(a), r_rim * np.sin(a), z_rim_d],
                                 [stc["r_feed"] * np.cos(a), stc["r_feed"] * np.sin(a), stc["z_feed"]],
                                 0.5 * stc["w"], priority=9)

    # ---- the two 50 ohm lumped ports in the coaxial apertures (wall -> probe); the one not fed is a matched load
    loads = []
    z0 = float(SP.get("z0_ohm") or 50.0)
    for k, p in enumerate(SP["probes"]):
        s = 1.0 if p["y"] > 0 else -1.0
        yw = abs(p["y"])
        a = [-RW, s * (yw - GAP), p["z"] - RW]
        b = [RW, s * yw, p["z"] + RW]
        loads.append(FDTD.AddLumpedPort(k + 1, z0, a, b, "y", excite=(1.0 if k == EXC else 0), priority=30))
    port = loads[EXC]

    nf_start = [x_lines[10], y_lines[10], z_lines[10]]
    nf_stop = [x_lines[-11], y_lines[-11], z_lines[-11]]
    nf2ff = FDTD.CreateNF2FFBox("nf2ff", nf_start, nf_stop,
                                **({"frequency": [f * 1e9 for f in C["ff_freqs"]]} if DSH else {}))
    if C.get("dump_fields"):
        try:
            dump = CSX.AddDump("Ef_xz", dump_type=10, file_type=0, frequency=[f0])
            dump.AddBox([x_lines[0], 0, z_lines[0]], [x_lines[-1], 0, z_lines[-1]])
        except Exception as e:
            print("field dump not available:", e, flush=True)
    info = dict(nx=len(x_lines), ny=len(y_lines), nz=len(z_lines),
                cells=len(x_lines) * len(y_lines) * len(z_lines), res_mm=res)
    return dict(FDTD=FDTD, CSX=CSX, port=port, nf2ff=nf2ff, unit=unit, info=info, Z_AP=L, loads=loads,
                Z_REF=float(DSH["z_focus"]) if DSH else L)
'''


def dish_payload(feed: SeptumFeed, D_mm: float, fD: float, focus_mm: float = 0.0, struts_n: int = 0,
                 strut_w_mm: float = 0.0, strut_mat: str = "none", strut_angle0: float = 45.0) -> dict:
    """The dish in front of the septum feed (openems_sim.dish_payload on the feed's outline). The phase centre of the
    septum feeds is close to the aperture (OM6AA: ±2 cm at 23 cm; W1GHZ: 0 λ for the bare square feed)."""
    from types import SimpleNamespace
    from .openems_sim import dish_payload as _dp
    g = SimpleNamespace(z_aperture=feed.length, outer_radius=feed.outer_radius)
    return _dp(g, D_mm, fD, focus_mm, struts_n, strut_w_mm, strut_mat, strut_angle0)


def create_jobs(feed: SeptumFeed, cfg: DeepConfig, label: str = "", ports=(1, 2), project: dict | None = None) -> list:
    """One job per port in FeedLab's openEMS work folder (same job.json as the other feeds: the tab «Full-wave
    openEMS» follows and opens them)."""
    import dataclasses
    import time
    from . import openems_local
    out = []
    for port in ports:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = openems_local._slug(f"{stamp}_septum_{feed.kind}_{feed.f_ghz:g}GHz_p{port}_{label}")
        jd = openems_local.work_dir() / name
        i = 1
        while jd.exists():
            jd = openems_local.work_dir() / f"{name}_{i}"
            i += 1
        c = dataclasses.replace(cfg, excite_port=int(port), label=f"{label or feed.kind} porta {port}",
                                openems_root=openems_local.find_install().root or "")
        script = make_script(feed, jd, c)
        meta = {"label": c.label, "study": "septum", "kind": f"septum_{feed.kind}", "f_ghz": feed.f_ghz,
                "created": time.time(), "script": script.name, "cells_per_lambda": c.cells_per_lambda,
                "params": {"size": feed.size, "length": feed.length, "port": port}, "project": project or {}}
        (jd / "job.json").write_text(json.dumps(meta, indent=1, default=str))
        out.append(jd)
    return out


def scripts_zip(feed: SeptumFeed, cfg: DeepConfig) -> bytes:
    """Both ports' scripts + a runner for another PC (python run_both.py)."""
    import dataclasses
    import io
    import tempfile
    import zipfile
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for port in (1, 2):
            d = Path(td) / f"porta{port}"
            p = make_script(feed, d, dataclasses.replace(cfg, excite_port=port), name=f"sim_septum_{feed.kind}.py")
            z.write(p, f"porta{port}/{p.name}")
            z.write(d / "feed.json", f"porta{port}/feed.json")
        z.writestr("run_both.py", _RUN_BOTH.replace("@@NAME@@", f"sim_septum_{feed.kind}.py"))
        z.writestr("LEGGIMI.txt", _README.format(kind=feed.kind, f=feed.f_ghz * 1000, cells=cfg.cells_per_lambda,
                                                 dish="sì" if cfg.dish else "no"))
    return buf.getvalue()


_RUN_BOTH = r'''# Runs the septum feed with port 1 fed, then with port 2 fed (RHCP and LHCP). python -u run_both.py
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
for d in ("porta1", "porta2"):
    print("==", d, flush=True)
    subprocess.run([sys.executable, "-u", "@@NAME@@"], cwd=os.path.join(here, d), check=True)
print("done: porta1/results.json and porta2/results.json -> FeedLab LSC, tab Feed septum", flush=True)
'''

_README = """FeedLab LSC - feed septum {kind}, {f:.1f} MHz, openEMS
Mesh: {cells} celle/lambda nel feed. Parabola nel modello: {dish}.

porta1/  porta 1 alimentata, porta 2 chiusa su 50 ohm (una polarizzazione circolare)
porta2/  porta 2 alimentata, porta 1 chiusa su 50 ohm (l'altra polarizzazione)

Avvio:      python -u run_both.py        (oppure python -u sim_septum_{kind}.py in ogni cartella)
Anteprima:  python sim_septum_{kind}.py --preview   (modello in AppCSXCAD, senza simulare)
Risultati:  results.json in ogni cartella: caricali in FeedLab LSC, scheda «Feed septum» (S11, isolamento,
            rapporto assiale, diagrammi RHCP/LHCP) o «Full-wave openEMS» (feed + parabola, G/T).
Serve openEMS >= 0.0.36 con i binding Python (numpy, h5py).
"""


# ------------------------------------------------------------------ size and time of a run (Ivan, 6/12/2026)
# time steps to the end criterion at 100 cells/λ in the feed, from the GitHub runs (fdtd/RISULTATI_septum.md):
# feed alone ~65 000 (W1GHZ choke ~115 000, it rings longer), feed + dish ~30 000 (−35 dB); they grow with the
# cells per λ (the time step follows the cell)
_TS100 = {"feed": 65000, "choke": 115000, "dish": 30000}


def estimate(feed: SeptumFeed, cfg) -> dict:
    """Cells, memory and time steps of one port's run (the same mesh rules as the script)."""
    import math as _m
    from dataclasses import asdict as _ad
    C = cfg if isinstance(cfg, dict) else _ad(cfg)
    lam_min = 299792.458 / (C["f_hi"] * 1000.0)
    lam0 = 299792.458 / (feed.f_ghz * 1000.0)
    cpl = int(C["cells_per_lambda"])
    res = lam_min / cpl
    air = int(C.get("air_cells_per_lambda") or 0)
    res_air = lam_min / air if 0 < air < cpl else res
    gr = float(C.get("grading") or 1.4)
    n_grade = _m.log(res_air / res) / _m.log(gr) if res_air > res else 0.0
    grade_len = res * sum(gr ** k for k in range(int(n_grade)))
    pad = float(C.get("pad_lambda") or 0.5) * lam0 + 10 * res_air

    def n(fine, air_len):
        return fine / res + 2 * n_grade + max(0.0, air_len - 2 * grade_len) / res_air + 16

    r_feed = feed.outer_radius
    dsh = C.get("dish") or {}
    if dsh:
        z_v = float(dsh["z_focus"]) + float(dsh["f"])
        nxy = n(2 * r_feed, max(0.0, float(dsh["D"]) - 2 * r_feed) + 2 * pad)
        nz = n(feed.length + feed.back_t, max(0.0, z_v - feed.length) + 2 * pad)
        ts = _TS100["dish"]
    else:
        nxy = n(2 * r_feed, 2 * pad)
        nz = n(feed.length + feed.back_t, 2 * pad)
        ts = _TS100["choke" if feed.choke is not None else "feed"]
    cells = nxy * nxy * nz
    ts = int(ts * cpl / 100.0)
    return {"cells": int(cells), "ram_mb": cells * 90 / 1e6 + 250, "timesteps": ts, "cell_steps": cells * ts}
