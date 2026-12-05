# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""3D view of the coaxial connectors mounted on the feed's input guide (Ivan, 5/12/2026).

Shows how the connector goes on the feed: the input tube cut open, the backshort plate at the bottom, the
connector (square flange, threaded body, PTFE through the wall), the probe (centre pin + rod) inside the guide,
the 4 screws and, when the holes are not threaded, the nuts inside. With «exploded» the connector and the screws
come out along their axis, so that the order of the parts is clear. Everything follows the dimensions chosen or
typed in the tab (flange, holes spacing, Ø holes, PTFE, pin, probe position and length).

Axes: z = feed axis (0 = outer face of the base plate), the connector of probe 1 points along +x, the one of
probe 2 along +y. mm.
"""
from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go

from .coax_drawing import BODY

COL = {"tube": "#a5b4c4", "plate": "#7d8b99", "flange": "#c0c6cc", "body": "#d4af37", "ptfe": "#f5f5f0",
       "pin": "#e8a33d", "rod": "#d9480f", "screw": "#495057", "nut": "#868e96"}


def _frame(axis):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(a, t)
    u /= np.linalg.norm(u)
    return a, u, np.cross(a, u)


def cylinder(p0, axis, r, length, n=36, r_in=0.0):
    """Closed cylinder (or tube with r_in > 0) from p0 along axis: (vertices, faces)."""
    a, u, v = _frame(axis)
    p0 = np.asarray(p0, float)
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ring = np.cos(th)[:, None] * u + np.sin(th)[:, None] * v
    rings = [p0 + r * ring, p0 + a * length + r * ring]
    if r_in > 0:
        rings += [p0 + r_in * ring, p0 + a * length + r_in * ring]
    V = np.vstack(rings)
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i)]                       # outside
        if r_in > 0:
            F += [(2 * n + i, 3 * n + j, 2 * n + j), (2 * n + i, 3 * n + i, 3 * n + j)]   # inside
            F += [(i, 2 * n + j, j), (i, 2 * n + i, 2 * n + j)]                           # bottom ring
            F += [(n + i, n + j, 3 * n + j), (n + i, 3 * n + j, 3 * n + i)]               # top ring
    if r_in <= 0:
        c0, c1 = len(V), len(V) + 1
        V = np.vstack([V, p0, p0 + a * length])
        for i in range(n):
            j = (i + 1) % n
            F += [(c0, j, i), (c1, n + i, n + j)]
    return V, np.asarray(F)


def tube_sector(z0, z1, r_in, r_out, th0, th1, n=60):
    """Tube wall between the angles th0 → th1 (radians), closed at the cut faces: the tube cut open."""
    th = np.linspace(th0, th1, n)
    c, s_ = np.cos(th), np.sin(th)
    V = []
    for r, z in ((r_out, z0), (r_out, z1), (r_in, z0), (r_in, z1)):
        V.append(np.stack([r * c, r * s_, np.full(n, z)], 1))
    V = np.vstack(V)
    F = []
    for i in range(n - 1):
        j = i + 1
        for a_, b_ in ((0, n), (2 * n, 3 * n)):                          # outer, inner faces
            F += [(a_ + i, a_ + j, b_ + j), (a_ + i, b_ + j, b_ + i)]
        F += [(i, 2 * n + j, j), (i, 2 * n + i, 2 * n + j)]            # bottom
        F += [(n + i, n + j, 3 * n + j), (n + i, 3 * n + j, 3 * n + i)]  # top
    for k in (0, n - 1):                                                # cut faces
        F += [(k, n + k, 3 * n + k), (k, 3 * n + k, 2 * n + k)]
    return V, np.asarray(F)


def box(center, axis, side, thick):
    """Square plate side × side, thickness thick along axis, starting at center (its inner face)."""
    a, u, v = _frame(axis)
    c = np.asarray(center, float)
    h = side / 2
    V = [c + a * t + u * x + v * y for t in (0, thick) for x in (-h, h) for y in (-h, h)]
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
         (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return np.asarray(V), np.asarray(F)


def hexagon(center, axis, across_flats, thick):
    a, u, v = _frame(axis)
    c = np.asarray(center, float)
    r = across_flats / math.sqrt(3)
    th = np.linspace(0, 2 * math.pi, 6, endpoint=False) + math.pi / 6
    ring = np.cos(th)[:, None] * u + np.sin(th)[:, None] * v
    V = np.vstack([c + r * ring, c + a * thick + r * ring, [c, c + a * thick]])
    F = []
    for i in range(6):
        j = (i + 1) % 6
        F += [(i, j, 6 + j), (i, 6 + j, 6 + i), (12, j, i), (13, 6 + i, 6 + j)]
    return V, np.asarray(F)


def _mesh(V, F, color, name, opacity=1.0, group=None, show=True):
    return go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=F[:, 0], j=F[:, 1], k=F[:, 2], color=color,
                     opacity=opacity, name=name, legendgroup=group or name, showlegend=show, flatshading=False,
                     hovertext=name, hoverinfo="text", lighting=dict(ambient=0.55, diffuse=0.8, specular=0.25,
                                                                   roughness=0.6))


def _nut_af(screw: str) -> float:
    return {"M2": 4.0, "M2.5": 5.0, "M3": 5.5, "M4": 7.0, "4-40 UNC": 6.35, "2-56 UNC": 4.76}.get(screw, 5.5)


def _screw_d(screw: str) -> float:
    return {"M2": 2.0, "M2.5": 2.5, "M3": 3.0, "M4": 4.0, "4-40 UNC": 2.84, "2-56 UNC": 2.18}.get(screw, 3.0)


def parts(launcher, holes, z_base: float = 0.0, z_top: float | None = None, exploded: float = 0.0,
          nuts: bool = False, tr=lambda s: s) -> list:
    """Plotly traces of the input guide with its connectors."""
    con = launcher.con
    R = launcher.guide_diam / 2
    w = launcher.wall
    Ro = R + w
    bd, bl, ft, _ = BODY.get(launcher.connector, BODY["N"])
    z_top = z_top if z_top is not None else max(h["z"] for h in holes) + max(con.flange, 0.15 * launcher.lam_g)
    out = []
    # input tube cut open on the side of the viewer (−y, between −170° and −10°) so the probes inside show
    V, F = tube_sector(z_base, z_top, R, Ro, math.radians(-10), math.radians(190), n=90)
    out.append(_mesh(V, F, COL["tube"], tr("Guida d'ingresso (tubo, sezionato)"), opacity=0.55))
    zp = min(h["z"] for h in holes) - launcher.probe_z[0]                # inner face of the backshort
    V, F = cylinder((0, 0, z_base), (0, 0, 1), Ro, max(zp - z_base, 0.8), n=90)
    out.append(_mesh(V, F, COL["plate"], tr("Piastra di fondo (backshort)"), opacity=1.0))
    sd = _screw_d(con.screw)
    first = True
    for h in holes:
        ang = math.radians(h["angle_deg"])
        ax_ = np.array([math.cos(ang), math.sin(ang), 0.0])                # outward, radial
        tz = np.array([0.0, 0.0, 1.0])
        side = np.cross(tz, ax_)
        c0 = np.array([0.0, 0.0, h["z"]])
        seat = math.sqrt(max(Ro * Ro - (con.flange / 2) ** 2, 0.0))        # flange on the flat seat (spot face)
        ex = exploded
        sh = c0 + ax_ * (seat + ex)
        show = first
        g = lambda k: f"{k}"
        V, F = box(sh, ax_, con.flange, ft)
        out.append(_mesh(V, F, COL["flange"], tr("Flangia del connettore"), group=g("fl"), show=show))
        V, F = cylinder(sh + ax_ * ft, ax_, bd / 2, bl, n=40)
        out.append(_mesh(V, F, COL["body"], _T(tr, "Corpo del connettore {c}", c=launcher.connector), group=g("bd"), show=show))
        V, F = cylinder(c0 + ax_ * (R + ex), ax_, con.ptfe_diam / 2, seat - R + ft + 0.2, n=32)
        out.append(_mesh(V, F, COL["ptfe"], tr("PTFE (passa nel foro centrale)"), group=g("pt"), show=show))
        V, F = cylinder(c0 + ax_ * (R + ex), ax_, con.pin_diam / 2, seat - R + ft + bl * 0.8, n=20)
        out.append(_mesh(V, F, COL["pin"], tr("Pin centrale"), group=g("pn"), show=show))
        V, F = cylinder(c0 + ax_ * (R - launcher.probe_len + ex), ax_, launcher.probe_diam / 2,
                        launcher.probe_len + 0.3, n=24)
        out.append(_mesh(V, F, COL["rod"], tr("Sonda (tondino saldato al pin)"), group=g("rd"), show=show))
        b = con.spacing / 2
        for i, (du, dz) in enumerate(((-b, -b), (b, -b), (b, b), (-b, b))):
            p = c0 + side * du + tz * dz
            s_ex = 2.0 * ex
            r_loc = math.sqrt(max(Ro * Ro - du * du, 0.0))                  # tube surface under this hole
            top = seat + ft
            V, F = cylinder(p + ax_ * (r_loc - (w + 1.0 if nuts else w) + s_ex), ax_, sd / 2,
                            top - r_loc + (w + 1.0 if nuts else w) + 0.1, n=16)
            out.append(_mesh(V, F, COL["screw"], tr("Viti di fissaggio"), group=g("sc"), show=show and i == 0))
            V, F = cylinder(p + ax_ * (top + s_ex), ax_, sd * 0.9, sd * 0.65, n=20)
            out.append(_mesh(V, F, COL["screw"], tr("Viti di fissaggio"), group=g("sc"), show=False))
            if nuts:
                V, F = hexagon(p + ax_ * (r_loc - w - 0.8 * sd - 0.2 - 0.4 * ex), ax_, _nut_af(con.screw), 0.8 * sd)
                out.append(_mesh(V, F, COL["nut"], tr("Dadi (all'interno della guida)"), group=g("nt"), show=show and i == 0))
        first = False
    return out


def _T(tr, s, **kw):
    return tr(s).format(**kw)


def figure(launcher, holes, z_base: float = 0.0, z_top: float | None = None, exploded: float = 0.0,
           nuts: bool = False, tr=lambda s: s, height: int = 560) -> go.Figure:
    fig = go.Figure(parts(launcher, holes, z_base, z_top, exploded, nuts, tr))
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.02),
                      scene=dict(aspectmode="data", xaxis_title="x (mm)", yaxis_title="y (mm)", zaxis_title="z (mm)",
                                 camera=dict(eye=dict(x=1.0, y=-0.95, z=0.35), center=dict(x=0.3, y=0.0, z=-0.05))))
    return fig
