# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Numbers of a septum feed run (results.json of openems_septum): S11 of the fed port, isolation to the other one,
circular components and axial ratio on the axis, RHCP/LHCP cuts. Feed alone: beam to +z (θ = 0); feed + dish:
beam to −z (θ = 180°)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np


def _c(d, k):
    return np.asarray(d[k + "_re"], float) + 1j * np.asarray(d[k + "_im"], float)


def circular(Et, Ep, beam_minus_z: bool = False):
    """RHCP, LHCP (IEEE, wave leaving the antenna, e^{jωt} as openEMS): E_R = (Eθ + jEφ)/√2, E_L = (Eθ − jEφ)/√2,
    with θ̂, φ̂ of the direction of the wave. On the −z axis (θ = 180°, beam of the feed + dish model) θ̂ × φ̂ = r̂
    still holds, so the same formula applies; beam_minus_z is kept for the callers and changes nothing."""
    return (Et + 1j * Ep) / math.sqrt(2), (Et - 1j * Ep) / math.sqrt(2)


def axial_ratio_db(er, el):
    a, b = np.abs(er), np.abs(el)
    return 20 * np.log10((a + b) / np.maximum(np.abs(a - b), 1e-30))


def load(path: str | Path) -> dict:
    p = Path(path)
    if p.is_dir():
        p = p / "results.json"
    return json.loads(p.read_text())


def metrics(d: dict) -> dict:
    """Main numbers of one run."""
    f = np.asarray(d["freq_ghz"], float)
    s11 = _c(d, "s11")
    s21 = _c(d, "s21") if "s21_re" in d else None
    dish = bool((d.get("config") or {}).get("dish"))
    f0 = float(d["meta"]["f0_ghz"])
    out = {"f0_ghz": f0, "port": int((d.get("config") or {}).get("excite_port") or 1), "dish": dish,
           "freq_ghz": f, "s11_db": 20 * np.log10(np.abs(s11) + 1e-15),
           "s21_db": None if s21 is None else 20 * np.log10(np.abs(s21) + 1e-15)}
    out["s11_f0_db"] = float(np.interp(f0, f, out["s11_db"]))
    if s21 is not None:
        out["iso_f0_db"] = -float(np.interp(f0, f, out["s21_db"]))
    ff_rows = []
    for ff in d.get("ff") or []:
        th = np.asarray(ff["theta"], float)
        Et, Ep = _c(ff, "Et"), _c(ff, "Ep")
        k = int(np.argmin(np.abs(th - (180.0 if dish else 0.0))))
        # on the axis every φ cut is the same point, but θ̂/φ̂ turn with φ (a CP wave gets a phase e^{±jφ}):
        # one cut only
        er, el = circular(Et[k, 0], Ep[k, 0], dish)
        er, el = complex(er), complex(el)
        sense = "RHCP" if abs(er) >= abs(el) else "LHCP"
        ar = float(axial_ratio_db(np.array([er]), np.array([el]))[0])
        U = (abs(er) ** 2 + abs(el) ** 2)
        pacc = float(ff.get("Pacc") or float("nan"))
        g = 4 * math.pi * U / (2 * 376.730313) / pacc if pacc and pacc > 0 else float("nan")
        co = max(abs(er), abs(el)) ** 2 / max(U, 1e-300)
        ff_rows.append({"f_ghz": float(ff["f_ghz"]), "sense": sense, "ar_db": ar,
                        "xpd_db": 20 * math.log10(max(abs(er), abs(el)) / max(min(abs(er), abs(el)), 1e-30)),
                        "gain_co_dbi": 10 * math.log10(g * co) if g == g and g > 0 else float("nan")})
    out["axis"] = ff_rows
    if ff_rows:
        i0 = int(np.argmin([abs(r["f_ghz"] - f0) for r in ff_rows]))
        out["sense"] = ff_rows[i0]["sense"]
        out["ar_f0_db"] = ff_rows[i0]["ar_db"]
    return out


def band_worst(m: dict, rel_bw: float) -> dict:
    """Worst S11 and isolation inside f0·(1 ± rel_bw/2)."""
    f, f0 = m["freq_ghz"], m["f0_ghz"]
    sel = np.abs(f - f0) <= 0.5 * rel_bw * f0 + 1e-12
    out = {"s11_db": float(m["s11_db"][sel].max())}
    if m["s21_db"] is not None:
        out["iso_db"] = -float(m["s21_db"][sel].max())
    return out


def cp_cuts(d: dict, f_ghz: float | None = None) -> dict:
    """Co- and cross-polar (circular) cuts of a run at f_ghz: {phi: (theta, co_db, cross_db)}, normalised to the
    co-polar peak. θ is measured from the beam."""
    dish = bool((d.get("config") or {}).get("dish"))
    ffs = d.get("ff") or []
    f0 = float(f_ghz or d["meta"]["f0_ghz"])
    ff = min(ffs, key=lambda x: abs(float(x["f_ghz"]) - f0))
    th = np.asarray(ff["theta"], float)
    phis = np.asarray(ff["phis"], float)
    Et, Ep = _c(ff, "Et"), _c(ff, "Ep")
    er, el = circular(Et, Ep, dish)
    k = int(np.argmin(np.abs(th - (180.0 if dish else 0.0))))
    co_is_r = np.abs(er[k]).mean() >= np.abs(el[k]).mean()
    co, cr = (er, el) if co_is_r else (el, er)
    ref = float(np.abs(co).max()) or 1.0
    ang = 180.0 - th if dish else th
    out = {}
    for j, ph in enumerate(phis):
        out[float(ph)] = (ang, 20 * np.log10(np.abs(co[:, j]) / ref + 1e-15), 20 * np.log10(np.abs(cr[:, j]) / ref + 1e-15))
    return {"f_ghz": float(ff["f_ghz"]), "sense": "RHCP" if co_is_r else "LHCP", "cuts": out}


def dish_efficiency(d: dict, fD: float, f_ghz: float | None = None, span_lambda: float = 1.0) -> dict:
    """Aperture efficiency of a prime-focus dish of this f/D lit by the feed (feed-alone run): circular co-polar
    cuts φ = 0° and 90° as the two planes of FeedLab's BOR formula, each referred to its phase on the axis, best
    focus found by scanning along the axis (PHASEPAT). Returns eta (0-1), the focus from the aperture (mm, + = in
    front) and the parts."""
    from .efficiency import dish_efficiency as _eff, phase_center_by_efficiency
    from .patterns import Pattern
    ffs = d.get("ff") or []
    f0 = float(f_ghz or d["meta"]["f0_ghz"])
    ff = min(ffs, key=lambda x: abs(float(x["f_ghz"]) - f0))
    th = np.asarray(ff["theta"], float)
    phis = list(np.asarray(ff["phis"], float))
    Et, Ep = _c(ff, "Et"), _c(ff, "Ep")
    er, el = circular(Et, Ep)
    co = er if np.abs(er[0]).mean() >= np.abs(el[0]).mean() else el
    i0 = int(np.argmin([abs(p - 0.0) for p in phis]))
    i90 = int(np.argmin([abs(p - 90.0) for p in phis]))
    A = co[:, i0] * np.exp(-1j * np.angle(co[0, i0]))
    B = co[:, i90] * np.exp(-1j * np.angle(co[0, i90]))
    pat = Pattern(th, A, B)
    dz, eta = phase_center_by_efficiency(pat, float(fD), span_lambda=span_lambda, step=0.01)
    e = _eff(pat.shifted(dz), float(fD))
    lam = 299.792458 / float(ff["f_ghz"])
    return {"eta": float(eta), "focus_mm": float(dz * lam), "spill": e.spillover, "illum": e.illumination,
            "phase": e.phase, "edge_db": e.edge_taper_db, "f_ghz": float(ff["f_ghz"]), "fD": float(fD)}


def reference(kind: str) -> dict | None:
    """openEMS run at 100 cells/λ of the feed as FeedLab designs it at 1296 MHz (port 1), shipped with FeedLab
    (feedlab/data/septum_ref, made by tools/make_septum_ref.py). The septum is not solved by the fast simulation:
    these are its results, valid on every band (the dimensions scale with λ)."""
    p = Path(__file__).resolve().parent / "data" / "septum_ref" / f"{kind}.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None
