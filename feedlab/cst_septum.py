# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""CST Studio Suite macro (.bas) of a septum feed, alone or with the prime-focus dish and its struts (Bill KB2SA
works in CST with feed + dish in one model). Same conventions as the openEMS script (openems_septum): z = 0 on the
inner face of the back plate, septum in y = 0 standing on the wall x = −half, probe 1 at +y, probe 2 at −y, two
50 Ω discrete ports. Every step goes to the History List; the solver is not started."""
from __future__ import annotations

import io
import json
import zipfile

from .septum import SeptumFeed, probe_points
from .sim_export import _cylinder_block, _dish_solids, _history_block, _n, _rotate_block, _strut_block  # noqa: F401
from .waveguide import wavelength_mm


def _brick(name, comp, x, y, z, mat="PEC"):
    return ["With Brick", "     .Reset", f"     .Name \"{name}\"", f"     .Component \"{comp}\"",
            f"     .Material \"{mat}\"", f"     .Xrange \"{_n(x[0])}\", \"{_n(x[1])}\"",
            f"     .Yrange \"{_n(y[0])}\", \"{_n(y[1])}\"", f"     .Zrange \"{_n(z[0])}\", \"{_n(z[1])}\"",
            "     .Create", "End With"]


def _cyl_z(name, comp, r_out, z, mat="PEC"):
    return _cylinder_block(name, comp, mat, r_out, "z", z, 0.0, 0.0)


def macro(feed: SeptumFeed, dish: dict | None = None, cells_per_lambda: int = 100, band_pct: float = 8.0,
          end_db: float = 40.0) -> str:
    f0 = feed.f_ghz
    f_lo, f_hi = f0 * (1 - band_pct / 200), f0 * (1 + band_pct / 200)
    ffs = [f_lo, f0, f_hi]
    H, t, L, tb = feed.half, feed.wall, feed.length, feed.back_t
    hdr = [f"' FeedLab LSCX - feed septum {feed.kind.upper()} {f0 * 1000:.1f} MHz - CST Studio Suite macro",
           "' IT: nuovo progetto vuoto (MW & RF & Optical), poi Home > Macros > Run Macro e scegli questo file.",
           "'     Ogni passo va nella History List. Il solutore NON parte da solo: controlla e premi Start.",
           "' EN: new empty project (MW & RF & Optical), then Home > Macros > Run Macro and pick this file.",
           "'     Every step goes to the History List. The solver is NOT started: check, then press Start.",
           f"' Guide {feed.shape} {feed.size:.2f} mm, length {L:.2f} mm (z = 0 inner face of the back plate),",
           f"' septum in the plane y = 0 on the wall x = {-H:.2f}; probe 1 at +y (port 1), probe 2 at -y (port 2),",
           f"' {feed.connector} 50 ohm discrete ports. Each port radiates one circular polarisation.",
           *(["' Dish: prime focus D = %s mm, f/D %s, focus %s mm from the feed aperture; main beam towards -z."
              % (_n(dish["D"]), _n(round(dish["fD"], 3)), _n(dish["focus_mm"]))] if dish else []),
           "", "Option Explicit", "", "Sub Main ()", "    Dim sCmd As String", ""]
    Lh = list(hdr)
    Lh += _history_block("define units", ["With Units", "     .Geometry \"mm\"", "     .Frequency \"GHz\"",
                                          "     .Time \"ns\"", "End With"])
    Lh += _history_block("define frequency range", [f"Solver.FrequencyRange \"{_n(f_lo)}\", \"{_n(f_hi)}\""])
    Lh += _history_block("define background", ["With Background", "     .ResetBackground", "     .Type \"Normal\"",
                                               "End With"])
    Lh += _history_block("define boundaries", ["With Boundary"]
                         + [f"     .{a} \"expanded open\"" for a in ("Xmin", "Xmax", "Ymin", "Ymax", "Zmin", "Zmax")]
                         + ["     .Xsymmetry \"none\"", "     .Ysymmetry \"none\"", "     .Zsymmetry \"none\"",
                            "End With"])
    # guide body (with the back plate), choke cup, then the inside removed
    if feed.shape == "square":
        Lh += _history_block("define brick: feed:body", _brick("body", "feed", (-H - t, H + t), (-H - t, H + t), (-tb, L)))
    else:
        Lh += _history_block("define cylinder: feed:body", _cyl_z("body", "feed", H + t, (-tb, L)))
    if feed.choke is not None:
        c = feed.choke
        z_rim = L - c.setback
        z_bot = z_rim - c.depth
        Lh += _history_block("define cylinder: feed:cup", _cyl_z("cup", "feed", 0.5 * c.diam + c.wall,
                                                                 (z_bot - c.wall, z_rim)))
        Lh += _history_block("define cylinder: feed:cavity", _cyl_z("cavity", "feed", 0.5 * c.diam, (z_bot, z_rim + 1.0)))
        Lh += _history_block("boolean subtract shapes: feed:cup, feed:cavity", ["Solid.Subtract \"feed:cup\", \"feed:cavity\""])
        Lh += _history_block("boolean add shapes: feed:body, feed:cup", ["Solid.Add \"feed:body\", \"feed:cup\""])
    if feed.shape == "square":
        Lh += _history_block("define brick: feed:inside", _brick("inside", "feed", (-H, H), (-H, H), (0.0, L + 1.0)))
    else:
        Lh += _history_block("define cylinder: feed:inside", _cyl_z("inside", "feed", H, (0.0, L + 1.0)))
    Lh += _history_block("boolean subtract shapes: feed:body, feed:inside", ["Solid.Subtract \"feed:body\", \"feed:inside\""])
    # septum steps (bricks in y = ±t/2), added to the body
    z = 0.0
    ts = 0.5 * feed.septum_t
    for i, (Ls, h) in enumerate(feed.steps):
        x1 = H if h >= feed.size - 1e-6 else -H + h
        Lh += _history_block(f"define brick: feed:septum_{i + 1}",
                             _brick(f"septum_{i + 1}", "feed", (-H - 0.5 * t, x1), (-ts, ts), (z, z + Ls)))
        Lh += _history_block(f"boolean add shapes: feed:body, feed:septum_{i + 1}",
                             [f"Solid.Add \"feed:body\", \"feed:septum_{i + 1}\""])
        z += Ls
    # probes and ports
    rw, lp, gap = 0.5 * feed.probe_diam, feed.probe_len, min(feed.gap, 0.5 * feed.probe_len)
    for p in probe_points(feed):
        s = 1.0 if p["y"] > 0 else -1.0
        yw = abs(p["y"])
        rng = sorted((s * (yw - lp), s * (yw - gap)))
        Lh += _history_block(f"define cylinder: feed:probe_{p['port']}",
                             _cylinder_block(f"probe_{p['port']}", "feed", "PEC", rw, "y", tuple(rng), 0.0, p["z"]))
        p1 = (0.0, s * (yw - gap), p["z"])
        p2 = (0.0, s * yw, p["z"])
        Lh += _history_block(f"define discrete port: {p['port']}", [
            "With DiscretePort", "     .Reset", f"     .PortNumber \"{p['port']}\"", "     .Type \"SParameter\"",
            "     .Label \"\"", "     .Impedance \"50.0\"", "     .VoltagePortImpedance \"0.0\"",
            "     .Voltage \"1.0\"", "     .Current \"1.0\"",
            "     .SetP1 \"False\", " + ", ".join(f"\"{_n(v)}\"" for v in p1),
            "     .SetP2 \"False\", " + ", ".join(f"\"{_n(v)}\"" for v in p2),
            "     .InvertDirection \"False\"", "     .LocalCoordinates \"False\"", "     .Monitor \"True\"",
            "     .Radius \"0.0\"", "     .Wire \"\"", "     .Position \"end1\"", "     .Create", "End With"])
    if dish:
        dsol, dstruts, _info = _dish_solids(None, dish)
        for name, pts in dsol:
            Lh += _history_block(f"define rotate: dish:{name}", _rotate_block(name, "dish", pts))
        for k, blk in enumerate(dstruts):
            Lh += _history_block(f"define cylinder: struts:strut_{k + 1}", blk)
    near = min(int(cells_per_lambda), 30) if dish else int(cells_per_lambda)
    Lh += _history_block("define mesh", [
        "With MeshSettings", "     .SetMeshType \"Hex\"", f"     .Set \"StepsPerWaveNear\", \"{near}\"",
        f"     .Set \"StepsPerWaveFar\", \"{min(near, 15 if dish else 20)}\"", "End With",
        "With Mesh", "     .MeshType \"PBA\"", "End With"])
    for f in ffs:
        Lh += _history_block(f"define farfield monitor: farfield (f={_n(round(f, 6))})", [
            "With Monitor", "     .Reset", f"     .Name \"farfield (f={_n(round(f, 6))})\"", "     .Domain \"Frequency\"",
            "     .FieldType \"Farfield\"", f"     .MonitorValue \"{_n(round(f, 6))}\"",
            "     .ExportFarfieldSource \"False\"", "     .Create", "End With"])
    Lh += _history_block("define solver parameters", [
        "Mesh.SetCreator \"High Frequency\"", "With Solver", "     .Method \"Hexahedral\"",
        f"     .SteadyStateLimit \"{_n(-abs(end_db))}\"", "     .StimulationPort \"All\"",
        "     .StimulationMode \"All\"", "     .MeshAdaption \"False\"", "End With"])
    Lh += ["", "    ' Solver.Start   ' togli l'apostrofo per avviare subito / remove the quote to start at once",
           "End Sub", ""]
    return "\r\n".join(Lh)


_README = """FeedLab LSCX - feed septum {kind} {f:.1f} MHz - CST Studio Suite
IT
  1) CST Studio Suite: File > New > progetto vuoto MW & RF & Optical.
  2) Home > Macros > Run Macro... e scegli {macro}.
  3) History List: unita mm/GHz, banda {f_lo:.4g}-{f_hi:.4g} GHz, guida con fondo, setto a gradini, due sonde
     con porte discrete da 50 ohm, contorni aperti, mesh {cells} celle per lambda vicino al modello,
     monitor di campo lontano. {dish_it}
  4) Ogni porta da sola irradia una polarizzazione circolare: in Farfields scegli "Circular" (Left/Right).
     S21 = isolamento tra le porte.
EN
  1) CST Studio Suite: File > New > empty MW & RF & Optical project.
  2) Home > Macros > Run Macro... and pick {macro}.
  3) History List: units mm/GHz, band {f_lo:.4g}-{f_hi:.4g} GHz, guide with back plate, stepped septum, two
     probes with 50 ohm discrete ports, open boundaries, mesh {cells} cells per lambda near the model,
     far-field monitors. {dish_en}
  4) Each port alone radiates one circular polarisation: in Farfields pick "Circular" (Left/Right).
     S21 = isolation between the ports.
"""


def cst_zip(feed: SeptumFeed, dish: dict | None = None, cells_per_lambda: int = 100) -> bytes:
    name = f"feedlab_septum_{feed.kind}_{feed.f_ghz * 1000:.0f}MHz" + ("_dish" if dish else "")
    buf = io.BytesIO()
    f_lo, f_hi = feed.f_ghz * 0.96, feed.f_ghz * 1.04
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name + ".bas", macro(feed, dish, cells_per_lambda).encode("ascii", "replace"))
        dish_it = (f"Parabola primo fuoco D {dish['D']:g} mm, f/D {dish['fD']:.3f}, fuoco a {dish['focus_mm']:g} mm "
                   "dalla bocca; il lobo punta verso -z." if dish else "")
        dish_en = (f"Prime-focus dish D {dish['D']:g} mm, f/D {dish['fD']:.3f}, focus {dish['focus_mm']:g} mm from the "
                   "aperture; the beam points to -z." if dish else "")
        z.writestr("LEGGIMI_README.txt", _README.format(kind=feed.kind, f=feed.f_ghz * 1000, macro=name + ".bas",
                                                        f_lo=f_lo, f_hi=f_hi, dish_it=dish_it, dish_en=dish_en,
                                                        cells=min(cells_per_lambda, 30) if dish else cells_per_lambda))
        z.writestr("feed.json", json.dumps({"format": "feedlab-septum", "feed": feed.to_dict(), "dish": dish or {}},
                                           indent=1, default=float))
    return buf.getvalue()
