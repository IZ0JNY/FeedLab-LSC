# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""FeedLab LSC: a STEP model (feed + prime-focus dish, e.g. exported from CST) turned into an openEMS model as it is.

Asked by Bill KB2SA (5/12/2026): simulate his exact CST model (KB2SA_1p9m.stp) instead of FeedLab's own drawing.
The STEP solids are read with CadQuery (OpenCASCADE, already used by FeedLab for its STEP files) and each one becomes CSXCAD primitives, with no change of shape:

* box (six axis-aligned planes)                 -> AddBox
* round rod / tube along x, y or z              -> AddCylinder / AddCylindricalShell
* any other prism along x, y or z (septum, plate with a hole...) -> AddLinPoly of its cross-section
* paraboloid of revolution (the reflector)      -> the dish of the feed + dish script (exact z = z_v - r²/4f)
* anything else (square-to-round flare...)      -> slabs along z of its exact cross-sections (1 mm, or less), as
                                                   AddLinPoly; slabs with the same section are merged
* coaxial line (pin inside a tube flush at the outer end) -> 50 Ω lumped port at the end, closed by a metal cap

Solids of material "Air" (coax dielectric) are vacuum anyway and are skipped. Every metal is PEC (CST "PEC").
The mesh gets a line on every axis-aligned face and on every rod/tube edge; walls thinner than 1.5 cells that the
mesh cannot follow (curved sheets) are thickened outward like in every FeedLab model, surfaces facing the inside
stay where they are. Flat sheets thinner than half a cell get one mesh line in their middle (zero-thickness PEC).

The model is turned 180° about y when the dish looks to +z (CST models usually): the script's convention is beam
to -z (θ = 180°), the same rotation keeps the sense of circular polarisation. The generated script is the one of
openems_sim (_TEMPLATE) with its own ``build``: same results.json, same analysis (dish_fullwave), same ANTC G/T.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .openems_sim import DISH_FF, DeepConfig, MIN_WALL_CELLS, _TEMPLATE

TOL = 0.01


# ------------------------------------------------------------------ reading the STEP file
def step_names(path: str | Path) -> list[str]:
    """Solid names in the order of the file (ADVANCED_BREP_SHAPE_REPRESENTATION('assembly|name', ...)), the order in
    which OpenCASCADE gives the solids."""
    txt = Path(path).read_text(errors="replace")
    return [n.split("|")[-1] for n in re.findall(r"ADVANCED_BREP_SHAPE_REPRESENTATION\('([^']*)'", txt)]


def step_materials(path: str | Path) -> dict:
    """Solid name -> material layer (CST writes PRESENTATION_LAYER_ASSIGNMENT('PEC'|'Air'|..., (#solids)))."""
    txt = Path(path).read_text(errors="replace")
    ids = {m.group(1): m.group(2).split("|")[-1]
           for m in re.finditer(r"#(\d+)=MANIFOLD_SOLID_BREP\('([^']*)'", txt)}
    out = {}
    for m in re.finditer(r"PRESENTATION_LAYER_ASSIGNMENT\('([^']*)','[^']*',\(([^)]*)\)\)", txt):
        for ref in re.findall(r"#(\d+)", m.group(2)):
            if ref in ids:
                out[ids[ref]] = m.group(1)
    return out


_TYPES = {"PLANE": "Plane", "CYLINDER": "Cylinder", "REVOLUTION": "Surface of Revolution"}


def _faces(solid):
    out = []
    for f in solid.Faces():
        bb = f.BoundingBox()
        out.append({"face": f, "type": _TYPES.get(f.geomType(), f.geomType()),
                    "lo": np.array([bb.xmin, bb.ymin, bb.zmin]), "hi": np.array([bb.xmax, bb.ymax, bb.zmax])})
    return out


def _wire_pts(w, n=121):
    pts = []
    for e in w.Edges():
        k = 2 if e.geomType() == "LINE" else n
        q = [(v.x, v.y, v.z) for v in e.positions(list(np.linspace(0.0, 1.0, k)))]
        pts.append(np.array(q))
    return pts


def _rings(segs, tol=0.2):
    segs = list(segs)
    out = []
    while segs:
        ring = list(segs.pop(0))
        while np.linalg.norm(ring[-1] - ring[0]) > tol and segs:
            best = None
            for i, s in enumerate(segs):
                for rev in (False, True):
                    q = s[::-1] if rev else s
                    d = np.linalg.norm(q[0] - ring[-1])
                    if best is None or d < best[0]:
                        best = (d, i, rev)
            if best[0] > tol:
                break
            s = segs.pop(best[1])
            ring += list((s[::-1] if best[2] else s)[1:])
        out.append(np.array(ring))
    return out


def _plane_ax(axis):
    """The two in-plane axes in CSXCAD's order for a polygon normal to ``axis`` (x: y,z; y: z,x; z: x,y)."""
    return [(1, 2), (2, 0), (0, 1)][axis]


def _surface_poly(faces, axis):
    """shapely geometry of planar faces normal to ``axis`` (outer wire minus inner wires)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    a, b = _plane_ax(axis)
    parts = []
    for f in faces:
        rings = []
        for w in [f.outerWire()] + list(f.innerWires()):
            rings += [r for r in _rings(_wire_pts(w)) if len(r) >= 3]
        ps = sorted((Polygon(r[:, [a, b]]).buffer(0) for r in rings), key=lambda p: -p.area)
        geo = None
        for p in ps:
            geo = p if geo is None else geo.symmetric_difference(p)
        if geo is not None:
            parts.append(geo)
    return unary_union(parts) if parts else None


def _section(solid, axis, c):
    """Exact cross-section of ``solid`` by the plane coordinate[axis] = c (shapely geometry or None)."""
    import cadquery as cq
    if axis != 2:
        return None
    bb = solid.BoundingBox()
    size = 2 * max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax)) + 20
    sec = solid.intersect(cq.Face.makePlane(size, size, basePnt=(0, 0, c), dir=(0, 0, 1)))
    faces = [f for f in sec.Faces()]
    return _surface_poly(faces, axis) if faces else None


def _face_pts(face, nu, nv):
    """Points of a face on a grid of its own (u, v) parameters."""
    u0, u1, v0, v1 = face._uvBounds()
    return np.array([[q.x, q.y, q.z] for q in (face.positionAt(u, v)
                                                for u in np.linspace(u0, u1, nu) for v in np.linspace(v0, v1, nv))])


def _cyl_radius(face, axis, center):
    """Radius of a cylindrical face around ``center`` (the solid's axis), from points of the surface."""
    a, b = [k for k in range(3) if k != axis]
    p = _face_pts(face, 5, 3)
    r = np.hypot(p[:, a] - center[0], p[:, b] - center[1])
    return float(np.median(r)), float(r.max() - r.min())


def _holefree(geo):
    """Polygon(s) with holes -> polygons without holes (CSXCAD polygons have none): cut through each hole."""
    from shapely.geometry import LineString, MultiPolygon, Polygon
    from shapely.ops import split
    todo = list(geo.geoms) if isinstance(geo, MultiPolygon) else [geo]
    out = []
    while todo:
        p = todo.pop()
        if p.is_empty or p.area < 1e-6:
            continue
        if not isinstance(p, Polygon):
            todo += [q for q in getattr(p, "geoms", []) if isinstance(q, Polygon)]
            continue
        if not p.interiors:
            out.append(p)
            continue
        cx = p.interiors[0].centroid.x
        x0, y0, x1, y1 = p.bounds
        pieces = split(p, LineString([(cx, y0 - 1), (cx, y1 + 1)]))
        todo += [q for q in pieces.geoms if isinstance(q, Polygon)]
    return out


def _rectilinear(geo) -> bool:
    from shapely.geometry import MultiPolygon
    for p in (geo.geoms if isinstance(geo, MultiPolygon) else [geo]):
        for ring in [p.exterior] + list(p.interiors):
            c = np.array(ring.coords)
            d = np.diff(c, axis=0)
            if np.any((np.abs(d[:, 0]) > 1e-3) & (np.abs(d[:, 1]) > 1e-3)):
                return False
    return True


def _thicken_out(geo, t):
    """Curved thin wall thickened outward (away from the axis) by t mm: union of copies scaled about the axis,
    so the inner surfaces stay put."""
    from shapely import affinity
    from shapely.ops import unary_union
    if t <= 0 or geo is None or geo.is_empty:
        return geo
    x0, y0, x1, y1 = geo.bounds
    rmin = max(1.0, min(np.hypot(x, y) for x, y in [(x0, y0), (x1, y1), (x0, y1), (x1, y0)]) * 0.5)
    rmax = max(np.hypot(x, y) for x, y in [(x0, y0), (x1, y1), (x0, y1), (x1, y0)])
    n = max(2, int(math.ceil(t / 0.25)))
    out = [geo]
    for k in range(1, n + 1):
        s = 1.0 + (t * k / n) / max(rmin, 1e-3)
        s = min(s, 1.0 + (t * k / n) / max(rmax * 0.5, 1e-3)) if rmax > 0 else s
        out.append(affinity.scale(geo, s, s, origin=(0, 0)))
    return unary_union(out).simplify(0.02)


def _poly_pts(p):
    c = np.array(p.exterior.coords)[:-1]
    return [[float(v) for v in c[:, 0]], [float(v) for v in c[:, 1]]]


# ------------------------------------------------------------------ the model
def import_step(path: str | Path, f0_ghz: float, f_hi_ghz: float | None = None, cells_per_lambda: int = 100,
                air_cells_per_lambda: int = 16, slab_mm: float = 1.0) -> dict:
    """Geometry payload of the openEMS script for the STEP model (mm). See the module docstring."""
    f_hi = float(f_hi_ghz or 1.05 * f0_ghz)
    lam_min = 299.792458 / f_hi
    res, res_air = lam_min / cells_per_lambda, lam_min / air_cells_per_lambda
    dmin = 0.5 * res
    import cadquery as cq
    names = step_names(path)
    mats = step_materials(path)
    solids = cq.importers.importStep(str(path)).solids().vals()
    parts, prims, report = [], [], []
    key = {0: [], 1: [], 2: []}
    dish = None
    for i, v in enumerate(solids):
        name = (names[i] if i < len(names) else "") or f"solid{i + 1}"
        layer = mats.get(name, "PEC")
        mat = "air" if re.fullmatch(r"(?i)air|vacuum", layer.strip()) else "metal"
        if mat == "metal" and not re.search(r"(?i)pec|copper|alu|brass|steel|metal|silver|gold", layer):
            report.append((name, f"material «{layer}» treated as PEC"))
        bb = v.BoundingBox()
        lo, hi = np.array([bb.xmin, bb.ymin, bb.zmin]), np.array([bb.xmax, bb.ymax, bb.zmax])
        faces = _faces(v)
        parts.append({"name": name, "mat": mat, "lo": lo, "hi": hi, "faces": faces, "vol": v})
    for P in parts:
        name, lo, hi, faces, v = P["name"], P["lo"], P["hi"], P["faces"], P["vol"]
        if P["mat"] == "air":
            report.append((name, "air (vacuum): skipped"))
            continue
        types = {f["type"] for f in faces}
        # paraboloid reflector: surfaces of revolution about z
        if "Surface of Revolution" in types:
            rev = [f for f in faces if f["type"] == "Surface of Revolution"]
            fits = []
            for f in rev:                          # each surface by itself (front and back are two paraboloids)
                p = _face_pts(f["face"], 41, 41)
                r2 = p[:, 0] ** 2 + p[:, 1] ** 2
                A = np.vstack([np.ones_like(r2), r2]).T
                (z_v, k), *_ = np.linalg.lstsq(A, p[:, 2], rcond=None)
                err = float(np.abs(A @ [z_v, k] - p[:, 2]).max())
                if err > 0.05 or abs(k) < 1e-9:
                    raise ValueError(f"{name}: surface of revolution that is not a paraboloid (error {err:.2f} mm)")
                fits.append((float(z_v), float(k), err, float(np.sqrt(r2.max()))))
            # the reflecting surface faces the focus: the highest vertex when the dish opens to +z
            z_v, k, err, R = max(fits, key=lambda t: t[0] * (1 if t[1] > 0 else -1))
            F = 1.0 / (4.0 * abs(k))
            dish = {"name": name, "D": 2 * R, "f": F, "z_vertex": float(z_v), "opens": 1 if k > 0 else -1}
            report.append((name, f"paraboloid D {2 * R:.1f} mm, f {F:.2f} mm (f/D {F / (2 * R):.4f}), "
                                 f"vertex z {z_v:.2f} mm, max error {err:.3f} mm"))
            continue
        # prism along an axis: caps are planes normal to it, every other face spans the whole length
        axis = None
        for ax in (2, 0, 1):
            caps = [f for f in faces if f["type"] == "Plane" and f["hi"][ax] - f["lo"][ax] < TOL]
            side = [f for f in faces if f not in caps]
            if caps and all(abs(f["lo"][ax] - lo[ax]) < 0.01 and abs(f["hi"][ax] - hi[ax]) < 0.01 for f in side) \
                    and all(abs(f["lo"][ax] - lo[ax]) < 0.01 or abs(f["lo"][ax] - hi[ax]) < 0.01 for f in caps) \
                    and all(f["type"] in ("Plane", "Cylinder") for f in side):
                axis = ax
                break
        if axis is not None:
            a, b = [k for k in range(3) if k != axis]
            cyl = [f for f in side if f["type"] == "Cylinder"]
            planes = [f for f in side if f["type"] == "Plane"]
            c2 = (0.5 * (lo[a] + hi[a]), 0.5 * (lo[b] + hi[b]))
            for f in planes:                       # axis-aligned side planes -> mesh lines
                for kk in (a, b):
                    if f["hi"][kk] - f["lo"][kk] < TOL:
                        key[kk].append(float(f["lo"][kk]))
            key[axis] += [float(lo[axis]), float(hi[axis])]
            if cyl and not planes:
                radii = sorted({round(_cyl_radius(f["face"], axis, c2)[0], 3) for f in cyl})
                st, sp = [0.0] * 3, [0.0] * 3
                st[axis], sp[axis] = float(lo[axis]), float(hi[axis])
                st[a] = sp[a] = float(c2[0])
                st[b] = sp[b] = float(c2[1])
                for r in radii:
                    key[a] += [c2[0] - r, c2[0] + r]
                    key[b] += [c2[1] - r, c2[1] + r]
                key[a].append(c2[0])
                key[b].append(c2[1])
                if len(radii) == 1:
                    prims.append({"kind": "cyl", "start": st, "stop": sp, "r": radii[0], "name": name})
                    report.append((name, f"rod Ø {2 * radii[0]:.2f} mm along {'xyz'[axis]}, "
                                         f"{lo[axis]:.2f}..{hi[axis]:.2f}"))
                elif len(radii) == 2:
                    prims.append({"kind": "shell", "start": st, "stop": sp, "r_in": radii[0], "r_out": radii[1],
                                  "name": name})
                    report.append((name, f"tube Ø {2 * radii[0]:.2f}/{2 * radii[1]:.2f} mm along {'xyz'[axis]}, "
                                         f"{lo[axis]:.2f}..{hi[axis]:.2f}"))
                else:
                    raise ValueError(f"{name}: {len(radii)} radii")
                continue
            if not cyl and len(faces) == 6:
                prims.append({"kind": "box", "start": [float(x) for x in lo], "stop": [float(x) for x in hi],
                              "name": name})
                for kk in (a, b):
                    key[kk] += [float(lo[kk]), float(hi[kk])]
                report.append((name, "box %s..%s" % (np.round(lo, 2).tolist(), np.round(hi, 2).tolist())))
                continue
            cap = [f["face"] for f in caps if abs(f["lo"][axis] - lo[axis]) < 0.01]
            geo = _surface_poly(cap, axis)
            for p in _holefree(geo):
                prims.append({"kind": "poly", "axis": axis, "lo": float(lo[axis]), "hi": float(hi[axis]),
                              "pts": _poly_pts(p), "name": name})
            report.append((name, f"prism along {'xyz'[axis]} {lo[axis]:.2f}..{hi[axis]:.2f}, section "
                                 f"{geo.area:.1f} mm² ({len(_holefree(geo))} polygons)"))
            continue
        # anything else: slabs along z of the exact cross-sections
        zs = sorted({float(lo[2]), float(hi[2])} | {float(f["lo"][2]) for f in faces if f["type"] == "Plane"
                                                     and f["hi"][2] - f["lo"][2] < TOL})
        for f in faces:                            # axis-aligned side planes and plane caps -> mesh lines
            if f["type"] == "Plane":
                for kk in range(3):
                    if f["hi"][kk] - f["lo"][kk] < TOL:
                        key[kk].append(float(f["lo"][kk]))
        bounds = []
        for z0, z1 in zip(zs[:-1], zs[1:]):
            n = max(1, int(math.ceil((z1 - z0) / slab_mm - 1e-9)))
            bounds += [z0 + (z1 - z0) * k / n for k in range(n)]
        bounds.append(zs[-1])
        slabs = []
        for z0, z1 in zip(bounds[:-1], bounds[1:]):
            geo = _section(v, 2, 0.5 * (z0 + z1))
            if geo is None or geo.is_empty:
                continue
            if slabs and abs(slabs[-1][1] - z0) < 1e-6 and slabs[-1][2].symmetric_difference(geo).area < 1e-3 * geo.area:
                slabs[-1][1] = z1
            else:
                slabs.append([z0, z1, geo])
        n_poly, thick = 0, 0.0
        for z0, z1, geo in slabs:
            if not _rectilinear(geo):
                peri = geo.length
                w = 2 * geo.area / peri if peri > 0 else 1e9
                t = max(0.0, MIN_WALL_CELLS * res - w)
                if t > 0:
                    geo = _thicken_out(geo, t)
                    thick = max(thick, t)
            for p in _holefree(geo):
                prims.append({"kind": "poly", "axis": 2, "lo": z0, "hi": z1, "pts": _poly_pts(p), "name": name})
                n_poly += 1
        report.append((name, f"general solid: {len(slabs)} slabs along z of its exact sections ({n_poly} polygons)"
                             + (f", curved walls thickened outward by up to {thick:.2f} mm" if thick else "")))

    # coaxial ports: a tube with rods inside on its axis, flush at its outer end
    tubes = [p for p in prims if p["kind"] == "shell"]
    rods = [p for p in prims if p["kind"] == "cyl"]
    ports = []
    for t in tubes:
        ax = next(k for k in range(3) if abs(t["start"][k] - t["stop"][k]) > TOL)
        a, b = [k for k in range(3) if k != ax]
        inside = [r for r in rods if abs(r["start"][ax] - r["stop"][ax]) > TOL
                  and abs(r["start"][a] - t["start"][a]) < 0.01 and abs(r["start"][b] - t["start"][b]) < 0.01
                  and r["r"] < t["r_in"]]
        if not inside:
            continue
        ends = sorted([t["start"][ax], t["stop"][ax]], key=lambda e: -abs(e))
        e = ends[0]                                   # the end away from the axis of the feed
        pin = [r for r in inside if abs(r["start"][ax] - e) < 0.01 or abs(r["stop"][ax] - e) < 0.01]
        if not pin:
            continue
        s = 1.0 if e > ends[1] else -1.0
        z0 = 60.0 * math.log(t["r_in"] / pin[0]["r"])
        ports.append({"name": t["name"], "axis": ax, "end": round(float(e), 4), "sign": s, "c": [round(t["start"][a], 4), round(t["start"][b], 4)],
                      "r_pin": pin[0]["r"], "r_in": t["r_in"], "r_out": t.get("r_out_model", t["r_out"]), "z0_line_ohm": z0})
    ports.sort(key=lambda p: (0 if re.search(r"tx", p["name"], re.I) else 1 if re.search(r"rx", p["name"], re.I)
                              else 2, p["end"]))
    for k, p in enumerate(ports):
        p["port"] = k + 1
        report.append((p["name"], f"coaxial port {k + 1}: pin Ø {2 * p['r_pin']:.2f}, outer Ø {2 * p['r_in']:.2f} mm "
                                  f"(line {p['z0_line_ohm']:.1f} Ω), at {'xyz'[p['axis']]} = {p['end']:.2f}"))
    # tubes in the far mesh (dish rim) are thickened to the air cells, the others to the feed cells
    if dish is None:
        raise ValueError("no paraboloid reflector in the STEP model")
    for t in tubes:
        rr = res_air if t["r_in"] > 0.5 * 0.5 * dish["D"] else res
        if t["r_out"] - t["r_in"] < MIN_WALL_CELLS * rr:
            t["r_out_model"] = t["r_in"] + MIN_WALL_CELLS * rr
    for t in tubes:                               # the outer surface of a thickened tube is not in the model
        if "r_out_model" in t:
            ax = next(k for k in range(3) if abs(t["start"][k] - t["stop"][k]) > TOL)
            for kk in (k for k in range(3) if k != ax):
                c = t["start"][kk]
                key[kk] = [x for x in key[kk] if abs(abs(x - c) - t["r_out"]) > 1e-3] + [c - t["r_out_model"],
                                                                                         c + t["r_out_model"]]
    for k in key:
        key[k] = _thin_lines(sorted({round(float(x), 4) for x in key[k]}), dmin)

    # rotation: the script wants the beam to -z (dish beyond the feed at +z)
    rot = dish["opens"] > 0
    feed_prims = [p for p in prims if not (p["kind"] == "shell" and p["r_in"] > 0.25 * dish["D"])]
    far_prims = [p for p in prims if p not in feed_prims]
    lo_f = np.min([_pbox(p)[0] for p in feed_prims], axis=0)
    hi_f = np.max([_pbox(p)[1] for p in feed_prims], axis=0)
    z_focus = dish["z_vertex"] + dish["opens"] * dish["f"]
    z_ap = float(lo_f[2]) if rot else float(hi_f[2])      # feed face towards the dish
    tr = _rot if rot else (lambda p: p)
    prims = [tr(p) for p in prims]
    ports = [_rot_port(p) if rot else p for p in ports]
    if rot:
        key = {0: sorted(-x for x in key[0]), 1: key[1], 2: sorted(-z for z in key[2])}
        lo_f, hi_f = np.array([-hi_f[0], lo_f[1], -hi_f[2]]), np.array([-lo_f[0], hi_f[1], -lo_f[2]])
        z_focus, z_ap = -z_focus, -z_ap
    far = [p for p in prims if p.get("name") in {q["name"] for q in far_prims}]
    D, F = dish["D"], dish["f"]
    dish_pl = {"kind": "prime", "D": D, "f": F, "fD": F / D, "focus_mm": z_focus - z_ap, "z_focus": z_focus,
               "struts": {}}
    rim = None
    for p in far:
        if p["kind"] == "shell":
            ax = 2
            rim = {"r_in": p["r_in"], "r_out": p.get("r_out_model", p["r_out"]),
                   "z0": min(p["start"][ax], p["stop"][ax]), "z1": max(p["start"][ax], p["stop"][ax])}
    return {"kind": "step_import", "f0_ghz": float(f0_ghz), "source": Path(path).name,
            "params": {"source": Path(path).name, "cells_per_lambda": cells_per_lambda, "rotated_180_y": rot},
            "prims": [p for p in prims if p not in far], "far_prims": far, "rim": rim, "ports": ports,
            "key": {"xyz"[k]: [float(x) for x in key[k] if lo_f[k] - 2 * res <= x <= hi_f[k] + 2 * res]
                    for k in range(3)},
            "fine_lo": [float(x) for x in lo_f], "fine_hi": [float(x) for x in hi_f],
            "z_aperture": z_ap, "outer_radius": float(max(np.abs(lo_f[:2]).max(), np.abs(hi_f[:2]).max())),
            "r_aperture": float(max(np.abs(lo_f[:2]).max(), np.abs(hi_f[:2]).max())),
            "dish": dish_pl, "report": [list(r) for r in report], "polys": [], "r_input": 0.0, "coax": {}}


def _thin_lines(v, dmin):
    """Two mesh lines closer than dmin (a flat sheet thinner than half a cell) -> one line in the middle."""
    out = []
    for x in v:
        if out and x - out[-1] < dmin:
            out[-1] = 0.5 * (out[-1] + x)
        else:
            out.append(x)
    return out


def _pbox(p):
    if p["kind"] in ("box",):
        return np.minimum(p["start"], p["stop"]), np.maximum(p["start"], p["stop"])
    if p["kind"] in ("cyl", "shell"):
        r = p.get("r_out_model", p.get("r_out", p.get("r")))
        st, sp = np.array(p["start"]), np.array(p["stop"])
        ax = int(np.argmax(np.abs(sp - st)))
        lo, hi = np.minimum(st, sp) - r, np.maximum(st, sp) + r
        lo[ax], hi[ax] = min(st[ax], sp[ax]), max(st[ax], sp[ax])
        return lo, hi
    a, b = _plane_ax(p["axis"])
    lo, hi = np.zeros(3), np.zeros(3)
    lo[a], hi[a] = min(p["pts"][0]), max(p["pts"][0])
    lo[b], hi[b] = min(p["pts"][1]), max(p["pts"][1])
    lo[p["axis"]], hi[p["axis"]] = p["lo"], p["hi"]
    return lo, hi


def _rot(p):
    """180° about y: (x, y, z) -> (-x, y, -z)."""
    q = dict(p)
    f = lambda v: [-v[0], v[1], -v[2]]  # noqa: E731
    if p["kind"] in ("box", "cyl", "shell"):
        q["start"], q["stop"] = f(p["start"]), f(p["stop"])
    else:
        ax = p["axis"]
        q["lo"], q["hi"] = (-p["hi"], -p["lo"]) if ax in (0, 2) else (p["lo"], p["hi"])
        u, w = p["pts"]
        if ax == 0:          # (y, z) -> (y, -z)
            q["pts"] = [list(u), [-x for x in w]]
        elif ax == 1:        # (z, x) -> (-z, -x)
            q["pts"] = [[-x for x in u], [-x for x in w]]
        else:                # (x, y) -> (-x, y)
            q["pts"] = [[-x for x in u], list(w)]
    return q


def _rot_port(p):
    q = dict(p)
    ax = p["axis"]
    if ax in (0, 2):
        q["end"], q["sign"] = -p["end"], -p["sign"]
    a, b = [k for k in range(3) if k != ax]
    c = list(p["c"])
    if a in (0, 2):
        c[0] = -c[0]
    if b in (0, 2):
        c[1] = -c[1]
    q["c"] = c
    return q


# ------------------------------------------------------------------ the script
def default_config(G: dict, **kw) -> DeepConfig:
    """Same settings as the other feed + dish runs: 100 cells/λ in the feed, 16 in the air, end at −35 dB."""
    f0 = G["f0_ghz"]
    base = dict(cells_per_lambda=int(G["params"]["cells_per_lambda"]), air_cells_per_lambda=16, f_lo=0.95 * f0,
                f_hi=1.05 * f0, ff_freqs=[0.95 * f0, f0, 1.05 * f0], n_freq=81, end_db=35.0, symmetry=1,
                nr_ts=1500000, label=f"STEP {G['source']}")
    base.update(DISH_FF)
    base.update(dish=G["dish"])
    base.update(kw)
    return DeepConfig(**base)


def make_script(G: dict, out_dir: str | Path, cfg: DeepConfig | None = None, name: str = "sim.py") -> Path:
    cfg = (cfg or default_config(G)).resolved(G["f0_ghz"])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    c = asdict(cfg)
    c["septum"] = True          # each port radiates one circular polarisation by itself (dish_fullwave.analyze)
    payload = {"format": "feedlab-openems-config", "version": 2, "geometry": G, "config": c, "notes": []}
    (out_dir / "feed.json").write_text(json.dumps(payload, indent=1))
    js = json.dumps(payload, ensure_ascii=True).replace("'", "\\u0027")
    path = out_dir / name
    path.write_text(template().replace("@@CONFIG@@", js).replace("@@NAME@@", path.name), encoding="utf-8")
    return path


def template() -> str:
    a = _TEMPLATE.index("def build(sim_path):")
    b = _TEMPLATE.index("def preview():")
    head = _TEMPLATE[:a].replace('"""FeedLab - openEMS full-wave "deep analysis" of a dish feed. Auto-generated.',
                                 '"""FeedLab LSC - openEMS model imported from a STEP file (feed + dish, coaxial '
                                 'ports). Auto-generated.')
    return head + _BUILD + "\n\n" + _TEMPLATE[b:]


_BUILD = r'''def build(sim_path):
    import numpy as np
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    from openEMS.physical_constants import C0

    unit = 1e-3
    f0, f_lo, f_hi = G["f0_ghz"] * 1e9, C["f_lo"] * 1e9, C["f_hi"] * 1e9
    lam_min = C0 / f_hi / unit
    lam0 = C0 / f0 / unit
    res = lam_min / C["cells_per_lambda"]
    air = int(C.get("air_cells_per_lambda") or 0)
    res_air = lam_min / air if 0 < air < C["cells_per_lambda"] else res
    GR = float(C.get("grading") or 1.4)
    C["symmetry_used"] = 1
    PORTS = G["ports"]
    EXC = min(max(int(C.get("excite_port") or 1), 1), len(PORTS)) - 1
    C["excite_port"] = EXC + 1

    FDTD = openEMS(NrTS=int(C["nr_ts"]), EndCriteria=10 ** (-C["end_db"] / 10.0))
    FDTD.SetGaussExcite(0.5 * (f_lo + f_hi), 0.5 * (f_hi - f_lo))
    FDTD.SetBoundaryCond(["PML_8"] * 6)
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(unit)
    metal = CSX.AddMetal("step_model")

    def add(p, prop, prio=20):
        k = p["kind"]
        if k == "box":
            prop.AddBox(p["start"], p["stop"], priority=prio)
        elif k == "cyl":
            prop.AddCylinder(p["start"], p["stop"], p["r"], priority=prio)
        elif k == "shell":
            ro = float(p.get("r_out_model") or p["r_out"])
            ri = float(p["r_in"])
            prop.AddCylindricalShell(p["start"], p["stop"], 0.5 * (ri + ro), ro - ri, priority=prio)
        elif k == "poly":
            prop.AddLinPoly(points=np.array(p["pts"]), norm_dir="xyz"[p["axis"]], elevation=p["lo"],
                            length=p["hi"] - p["lo"], priority=prio)

    for p in G["prims"]:
        add(p, metal)

    # ---- coaxial ports: the tube is closed by a metal cap one cell beyond its end; the 50 ohm lumped port fills
    # that gap between the end of the pin and the cap (reference plane = end of the connector, like CST's port)
    loads = []
    lo_f, hi_f = np.array(G["fine_lo"], float), np.array(G["fine_hi"], float)
    key = {k: list(G["key"][k]) for k in "xyz"}
    g = 0.9 * res
    for k, pt in enumerate(PORTS):
        ax, s, e = pt["axis"], pt["sign"], pt["end"]
        a, b = [i for i in range(3) if i != ax]
        ro = max(pt["r_out"], pt["r_in"] + MIN_WALL_CELLS * res)
        tcap = MIN_WALL_CELLS * res

        def pnt(along, u=0.0, w=0.0):
            v = [0.0, 0.0, 0.0]
            v[ax], v[a], v[b] = along, pt["c"][0] + u, pt["c"][1] + w
            return v
        metal.AddCylindricalShell(pnt(e), pnt(e + s * g), 0.5 * (pt["r_in"] + ro), ro - pt["r_in"], priority=20)
        metal.AddCylinder(pnt(e + s * g), pnt(e + s * (g + tcap)), ro, priority=20)
        rp = pt["r_pin"]
        st, sp = pnt(min(e, e + s * g), -rp, -rp), pnt(max(e, e + s * g), rp, rp)
        loads.append(FDTD.AddLumpedPort(k + 1, 50.0, st, sp, "xyz"[ax], excite=(1.0 if k == EXC else 0),
                                        priority=30))
        key["xyz"[ax]] += [e, e + s * g, e + s * (g + tcap)]
        key["xyz"[a]] += [pt["c"][0] + d for d in (-ro, -pt["r_in"], -rp, 0.0, rp, pt["r_in"], ro)]
        key["xyz"[b]] += [pt["c"][1] + d for d in (-ro, -pt["r_in"], -rp, 0.0, rp, pt["r_in"], ro)]
        for i, v in ((ax, e + s * (g + tcap)), (a, pt["c"][0] - ro), (a, pt["c"][0] + ro), (b, pt["c"][1] - ro),
                     (b, pt["c"][1] + ro)):
            lo_f[i], hi_f[i] = min(lo_f[i], v), max(hi_f[i], v)
    port = loads[EXC]

    # ---- dish (exact paraboloid, 2 air cells thick behind the reflecting surface) and its rim
    DSH = C["dish"]
    T_D = 2.0 * res_air
    R_D, F_D = 0.5 * float(DSH["D"]), float(DSH["f"])
    Z_V = float(DSH["z_focus"]) + F_D
    r_d = np.linspace(0.0, R_D, 481)
    z_s = Z_V - r_d ** 2 / (4 * F_D)
    CSX.AddMetal("dish").AddRotPoly(points=np.array([list(r_d) + list(r_d[::-1]), list(z_s) + list(z_s[::-1] + T_D)]),
                                    norm_dir="x", elevation=0, rot_axis="z", angle=[0, 2 * np.pi], priority=10)
    C["dish_thickness_mm"] = T_D
    xy_d, z_d = [R_D], [float(z_s[-1]), Z_V, Z_V + T_D]
    RIM = G.get("rim") or {}
    if RIM:
        ri, ro = float(RIM["r_in"]), max(float(RIM["r_out"]), float(RIM["r_in"]) + MIN_WALL_CELLS * res_air)
        CSX.AddMetal("dish_rim").AddCylindricalShell([0, 0, RIM["z0"]], [0, 0, RIM["z1"]], 0.5 * (ri + ro), ro - ri,
                                                     priority=10)
        xy_d += [ri, ro]
        z_d += [RIM["z0"], RIM["z1"]]
    R_MAX = max(xy_d)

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

    def merge(lines):
        out = []
        for v in sorted(set(float(x) for x in lines)):
            if out and v - out[-1] < dmin:
                out[-1] = 0.5 * (out[-1] + v)
                continue
            out.append(v)
        return out

    def graded(kk, lo, hi, ends, far=()):
        inner = merge([v for v in kk if lo <= v <= hi] + [lo, hi])
        inner = list(SmoothMeshLines(np.array(inner), res, ratio=GR))
        allv = np.array(sorted(set(inner + [float(e) for e in ends] + [float(v) for v in far])))
        return SmoothMeshLines(allv, res_air, ratio=GR)

    pad = C["pad_lambda"] * lam0 + 10 * res_air
    m_f = 1.9 * res
    R_END = max(R_MAX, np.abs(lo_f[:2]).max(), np.abs(hi_f[:2]).max()) + pad
    Z_BACK = min(lo_f[2], float(z_s[-1])) - pad
    Z_END = max(hi_f[2], Z_V + T_D) + pad
    fx = [s * v for v in xy_d for s in (1, -1)]
    mesh.SetLines("x", graded(key["x"], lo_f[0] - m_f, hi_f[0] + m_f, (-R_END, R_END), fx))
    mesh.SetLines("y", graded(key["y"], lo_f[1] - m_f, hi_f[1] + m_f, (-R_END, R_END), fx))
    mesh.SetLines("z", graded(key["z"], lo_f[2] - m_f, hi_f[2] + m_f, (Z_BACK, Z_END), z_d))
    x_lines, y_lines, z_lines = mesh.GetLines("x"), mesh.GetLines("y"), mesh.GetLines("z")

    nf_start = [x_lines[10], y_lines[10], z_lines[10]]
    nf_stop = [x_lines[-11], y_lines[-11], z_lines[-11]]
    nf2ff = FDTD.CreateNF2FFBox("nf2ff", nf_start, nf_stop, frequency=[f * 1e9 for f in C["ff_freqs"]])
    info = dict(nx=len(x_lines), ny=len(y_lines), nz=len(z_lines),
                cells=len(x_lines) * len(y_lines) * len(z_lines), res_mm=res,
                min_cell_mm=float(min(np.diff(x_lines).min(), np.diff(y_lines).min(), np.diff(z_lines).min())))
    print("mesh", info, flush=True)
    return dict(FDTD=FDTD, CSX=CSX, port=port, nf2ff=nf2ff, unit=unit, info=info, Z_AP=G["z_aperture"],
                loads=loads, Z_REF=float(DSH["z_focus"]))
'''


def create_jobs(G: dict, cfg: DeepConfig, label: str = "", ports=(1, 2), project: dict | None = None) -> list:
    """One job per port in FeedLab's openEMS work folder (the tab «Full-wave openEMS» follows and opens them)."""
    import dataclasses
    import time
    from . import openems_local
    out = []
    base = Path(G["source"]).stem
    for port in ports:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = openems_local._slug(f"{stamp}_step_{base}_{G['f0_ghz']:g}GHz_p{port}_{label}")
        jd = openems_local.work_dir() / name
        i = 1
        while jd.exists():
            jd = openems_local.work_dir() / f"{name}_{i}"
            i += 1
        c = dataclasses.replace(cfg, excite_port=int(port), label=f"{label or base} porta {port}",
                                openems_root=openems_local.find_install().root or "")
        script = make_script(G, jd, c, name=f"sim_step_{openems_local._slug(base)}.py")
        meta = {"label": c.label, "study": "step", "kind": "step_import", "f_ghz": G["f0_ghz"],
                "created": time.time(), "script": script.name, "cells_per_lambda": c.cells_per_lambda,
                "params": {"source": G["source"], "port": port}, "project": project or {}}
        (jd / "job.json").write_text(json.dumps(meta, indent=1, default=str))
        out.append(jd)
    return out


def scripts_zip(G: dict, cfg: DeepConfig) -> bytes:
    """Both ports' scripts + a runner for another PC (python run_both.py)."""
    import dataclasses
    import io
    import tempfile
    import zipfile
    buf = io.BytesIO()
    nm = "sim_step.py"
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k in range(1, len(G["ports"]) + 1):
            d = Path(td) / f"porta{k}"
            p = make_script(G, d, dataclasses.replace(cfg, excite_port=k), name=nm)
            z.write(p, f"porta{k}/{nm}")
            z.write(d / "feed.json", f"porta{k}/feed.json")
        z.writestr("run_both.py", _RUN_ALL.replace("@@NAME@@", nm).replace("@@N@@", str(len(G["ports"]))))
        z.writestr("LEGGIMI.txt", _README.format(src=G["source"], f=G["f0_ghz"] * 1000, cells=cfg.cells_per_lambda,
                                                 air=cfg.air_cells_per_lambda, n=len(G["ports"]),
                                                 parts="\n".join(f"  {r['Solido']}: {r['Nel modello openEMS']}"
                                                                 for r in report_rows(G, "it"))))
    return buf.getvalue()


_IT = (("air (vacuum): skipped", "aria (vuoto): non serve"), ("paraboloid", "paraboloide"), ("vertex", "vertice"),
       ("max error", "errore massimo"), ("general solid:", "solido generico:"),
       ("slabs along z of its exact sections", "fette lungo z delle sue sezioni esatte"), ("polygons", "poligoni"),
       ("curved walls thickened outward by up to", "pareti curve ispessite verso l'esterno fino a"),
       ("tube", "tubo"), ("rod", "tondino"), ("prism along", "prisma lungo"), ("section", "sezione"),
       ("box", "parallelepipedo"), ("along", "lungo"), ("coaxial port", "porta coassiale"), ("outer", "esterno"),
       ("line", "linea"), ("treated as PEC", "trattato come PEC"), ("material", "materiale"), (" at ", " a "))


def report_rows(G: dict, lang: str | None = None) -> list[dict]:
    """The solids and what each one became, for the table of the app (Italian or English)."""
    from . import i18n
    it = (lang or i18n.get_lang()) == "it"
    rows = []
    for a, b in G["report"]:
        if it:
            for en, tx in _IT:
                b = b.replace(en, tx)
        rows.append({"Solido": a, "Nel modello openEMS": b})
    return rows


_RUN_ALL = r'''# Runs the imported STEP model once per port (port k fed, the others on 50 ohm). python -u run_both.py
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
for k in range(1, @@N@@ + 1):
    d = "porta%d" % k
    print("==", d, flush=True)
    subprocess.run([sys.executable, "-u", "@@NAME@@"], cwd=os.path.join(here, d), check=True)
print("done: porta*/results.json -> FeedLab LSC, tab Full-wave openEMS, Risultati", flush=True)
'''

_README = """FeedLab LSC - modello STEP {src} importato in openEMS, {f:.1f} MHz
Mesh: {cells} celle/lambda nel feed, {air} in aria. Porte coassiali: {n} (una simulazione per porta).

Solidi dello STEP e come sono nel modello:
{parts}

Avvio:      python -u run_both.py        (oppure python -u sim_step.py in ogni cartella)
Anteprima:  python sim_step.py --preview   (modello in AppCSXCAD, senza simulare)
Risultati:  results.json in ogni cartella: caricali in FeedLab LSC, scheda «Full-wave openEMS», «Risultati»
            (guadagno, S11, S12, rapporto assiale, G/T vs elevazione con ANTC).
Serve openEMS >= 0.0.36 con i binding Python (numpy, h5py).
"""
