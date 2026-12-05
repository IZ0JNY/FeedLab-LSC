# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""A small piece of dish mesh in 3D, at the real dimensions the user typed, with the dimensions A, B, d marked
as in the input fields (Ivan, 5/12/2026: «così capiscono quali dimensioni devono cambiare»; «qualche maglia»).

Only Mesh3d and line traces: go.Surface and go.Cone drew nothing in FeedLab's Windows window (see app._grid_mesh).
"""
from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go

METAL = "#b8c0c8"
DIM = "#c0392b"          # dimension lines and letters, the same red as the field letters


class _Mesh:
    def __init__(self):
        self.v: list = []
        self.f: list = []

    def add(self, v, f):
        n = len(self.v)
        self.v.extend(map(tuple, v))
        self.f.extend((a + n, b + n, c + n) for a, b, c in f)

    def tube(self, p0, p1, r, n=14):
        """Round wire from p0 to p1 (open ends: they are never seen from the camera)."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        ax /= np.linalg.norm(ax)
        a = np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(ax, a)
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        ring = np.outer(np.cos(t), a) + np.outer(np.sin(t), b)
        v = np.vstack([p0 + r * ring, p1 + r * ring])
        f = []
        for k in range(n):
            k2 = (k + 1) % n
            f += [(k, k2, n + k), (k2, n + k2, n + k)]
        self.add(v, f)

    def strip(self, p0, p1, w, t):
        """Flat strand (expanded metal): width w in the plane of the mesh, thickness t."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        ax /= np.linalg.norm(ax)
        s = np.cross([0, 0, 1.0], ax) * w / 2
        z = np.array([0, 0, t])
        v = [p0 - s, p0 + s, p1 + s, p1 - s, p0 - s + z, p0 + s + z, p1 + s + z, p1 - s + z]
        f = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
             (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
        self.add(v, f)

    def trace(self):
        v = np.asarray(self.v)
        f = np.asarray(self.f)
        return go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color=METAL,
                         flatshading=False, lighting=dict(ambient=0.6, diffuse=0.7, specular=0.5, roughness=0.4),
                         lightposition=dict(x=5e4, y=-5e4, z=1e5), hoverinfo="skip", showscale=False)


def _square(m: _Mesh, A, d, n=3):
    L0, L1 = -0.35 * A, (n + 0.35) * A
    for k in range(n + 1):                      # welded: one layer of wires on top of the other
        m.tube((L0, k * A, d / 2), (L1, k * A, d / 2), d / 2)
        m.tube((k * A, L0, 1.5 * d), (k * A, L1, 1.5 * d), d / 2)
    top = 2 * d
    dims = [("A", (A, -0.2 * A, top), (2 * A, -0.2 * A, top), (0, -1, 0))]
    return dims, top


def _hex(m: _Mesh, A, d, rows=3, cols=3):
    s = A / math.sqrt(3)                       # side of the hexagon; flats facing ±x, width across them = A
    edges = set()
    for r in range(rows):
        for c in range(cols):
            cx, cy = c * A + (A / 2 if r % 2 else 0), r * 1.5 * s
            pts = [(round(cx + s * math.cos(math.radians(30 + 60 * k)), 6),
                    round(cy + s * math.sin(math.radians(30 + 60 * k)), 6)) for k in range(6)]
            for k in range(6):
                edges.add(tuple(sorted((pts[k], pts[(k + 1) % 6]))))
    for (x0, y0), (x1, y1) in edges:
        m.tube((x0, y0, d / 2), (x1, y1, d / 2), d / 2)
    top = d
    c = (A, 0)                                  # the first-row hexagon in the middle: A across its flats
    dims = [("A", (c[0] - A / 2, c[1] - 1.25 * s, top), (c[0] + A / 2, c[1] - 1.25 * s, top), (0, -1, 0))]
    return dims, top


def _expanded(m: _Mesh, A, B, d, n=3):
    t = max(0.3, 0.4 * d)                       # thickness of the sheet: only for the picture
    segs = set()
    for i in range(n):
        for j in range(n):
            for cx, cy in ((i * A, j * B), (i * A + A / 2, j * B + B / 2)):
                if cx > (n - 1) * A or cy > (n - 1) * B:
                    continue
                v = [(cx - A / 2, cy), (cx, cy - B / 2), (cx + A / 2, cy), (cx, cy + B / 2)]
                for k in range(4):
                    segs.add(tuple(sorted((tuple(np.round(v[k], 6)), tuple(np.round(v[(k + 1) % 4], 6))))))
    for (x0, y0), (x1, y1) in segs:
        m.strip((x0, y0, 0), (x1, y1, 0), d, t)
    top = t
    c = (A, B)                                  # a whole diamond in the middle
    dims = [("A", (c[0] - A / 2, c[1] - 0.75 * B, top), (c[0] + A / 2, c[1] - 0.75 * B, top), (0, -1, 0)),
            ("B", (c[0] + 0.85 * A, c[1] - B / 2, top), (c[0] + 0.85 * A, c[1] + B / 2, top), (1, 0, 0))]
    # d: across the strand from the right corner up to the top corner, at its middle
    u = np.array([-A / 2, B / 2]) / math.hypot(A / 2, B / 2)
    nrm = np.array([u[1], -u[0]])               # outwards (down-right)
    mid = np.array([c[0] + A / 4, c[1] + B / 4])
    p0, p1 = mid - nrm * d / 2, mid + nrm * d / 2
    dims.append(("d", (*p0, top), (*p1, top), (nrm[0], nrm[1], 0)))
    return dims, top


def _perforated(m: _Mesh, A, B, t=None, n=3, rows=3):
    show_t = t is not None
    t = t if t else max(0.5, min(1.5, 0.12 * A))
    h = A / math.sqrt(3)                        # Voronoi cell of a 60° lattice: hexagon with flats facing ±x
    N = 36
    ang = np.linspace(0, 2 * math.pi, N, endpoint=False)
    holes = []
    for r in range(rows):
        for c in range(n):
            holes.append((c * A + (A / 2 if r % 2 else 0), r * A * math.sqrt(3) / 2))
    for cx, cy in holes:
        circ = np.column_stack([B / 2 * np.cos(ang), B / 2 * np.sin(ang)])
        # the hexagon border along the same rays (flats at 0°, 60°... from the centre: distance A/2)
        a_rel = ((ang + math.pi / 6) % (math.pi / 3)) - math.pi / 6
        rad = (A / 2) / np.cos(a_rel)
        hexb = np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])
        for z in (0.0, t):
            v = np.vstack([np.column_stack([circ + (cx, cy), np.full(N, z)]),
                           np.column_stack([hexb + (cx, cy), np.full(N, z)])])
            f = []
            for k in range(N):
                k2 = (k + 1) % N
                f += [(k, N + k, N + k2), (k, N + k2, k2)]
            m.add(v, f)
        v = np.vstack([np.column_stack([circ + (cx, cy), np.zeros(N)]),
                       np.column_stack([circ + (cx, cy), np.full(N, t)])])
        m.add(v, [(k, (k + 1) % N, N + k) for k in range(N)] + [((k + 1) % N, N + (k + 1) % N, N + k)
                                                                 for k in range(N)])
    top = t
    c0, c1 = holes[n + 0], holes[n + 1]         # two neighbours in the middle row
    yA = c0[1] - 0.62 * A
    dims = [("A", (c0[0], yA, top), (c1[0], yA, top), (0, -1, 0), [c0, c1]),
            ("B", (c1[0] - B / 2, c1[1], top), (c1[0] + B / 2, c1[1], top), (0, 1, 0))]
    if show_t:                                  # t: on the wall of the right hole of the middle row, vertical
        x = c1[0] + B / 2
        dims.append(("t", (x, c1[1], 0.0), (x, c1[1], t), (1, 0, 0)))
    return dims, top


def _dim_lines(dims, top, scale):
    """Dimension lines: the line, two arrow heads, extension lines to the part, and the letter."""
    xs, ys, zs, notes = [], [], [], []

    def seg(a, b):
        xs.extend([a[0], b[0], None]); ys.extend([a[1], b[1], None]); zs.extend([a[2], b[2], None])

    for item in dims:
        lab, p0, p1, out = item[:4]
        p0, p1, out = np.asarray(p0, float), np.asarray(p1, float), np.asarray(out, float)
        seg(p0, p1)
        u = (p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-9)
        w = np.cross([0, 0, 1.0], u)
        if np.linalg.norm(w) < 1e-6:              # vertical quote (sheet thickness): heads in the plane of `out`
            w = out / max(np.linalg.norm(out), 1e-9)
        L = np.linalg.norm(p1 - p0)
        hl = 0.035 * scale
        if L > 3 * hl:                            # arrow heads inside, pointing out to the ends
            for p, sg in ((p0, 1), (p1, -1)):
                seg(p, p + sg * u * hl + w * hl * 0.45)
                seg(p, p + sg * u * hl - w * hl * 0.45)
        else:                                     # thin wire: arrows outside, pointing in to the wire
            for p, sg in ((p0, -1), (p1, 1)):
                seg(p, p + sg * u * 2.5 * hl)
                seg(p, p + sg * u * hl + w * hl * 0.45)
                seg(p, p + sg * u * hl - w * hl * 0.45)
        if len(item) > 4:                         # extension lines from the hole centres
            for (cx, cy), p in zip(item[4], (p0, p1)):
                seg((cx, cy, top), p - out * 0.02 * scale)
        mid = (p0 + p1) / 2 + out * (0.07 if L > 3 * hl else 0.12) * scale
        notes.append(dict(x=mid[0], y=mid[1], z=max(top, mid[2]), text=f"<b>{lab}</b>", showarrow=False,
                          font=dict(size=17, color=DIM), bgcolor="rgba(255,255,255,0.85)"))
    tr = go.Scatter3d(x=xs, y=ys, z=zs, mode="lines", line=dict(color=DIM, width=4), hoverinfo="skip")
    return tr, notes


def figure(kind: str, A: float, B: float | None = None, d: float | None = None, height: int = 320, fill: float = 1.6,
           t: float | None = None) -> go.Figure:
    """A piece of mesh of `kind` (square, hex, expanded, perforated: see reflector.MESH_KINDS) with its quotes."""
    m = _Mesh()
    if kind == "square":
        dims, top = _square(m, A, d)
    elif kind == "hex":
        dims, top = _hex(m, A, d)
    elif kind == "expanded":
        dims, top = _expanded(m, A, B, d)
    elif kind == "perforated":
        dims, top = _perforated(m, A, B, t)
    else:
        raise ValueError(kind)
    v = np.asarray(m.v)
    scale = float(np.ptp(v[:, :2], axis=0).max())
    if kind in ("square", "hex"):
        # d: the wire is thin next to A, so its quote goes on the end of a wire, across the diameter
        if kind == "square":
            x_end = -0.35 * A                   # free end of the lower wire at y = 2A
            dims.append(("d", (x_end, 2 * A - d / 2, d / 2), (x_end, 2 * A + d / 2, d / 2), (-1, 0, 0)))
        else:
            x = A - A / 2                       # left flat of the middle hexagon, vertical wire
            dims.append(("d", (x - d / 2, 0.0, top), (x + d / 2, 0.0, top), (-1, 0, 0)))
    tr, notes = _dim_lines(dims, top, scale)
    fig = go.Figure([m.trace(), tr])
    # orthographic camera: aspectratio 1 spans about 0.46 of the plot height (see app._ORTHO); the longest side
    # gets the size that keeps the whole piece and its quotes inside the plot
    xyz = np.array([[c for c in (tr.x[i], tr.y[i], tr.z[i])] for i in range(len(tr.x)) if tr.x[i] is not None])
    allp = np.vstack([v, xyz])
    span = np.ptp(allp, axis=0)
    span = np.maximum(span, 0.02 * span.max()) / span.max()
    k = fill
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)",
                      scene=dict(aspectmode="manual", aspectratio=dict(x=k * span[0], y=k * span[1], z=k * span[2]),
                                 annotations=notes,
                                 xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False),
                                 camera=dict(eye=dict(x=0.12, y=-0.8, z=2.2), up=dict(x=0, y=0, z=1),
                                             projection=dict(type="orthographic")),
                                 dragmode="turntable"))
    return fig
