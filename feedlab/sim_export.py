# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Scripts to simulate the designed feed in other full-wave programs.

* `openems_zip(geo, ...)`: the self-contained openEMS Python script of `feedlab.openems_sim` (geometry and
  settings embedded, no FeedLab needed) + feed.json + a short README. It writes results.json, which FeedLab
  reads back (tab Full-wave openEMS > Results).
* `cst_macro(geo, ...)`: a CST Studio Suite VBA macro that builds the same model in the History List
  (units, frequency range, PEC body of revolution, input guide, waveguide port TE11, open boundaries,
  hexahedral mesh, far-field monitors, time-domain solver settings). The solver is not started.
* `cst_zip(geo, ...)`: the macro + README.

Both cover the feeds with rotational symmetry (all FeedLab feeds except the rectangular horn).
"""
from __future__ import annotations

import io
import json
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from . import __version__, openems_sim
from .geometry import FeedGeometry
from .waveguide import wavelength_mm


def supported(geo) -> bool:
    return isinstance(geo, FeedGeometry) and hasattr(geo, "polygons")


def _check(geo):
    if not supported(geo):
        raise ValueError("gli script per i simulatori coprono i feed a simmetria di rotazione "
                         "(non le trombe rettangolari e diagonali)")


def _freqs(f0: float, band_pct: float, n_ff: int) -> tuple[float, float, list[float]]:
    f_lo, f_hi = f0 * (1 - band_pct / 100.0), f0 * (1 + band_pct / 100.0)
    ffs = [float(x) for x in np.linspace(f_lo, f_hi, n_ff)] if n_ff > 1 else [float(f0)]
    if not any(abs(x - f0) < 1e-9 for x in ffs):
        ffs = sorted(ffs + [float(f0)])
    return f_lo, f_hi, ffs


def _title(geo) -> str:
    return f"FeedLab {__version__} - {geo.kind} @ {geo.f_ghz:g} GHz"


# ------------------------------------------------------------------------------------------------ openEMS
_OEMS_README = """\
{title}
Script openEMS / openEMS script

IT
  Serve openEMS con i binding Python (CSXCAD + openEMS), https://openems.de
  1) python -u {script}            simulazione completa (S11, lobi, sfera a f0) -> results.json
     python -u {script} --preview  solo il modello in AppCSXCAD, senza simulare
  2) Carica results.json in FeedLab, scheda Full-wave openEMS > Risultati.
  Geometria e impostazioni sono dentro lo script (copia leggibile in feed.json): non serve FeedLab.
  Banda {f_lo:.4g}-{f_hi:.4g} GHz, {cells} celle per lambda, lobi a {ffs} GHz.
  Modello: {model_it}.
{dish_it}
EN
  Needs openEMS with its Python bindings (CSXCAD + openEMS), https://openems.de
  1) python -u {script}            full run (S11, patterns, sphere at f0) -> results.json
     python -u {script} --preview  model only in AppCSXCAD, no simulation
  2) Load results.json in FeedLab, tab Full-wave openEMS > Results.
  Geometry and settings are inside the script (readable copy in feed.json): FeedLab is not needed.
  Band {f_lo:.4g}-{f_hi:.4g} GHz, {cells} cells per lambda, patterns at {ffs} GHz.
  Model: {model_en}.
{dish_en}"""


def openems_zip(geo, band_pct: float = 10.0, cells_per_lambda: int = 100, n_ff: int = 3,
                sphere: bool = True, end_db: float = 40.0, plate: dict | None = None, dish: dict | None = None,
                antc: dict | None = None) -> bytes:
    """plate: openems_sim.plate_payload(...) to simulate the whole stack WR | λ/4 plate | feed (TE10 port in the WR).
    antc (with dish): openems_sim.antc_payload(...): the script also gives T antenna and G/T at that elevation."""
    _check(geo)
    f_lo, f_hi, ffs = _freqs(geo.f_ghz, band_pct, n_ff)
    cfg = openems_sim.DeepConfig(f_lo=f_lo, f_hi=f_hi, cells_per_lambda=int(cells_per_lambda), ff_freqs=ffs,
                                 sphere=bool(sphere), end_db=float(end_db), label=geo.kind, plate=dict(plate or {}))
    if dish:
        import dataclasses
        cfg = dataclasses.replace(cfg, dish=dict(dish), antc=dict(antc or {}), **openems_sim.DISH_FF)
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        p = openems_sim.make_deep_script(geo, td, cfg)
        z.write(p, p.name)
        z.write(Path(td) / "feed.json", "feed.json")
        z.writestr("LEGGIMI_README.txt", _OEMS_README.format(
            dish_it=("  Con la parabola il lobo principale punta verso -z (theta 180 gradi nello script; FeedLab lo gira).\n"
                     "  Due sonde: la seconda simulazione con  python -u %s --port 2  in un'altra cartella (copia lo\n"
                     "  script): con le due FeedLab calcola il rapporto assiale.\n" % p.name if dish else "")
                    + (_ANTC_README_IT.format(script=p.name, **_antc_fmt(antc)) if dish and antc else ""),
            dish_en=("  With the dish the main beam points to -z (theta 180 deg in the script; FeedLab turns it).\n"
                     "  Two probes: run  python -u %s --port 2  in another folder (copy the script) for the second\n"
                     "  run: with both FeedLab computes the axial ratio.\n" % p.name if dish else "")
                    + (_ANTC_README_EN.format(script=p.name, **_antc_fmt(antc)) if dish and antc else ""),
            title=_title(geo), script=p.name, f_lo=f_lo, f_hi=f_hi, cells=int(cells_per_lambda),
            ffs=", ".join(f"{x:.4g}" for x in ffs),
            model_it=("feed + parabola a fuoco primario Ø %g mm, f/D %.3f; " % (dish["D"], dish["fD"]) if dish else "") + (
                      f"guida {plate['wg']} con porta TE10 + piastrina lambda/4 + base e feed (S11 visto dalla guida WR)"
                      if plate else _coax_text(geo, "it") or "solo il feed, porta TE11 nella guida circolare d'ingresso"),
            model_en=("feed + prime-focus dish Ø %g mm, f/D %.3f; " % (dish["D"], dish["fD"]) if dish else "") + (
                      f"{plate['wg']} waveguide with TE10 port + lambda/4 plate + base and feed (S11 seen from the WR)"
                      if plate else _coax_text(geo, "en") or "feed alone, TE11 port in the circular input guide")))
    return buf.getvalue()


_ANTC_README_IT = """\
  Elevazione di lavoro {el} gradi (metodo ANTC di Bill KB2SA, M. Macas e R. Galuscak): alla fine lo script
  inclina il campo lontano intero a {el} gradi, pesa cielo e terreno con la tabella ANTC e stampa T antenna,
  Tsys e G/T (NF {nf} dB, perdita linea {loss} dB, RMS {rms} mm); in results.json ("antc") e nella curva
  gt_vs_elevation.csv (0-90 gradi). Altra elevazione senza rifare la simulazione:
     python -u {script} --antc --elev 20
"""
_ANTC_README_EN = """\
  Working elevation {el} deg (ANTC method of Bill KB2SA, M. Macas and R. Galuscak): at the end the script tilts
  the whole far field to {el} deg, weights sky and ground with the ANTC table and prints T antenna, Tsys and
  G/T (NF {nf} dB, line loss {loss} dB, RMS {rms} mm); also in results.json ("antc") and in the curve
  gt_vs_elevation.csv (0-90 deg). Another elevation without running the simulation again:
     python -u {script} --antc --elev 20
"""


def _antc_fmt(a: dict) -> dict:
    return {"el": f"{a['elev_deg']:g}", "nf": f"{a['nf_db']:g}", "loss": f"{a['line_loss_db']:g}",
            "rms": f"{a['rms_mm']:g}"}


_ANTC_CST_PY = r'''# -*- coding: utf-8 -*-
"""FeedLab - T antenna and G/T at the working elevation from a CST far field (ANTC method, M. Macas and
R. Galuscak 2009, as used by Bill KB2SA). Needs Python 3 + numpy only.

  1) CST: 2D/3D Results > Farfields > farfield (f=...) > Export > ASCII, theta and phi in 1 degree steps
     (Directivity or Gain, dBi or linear), e.g. farfield.txt
  2) python antc_feedlab.py farfield.txt            -> at @@EL@@ deg (FeedLab's working elevation)
     python antc_feedlab.py farfield.txt --elev 20  -> at another elevation
  Writes gt_vs_elevation.csv (0-90 deg). The main beam may point to -z (the FeedLab macro) or +z: found here.
"""
import json, math, sys
import numpy as np

A = json.loads(r"""@@CONFIG@@""")


def read(path):
    rows, head = [], ""
    for ln in open(path, encoding="utf-8", errors="replace"):
        if not head and ln.strip():
            head = ln
        try:
            v = [float(x) for x in ln.replace(",", " ").split()]
        except ValueError:
            continue
        if len(v) >= 3:
            rows.append(v[:3])
    a = np.array(rows, float)
    th, ph = np.unique(np.round(a[:, 0], 6)), np.unique(np.round(a[:, 1], 6))
    if len(th) * len(ph) != len(a):
        raise SystemExit("the far field is not a regular theta/phi grid")
    g = np.empty((len(th), len(ph)))
    g[np.searchsorted(th, np.round(a[:, 0], 6)), np.searchsorted(ph, np.round(a[:, 1], 6))] = a[:, 2]
    if "dB" in head or g.min() < 0:
        g = 10 ** (g / 10)
    if ph[-1] - ph[0] > 359.5:
        ph, g = ph[:-1], g[:, :-1]
    return th, ph, g, ("gain" if "gain" in head.lower() else "directivity")


def t_ant(th_d, ph_d, P, elev):
    prof = np.asarray(A["profile_K"], float)
    th, ph = np.radians(th_d), np.radians(ph_d)
    TH, PH = th[:, None], ph[None, :]
    x, y, z = np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), np.cos(TH)
    i = np.unravel_index(np.argmax(P), P.shape)
    if th_d[i[0]] > 90:                                  # beam to -z: turn 180 deg about x
        y, z = -y, -z
    a = math.radians(90.0 - elev)
    tp = math.radians(A.get("tilt_phi_deg", 90.0))
    up = math.cos(a) * z - math.sin(a) * (x * math.cos(tp) + y * math.sin(tp))
    tb = np.interp(np.degrees(np.arccos(np.clip(up, -1, 1))), np.linspace(0, 180, len(prof)), prof)
    te = np.concatenate([[th[0]], 0.5 * (th[1:] + th[:-1]), [th[-1]]])
    dp = np.diff(np.concatenate([ph, [ph[0] + 2 * math.pi]]))
    w = (np.cos(te[:-1]) - np.cos(te[1:]))[:, None] * (0.5 * (dp + np.roll(dp, 1)))[None, :]
    return float((P * w * tb).sum() / (P * w).sum())


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    elev = float(sys.argv[sys.argv.index("--elev") + 1]) if "--elev" in sys.argv else A["elev_deg"]
    th, ph, P, q = read(sys.argv[1])
    lam = 299.792458 / A["f0_ghz"]
    line = 10 ** (-A["line_loss_db"] / 10)
    g = P.max() * math.exp(-(4 * math.pi * A["rms_mm"] / lam) ** 2) * line
    t_rx = 290.0 * (10 ** (A["nf_db"] / 10) - 1)

    def row(e):
        ta = t_ant(th, ph, P, e)
        ts = ta * line + (1 - line) * 290.0 + t_rx
        return e, ta, ts, 10 * math.log10(g / ts)
    with open("gt_vs_elevation.csv", "w") as fh:
        fh.write("elev_deg,t_ant_K,t_sys_K,g_over_t_dB\n")
        for e in range(0, 91, 2):
            fh.write("%g,%.2f,%.2f,%.3f\n" % row(float(e)))
    e, ta, ts, gt = row(elev)
    print("%s max %.2f dBi. ANTC (Bill KB2SA) @ %.0f deg: T antenna %.1f K, Tsys %.1f K, G/T %.2f dB/K"
          % (q.capitalize(), 10 * math.log10(P.max()), e, ta, ts, gt))
    if q != "gain":
        print("(directivity: export Gain for the losses and the port mismatch)")


if __name__ == "__main__":
    main()
'''


def antc_cst_script(f0_ghz: float, antc: dict) -> str:
    """Standalone Python (numpy) for the CST user: T antenna and G/T at the working elevation from the CST far
    field, as FeedLab computes it (ANTC). The CST macro builds the model only, the far field comes after the run."""
    cfg = {**antc, "f0_ghz": float(f0_ghz)}
    return (_ANTC_CST_PY.replace("@@CONFIG@@", json.dumps(cfg)).replace("@@EL@@", f"{antc['elev_deg']:g}"))


# ------------------------------------------------------------------------------------------------ CST
def _coax_text(geo, lang: str) -> str:
    """FeedLab LSCX: the openEMS model of a feed with a coaxial input (probe + backshort, 50 ohm lumped port)."""
    lau = getattr(geo, "coax", None)
    if lau is None:
        return ""
    if lang == "it":
        return (f"feed con ingresso coassiale {lau.connector}: piastra di fondo, sonda Ø {lau.probe_diam:.1f} mm lunga "
                f"{lau.probe_len:.1f} mm, porta concentrata da 50 ohm tra parete e sonda (S11 visto dal connettore)"
                + ("; la seconda sonda e' chiusa su 50 ohm" if lau.ports == 2 else ""))
    return (f"feed with {lau.connector} coaxial input: backshort, probe Ø {lau.probe_diam:.1f} mm, {lau.probe_len:.1f} mm "
            f"long, 50 ohm lumped port between wall and probe (S11 seen from the connector)"
            + ("; the second probe is terminated in 50 ohm" if lau.ports == 2 else ""))


def _n(v: float) -> str:
    """number for the VBA history (always '.' as decimal separator)"""
    s = f"{float(v):.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _clean_poly(p) -> list[tuple[float, float]]:
    """(r, z) points without repeats (CST refuses zero-length edges), not closed (closed by the macro)."""
    pts = []
    for r, z in p:
        q = (round(float(r), 6), round(float(z), 6))
        if not pts or abs(q[0] - pts[-1][0]) > 1e-6 or abs(q[1] - pts[-1][1]) > 1e-6:
            pts.append(q)
    while len(pts) > 1 and abs(pts[0][0] - pts[-1][0]) <= 1e-6 and abs(pts[0][1] - pts[-1][1]) <= 1e-6:
        pts.pop()
    return pts


def _history_block(caption: str, lines: list[str]) -> list[str]:
    """VBA that adds one command block to the CST History List (AddToHistory runs it and stores it)."""
    out = ["    sCmd = \"\""]
    for ln in lines:
        out.append("    sCmd = sCmd & \"" + ln.replace("\"", "\"\"") + "\" & vbLf")
    out.append(f"    AddToHistory \"{caption}\", sCmd")
    return out


def _rotate_block(name: str, component: str, pts: list[tuple[float, float]]) -> list[str]:
    ln = ["With Rotate", "     .Reset", f"     .Name \"{name}\"", f"     .Component \"{component}\"",
          "     .Material \"PEC\"", "     .Mode \"Pointlist\"", "     .StartAngle \"0.0\"", "     .Angle \"360\"",
          "     .Height \"0.0\"", "     .RadiusRatio \"1.0\"", "     .NSteps \"0\"", "     .SplitClosedEdges \"True\"",
          "     .SegmentedProfile \"False\"", "     .SimplifySolid \"True\"",
          "     .UseAdvancedSegmentedRotation \"True\"", "     .CutEndOff \"False\"",
          "     .Origin \"0.0\", \"0.0\", \"0.0\"", "     .Rvector \"1.0\", \"0.0\", \"0.0\"",
          "     .Zvector \"0.0\", \"0.0\", \"1.0\"", f"     .Point \"{_n(pts[0][0])}\", \"{_n(pts[0][1])}\""]
    ln += [f"     .LineTo \"{_n(r)}\", \"{_n(z)}\"" for r, z in pts[1:]]
    ln += [f"     .LineTo \"{_n(pts[0][0])}\", \"{_n(pts[0][1])}\"", "     .Create", "End With"]
    return ln


def _cylinder_block(name: str, component: str, material: str, radius: float, axis: str, rng: tuple[float, float],
                    c1: float, c2: float) -> list[str]:
    """Cylinder along a global axis: rng along the axis, (c1, c2) the centre in the other two axes (x→y,z; y→x,z; z→x,y)."""
    other = {"x": ("Y", "Z"), "y": ("X", "Z"), "z": ("X", "Y")}[axis]
    return ["With Cylinder", "     .Reset", f"     .Name \"{name}\"", f"     .Component \"{component}\"",
            f"     .Material \"{material}\"", f"     .OuterRadius \"{_n(radius)}\"", "     .InnerRadius \"0.0\"",
            f"     .Axis \"{axis}\"", f"     .{axis.upper()}range \"{_n(rng[0])}\", \"{_n(rng[1])}\"",
            f"     .{other[0]}center \"{_n(c1)}\"", f"     .{other[1]}center \"{_n(c2)}\"", "     .Segments \"0\"",
            "     .Create", "End With"]


def _strut_block(name: str, material: str, radius: float, p0, p1) -> list[str]:
    """Strut between two points: a cylinder along the z axis of a local working plane through p0 pointing to p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    n = d / L
    u = np.cross(n, [0.0, 0.0, 1.0])
    u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-9 else np.array([1.0, 0.0, 0.0])
    return (["WCS.ActivateWCS \"local\"", "WCS.SetOrigin " + ", ".join(f"\"{_n(v)}\"" for v in p0),
             "WCS.SetNormal " + ", ".join(f"\"{_n(v)}\"" for v in n),
             "WCS.SetUVector " + ", ".join(f"\"{_n(v)}\"" for v in u)]
            + _cylinder_block(name, "struts", material, radius, "z", (0.0, L), 0.0, 0.0)
            + ["WCS.ActivateWCS \"global\""])


def _dish_solids(geo, dish: dict, t: float = 2.0, n: int = 61) -> tuple[list[tuple[str, list]], list[list[str]], dict]:
    """The paraboloid (reflecting surface z = z_v − r²/4f, t mm thick behind it) and the struts, for the CST model.
    Struts end 1 mm short of the dish and of the feed (CST needs no intersections between components)."""
    R, f = 0.5 * float(dish["D"]), float(dish["f"])
    z_v = float(dish["z_focus"]) + f
    r = np.linspace(0.0, R, n)
    zs = z_v - r ** 2 / (4 * f)
    prof = [(float(a), float(b)) for a, b in zip(r, zs)] + [(float(a), float(b) + t) for a, b in zip(r[::-1], zs[::-1])]
    prof = [q for i, q in enumerate(prof) if not (i and abs(q[0] - prof[i - 1][0]) < 1e-9 and abs(q[1] - prof[i - 1][1]) < 1e-9)]
    struts = []
    st = dish.get("struts") or {}
    if st:
        mat = "PEC" if st["mat"] == "metal" else "FR-4 (lossy)"
        w = float(st["w"])
        r_rim = R - 0.5 * w
        z_rim = z_v - r_rim ** 2 / (4 * f) - 1.0 - 0.5 * w
        for k in range(int(st["n"])):
            a = np.radians(st["angle0"] + 360.0 * k / int(st["n"]))
            p0 = (st["r_feed"] + 1.0) * np.cos(a), (st["r_feed"] + 1.0) * np.sin(a), st["z_feed"]
            p1 = r_rim * np.cos(a), r_rim * np.sin(a), z_rim
            struts.append(_strut_block(f"strut_{k + 1}", mat, 0.5 * w, p0, p1))
    return [("paraboloid", _clean_poly(prof))], struts, {"z_vertex": z_v, "z_rim": float(zs[-1]), "t": t}


def cst_macro(geo, band_pct: float = 10.0, cells_per_lambda: int = 100, n_ff: int = 3,
              end_db: float = 40.0, dish: dict | None = None) -> str:
    """CST Studio Suite VBA macro (.bas): Home > Macros > Run Macro (or the VBA editor), in a new
    empty MW&RF&Optical project. Every step goes to the History List, so the model can be rebuilt/edited.

    FeedLab LSCX: a feed with a coaxial input gets its backshort, probe(s) and a 50 Ω discrete port per probe (two
    probes: S21 = isolation, and the two far fields combine to CP in CST). dish: openems_sim.dish_payload(...) adds
    the prime-focus paraboloid and the struts (Bill KB2SA: feed + dish in one model)."""
    _check(geo)
    f0 = float(geo.f_ghz)
    f_lo, f_hi, ffs = _freqs(f0, band_pct, n_ff)
    lam0 = wavelength_mm(f0)
    r_in = float(geo.r_input)
    # input guide behind z = 0 (as in the openEMS script): the port sits on its back face, at zmin
    l_in = max(0.5 * lam0, 2 * r_in)
    w_in = max(1.0, 0.05 * lam0)
    polys = [_clean_poly(p) for p in geo.polygons]
    polys = [p for p in polys if len(p) >= 3]
    stub = [(r_in, -l_in), (r_in + w_in, -l_in), (r_in + w_in, 0.0), (r_in, 0.0)]
    from . import openems_sim as _oems
    cx = _oems.coax_payload(geo)
    if cx:                    # coaxial input: backshort disc instead of the input guide, no waveguide port
        stub = [(0.0, 0.0), (r_in, 0.0), (r_in, cx["backshort_t"]), (0.0, cx["backshort_t"])] if cx["backshort_t"] > 0 \
            else [(0.0, -1.0), (r_in, -1.0), (r_in, 0.0), (0.0, 0.0)]
    solids = [("input_guide" if not cx else "backshort", stub)] + [(f"body_{i + 1}", p) for i, p in enumerate(polys)]

    L = ["' " + _title(geo), "' CST Studio Suite - macro VBA generata da FeedLab / VBA macro generated by FeedLab",
         "' IT: nuovo progetto vuoto (MW & RF & Optical), poi Home > Macros > Run Macro e scegli questo file.",
         "'     Ogni passo va nella History List. Il solutore NON parte da solo: controlla e premi Start.",
         "' EN: new empty project (MW & RF & Optical), then Home > Macros > Run Macro and pick this file.",
         "'     Every step goes to the History List. The solver is NOT started: check, then press Start.",
         f"' Feed: {geo.kind}, f0 = {f0:g} GHz, aperture diameter {2 * geo.r_aperture:.3f} mm, "
         f"length {geo.z_aperture:.3f} mm, input diameter {2 * r_in:.3f} mm (z = 0)",
         ("' Units: mm, GHz. Feed axis = z, aperture towards +z, port TE11 polarised along x." if not cx else
          f"' Units: mm, GHz. Feed axis = z, aperture towards +z. Coax {cx['connector']}: probe 1 along +x"
          + (", probe 2 along +y (port 2)" if cx["ports"] == 2 else "") + ", 50 ohm discrete ports."),
         *(["' Dish: prime focus D = %s mm, f = %s mm (f/D %s), focus %s mm from the feed aperture; main beam towards -z."
            % (_n(dish["D"]), _n(dish["f"]), _n(dish["fD"]), _n(dish["focus_mm"]))] if dish else []),
         "", "Option Explicit", "", "Sub Main ()", "    Dim sCmd As String", ""]
    L += _history_block("define units", ["With Units", "     .Geometry \"mm\"", "     .Frequency \"GHz\"",
                                         "     .Time \"ns\"", "End With"])
    L += _history_block("define frequency range", [f"Solver.FrequencyRange \"{_n(f_lo)}\", \"{_n(f_hi)}\""])
    L += _history_block("define background", ["With Background", "     .ResetBackground", "     .Type \"Normal\"",
                                              "End With"])
    L += _history_block("define boundaries", ["With Boundary"]
                        + [f"     .{a} \"expanded open\"" for a in ("Xmin", "Xmax", "Ymin", "Ymax", "Zmin", "Zmax")]
                        + ["     .Xsymmetry \"none\"", "     .Ysymmetry \"none\"", "     .Zsymmetry \"none\"",
                           "End With"])
    for name, pts in solids:
        L += _history_block(f"define rotate: feed:{name}", _rotate_block(name, "feed", pts))
    first = solids[0][0]
    for name, _ in solids[1:]:
        L += _history_block(f"boolean add shapes: feed:{first}, feed:{name}",
                            [f"Solid.Add \"feed:{first}\", \"feed:{name}\""])
    if dish:
        dsol, dstruts, _info = _dish_solids(geo, dish)
        for name, pts in dsol:
            L += _history_block(f"define rotate: dish:{name}", _rotate_block(name, "dish", pts))
        for k, blk in enumerate(dstruts):
            L += _history_block(f"define cylinder: struts:strut_{k + 1}", blk)
    if cx:
        rw, lp, gap = 0.5 * cx["rod_diam"], cx["probe_len"], min(cx["gap"], 0.5 * cx["probe_len"])
        for k, (z, ang) in enumerate(zip(cx["probe_z"], cx["angles"])):
            ax = "x" if abs(ang) < 45 else "y"
            L += _history_block(f"define cylinder: feed:probe_{k + 1}",
                                _cylinder_block(f"probe_{k + 1}", "feed", "PEC", rw, ax, (r_in - lp, r_in - gap),
                                                0.0, float(z)))
            p1 = (r_in - gap, 0.0, z) if ax == "x" else (0.0, r_in - gap, z)
            p2 = (r_in, 0.0, z) if ax == "x" else (0.0, r_in, z)
            L += _history_block(f"define discrete port: {k + 1}", [
                "With DiscretePort", "     .Reset", f"     .PortNumber \"{k + 1}\"", "     .Type \"SParameter\"",
                "     .Label \"\"", f"     .Impedance \"{_n(cx['z0_ohm'])}\"", "     .VoltagePortImpedance \"0.0\"",
                "     .Voltage \"1.0\"", "     .Current \"1.0\"",
                "     .SetP1 \"False\", " + ", ".join(f"\"{_n(v)}\"" for v in p1),
                "     .SetP2 \"False\", " + ", ".join(f"\"{_n(v)}\"" for v in p2),
                "     .InvertDirection \"False\"", "     .LocalCoordinates \"False\"", "     .Monitor \"True\"",
                "     .Radius \"0.0\"", "     .Wire \"\"", "     .Position \"end1\"", "     .Create", "End With"])
    L += [] if cx else _history_block("define port: 1", [
        "With Port", "     .Reset", "     .PortNumber \"1\"", "     .NumberOfModes \"1\"",
        "     .AdjustPolarization \"True\"", "     .PolarizationAngle \"0.0\"", "     .ReferencePlaneDistance \"0\"",
        "     .Coordinates \"Free\"", "     .Orientation \"zmin\"", "     .PortOnBound \"True\"",
        "     .ClipPickedPortToBound \"False\"", f"     .Xrange \"{_n(-r_in)}\", \"{_n(r_in)}\"",
        f"     .Yrange \"{_n(-r_in)}\", \"{_n(r_in)}\"", f"     .Zrange \"{_n(-l_in)}\", \"{_n(-l_in)}\"",
        "     .Create", "End With"])
    # with the dish the whole model at 100 cells per λ would be far too big: CST's PBA mesh follows the curved
    # surfaces well at 30 near the model; refine the feed locally if needed (README)
    near = min(int(cells_per_lambda), 30) if dish else int(cells_per_lambda)
    L += _history_block("define mesh", [
        "With MeshSettings", "     .SetMeshType \"Hex\"", f"     .Set \"StepsPerWaveNear\", \"{near}\"",
        f"     .Set \"StepsPerWaveFar\", \"{min(near, 20 if not dish else 15)}\"", "End With",
        "With Mesh", "     .MeshType \"PBA\"", "End With"])
    for f in ffs:
        L += _history_block(f"define farfield monitor: farfield (f={_n(f)})", [
            "With Monitor", "     .Reset", f"     .Name \"farfield (f={_n(f)})\"", "     .Domain \"Frequency\"",
            "     .FieldType \"Farfield\"", f"     .MonitorValue \"{_n(f)}\"", "     .ExportFarfieldSource \"False\"",
            "     .Create", "End With"])
    L += _history_block("define solver parameters", [
        "Mesh.SetCreator \"High Frequency\"", "With Solver", "     .Method \"Hexahedral\"",
        f"     .SteadyStateLimit \"{_n(-abs(end_db))}\"", "     .StimulationPort \"All\"",
        "     .StimulationMode \"All\"", "     .MeshAdaption \"False\"", "End With"])
    L += ["", "    ' Solver.Start   ' togli l'apostrofo per avviare subito / remove the quote to start at once",
          "End Sub", ""]
    return "\r\n".join(L)


_CST_README = """\
{title}
Macro CST Studio Suite / CST Studio Suite macro

IT
  1) CST Studio Suite: File > New > progetto vuoto MW & RF & Optical (o il modello Antenna > Horn).
  2) Home > Macros > Run Macro... e scegli {macro} (oppure aprila nel VBA Macro Editor e premi Run).
  3) La History List contiene unita (mm, GHz), banda {f_lo:.4g}-{f_hi:.4g} GHz, il feed in PEC
     (solido di rotazione + guida d'ingresso), la porta guida d'onda TE11 sul fondo della guida,
     contorni aperti, mesh esaedrica {cells} celle per lambda, monitor di campo lontano a {ffs} GHz.
  4) Controlla il modello e avvia il Time Domain Solver. Il campo lontano e in 2D/3D Results > Farfields.
  Il feed e in metallo perfetto (PEC): per le perdite assegna il materiale (es. rame) al componente feed.

EN
  1) CST Studio Suite: File > New > empty MW & RF & Optical project (or the Antenna > Horn template).
  2) Home > Macros > Run Macro... and pick {macro} (or open it in the VBA Macro Editor and press Run).
  3) The History List holds units (mm, GHz), band {f_lo:.4g}-{f_hi:.4g} GHz, the feed in PEC
     (body of revolution + input guide), the TE11 waveguide port at the back of the guide,
     open boundaries, hexahedral mesh {cells} cells per lambda, far-field monitors at {ffs} GHz.
  4) Check the model and start the Time Domain Solver. Far field: 2D/3D Results > Farfields.
  The feed is perfect metal (PEC): for losses assign a material (e.g. copper) to the feed component.
"""


_CST_DISH_README = """
Parabola / Dish
IT
  Il modello contiene anche la parabola a fuoco primario (D {D} mm, f/D {fD}, fuoco a {foc} mm dal piano
  dell'apertura del feed) {struts}. Il lobo principale punta verso -z. La mesh e' a {near} celle per lambda
  vicino al modello: per il feed puoi infittirla localmente (proprieta' di mesh del componente feed).
  Con due sonde: S21 = isolamento; per la polarizzazione circolare combina i campi lontani delle porte 1 e 2
  con 90 gradi di sfasamento (Farfield > Combine).
EN
  The model also holds the prime-focus dish (D {D} mm, f/D {fD}, focus {foc} mm from the feed aperture plane)
  {struts_en}. The main beam points to -z. The mesh is {near} cells per lambda near the model: refine it locally on
  the feed if needed (mesh properties of the feed component).
  With two probes: S21 = isolation; for circular polarisation combine the far fields of ports 1 and 2 with
  90 degrees of phase (Farfield > Combine).
"""


_CST_ANTC_README = """
Elevazione / Elevation
IT
  Elevazione di lavoro {el} gradi. Dopo la simulazione esporta il campo lontano (Farfields > Export > ASCII,
  theta e phi a passi di 1 grado, meglio Gain) e lancia  python antc_feedlab.py farfield.txt : T antenna,
  Tsys e G/T a {el} gradi col metodo ANTC di Bill KB2SA (NF {nf} dB, perdita linea {loss} dB, RMS {rms} mm)
  e la curva gt_vs_elevation.csv. Altra elevazione: aggiungi  --elev 20 . Lo stesso file si carica anche in
  FeedLab (Full-wave openEMS > Risultati > Campo lontano CST).
EN
  Working elevation {el} deg. After the run export the far field (Farfields > Export > ASCII, theta and phi in
  1 degree steps, Gain preferred) and run  python antc_feedlab.py farfield.txt : T antenna, Tsys and G/T at
  {el} deg by the ANTC method of Bill KB2SA (NF {nf} dB, line loss {loss} dB, RMS {rms} mm) and the curve
  gt_vs_elevation.csv. Another elevation: add  --elev 20 . The same file also loads in FeedLab (Full-wave
  openEMS > Results > CST far field).
"""


def cst_zip(geo, band_pct: float = 10.0, cells_per_lambda: int = 100, n_ff: int = 3, end_db: float = 40.0,
            name: str | None = None, dish: dict | None = None, antc: dict | None = None) -> bytes:
    f_lo, f_hi, ffs = _freqs(geo.f_ghz, band_pct, n_ff)
    macro = (name or f"feedlab_{geo.kind}_{geo.f_ghz:g}GHz".replace(".", "p")) + ".bas"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(macro, cst_macro(geo, band_pct, cells_per_lambda, n_ff, end_db, dish=dish).encode("ascii", "replace"))
        readme = _CST_README.format(title=_title(geo), macro=macro, f_lo=f_lo, f_hi=f_hi,
                                    cells=min(int(cells_per_lambda), 30) if dish else int(cells_per_lambda),
                                    ffs=", ".join(f"{x:.4g}" for x in ffs))
        if getattr(geo, "coax", None) is not None:
            readme = readme.replace("la porta guida d'onda TE11 sul fondo della guida",
                                    "la piastra di fondo, la/le sonde coassiali con una porta discreta da 50 ohm ciascuna")
            readme = readme.replace("the TE11 waveguide port at the back of the guide",
                                    "the backshort, the coaxial probe(s) with a 50 ohm discrete port each")
        if dish:
            st = dish.get("struts") or {}
            readme += _CST_DISH_README.format(
                D=_n(dish["D"]), fD=_n(round(dish["fD"], 3)), foc=_n(round(dish["focus_mm"], 1)),
                near=min(int(cells_per_lambda), 30),
                struts=(f"e {st['n']} supporti Ø {_n(st['w'])} mm in {'metallo' if st['mat'] == 'metal' else 'vetroresina'}"
                        if st else "senza supporti"),
                struts_en=(f"and {st['n']} struts Ø {_n(st['w'])} mm, {'metal' if st['mat'] == 'metal' else 'fibreglass'}"
                           if st else "without struts"))
        if dish and antc:
            readme += _CST_ANTC_README.format(**_antc_fmt(antc))
            z.writestr("antc_feedlab.py", antc_cst_script(geo.f_ghz, antc))
        z.writestr("LEGGIMI_README.txt", readme)
        z.writestr("feed.json", json.dumps({"format": "feedlab-feed", "geometry": openems_sim.geometry_payload(geo)},
                                           indent=1))
    return buf.getvalue()
