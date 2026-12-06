# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Construction files of a septum feed (feedlab.septum): DXF for the laser/waterjet or the shears (septum,
back plate, flat pattern of the guide with the connector holes), STEP/STL of the whole feed, PDF drawing.

The septum is a flat sheet: its DXF is drawn 1:1 in mm, the staircase on the wall side and the full-height part at
the back. It is soldered (or riveted on small tabs) along the wall it stands on and to the back plate.
"""
from __future__ import annotations

import io
import math
from pathlib import Path

import numpy as np

from .probe import CONNECTORS
from .septum import SeptumFeed, connector_holes, probe_points, sheet_development, summary


# ------------------------------------------------------------------ DXF (R12, LINE/CIRCLE/TEXT: every CAD reads it)
class Dxf:
    LAYERS = {"CUT": 7, "HOLES": 1, "BEND": 5, "SEPTUM": 30, "TEXT": 3, "DIM": 8}

    def __init__(self):
        self.ent: list[str] = []

    def line(self, p, q, layer="CUT"):
        self.ent += ["0", "LINE", "8", layer, "10", f"{p[0]:.4f}", "20", f"{p[1]:.4f}", "30", "0.0",
                     "11", f"{q[0]:.4f}", "21", f"{q[1]:.4f}", "31", "0.0"]

    def poly(self, pts, layer="CUT", closed=True):
        n = len(pts)
        for i in range(n if closed else n - 1):
            self.line(pts[i], pts[(i + 1) % n], layer)

    def circle(self, c, r, layer="HOLES"):
        self.ent += ["0", "CIRCLE", "8", layer, "10", f"{c[0]:.4f}", "20", f"{c[1]:.4f}", "30", "0.0",
                     "40", f"{r:.4f}"]

    def text(self, p, s, h=3.0, layer="TEXT"):
        s = s.encode("ascii", "replace").decode("ascii")
        self.ent += ["0", "TEXT", "8", layer, "10", f"{p[0]:.4f}", "20", f"{p[1]:.4f}", "30", "0.0",
                     "40", f"{h:.3f}", "1", s]

    def text_lines(self) -> str:
        head = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4",
                "0", "ENDSEC", "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(self.LAYERS))]
        for name, col in self.LAYERS.items():
            head += ["0", "LAYER", "2", name, "70", "0", "62", str(col), "6", "CONTINUOUS"]
        head += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
        return "\n".join(head + self.ent + ["0", "ENDSEC", "0", "EOF"]) + "\n"


def septum_dxf(feed: SeptumFeed) -> str:
    """The septum sheet 1:1: x = along the feed axis (0 = back plate), y = height from the wall."""
    d = Dxf()
    pts = [(z, u) for u, z in feed.septum_outline()]
    d.poly(pts)
    d.text((2.0, -6.0), f"SETTO / SEPTUM {feed.kind.upper()} {feed.f_ghz * 1000:.1f} MHz  sheet {feed.septum_t:g} mm",
           h=max(2.5, 0.02 * feed.size))
    d.text((2.0, -6.0 - 1.6 * max(2.5, 0.02 * feed.size)),
           "edge y=0: on the guide wall; edge x=0: on the back plate", h=max(2.0, 0.015 * feed.size))
    return d.text_lines()


def back_plate_dxf(feed: SeptumFeed) -> str:
    """Back plate (closes the guide): square = side + 2 wall (it covers the tube end), round = disc."""
    d = Dxf()
    ext = feed.size + 2 * feed.wall
    if feed.shape == "square":
        h = 0.5 * ext
        d.poly([(-h, -h), (h, -h), (h, h), (-h, h)])
    else:
        d.circle((0.0, 0.0), 0.5 * ext, layer="CUT")
    # where the septum stands (thin rectangle, for reference while soldering)
    t = 0.5 * feed.septum_t
    d.poly([(-feed.half, -t), (feed.half, -t), (feed.half, t), (-feed.half, t)], layer="BEND")
    d.text((-0.45 * ext, -0.5 * ext - 6), f"BACK PLATE {feed.back_t:g} mm - septum line on layer BEND", h=3.0)
    return d.text_lines()


def development_dxf(feed: SeptumFeed) -> str:
    """Flat pattern of the guide wall with the connector holes (x = around, y = along the axis, 0 = back)."""
    dev = sheet_development(feed)
    d = Dxf()
    W, L = dev["width"], dev["length"]
    d.poly([(0, 0), (W, 0), (W, L), (0, L)])
    for b in dev["bends"]:
        d.line((b, 0), (b, L), layer="BEND")
    for u in dev.get("septum_u", []):
        d.line((u, 0), (u, feed.septum_len), layer="SEPTUM")
    for u in dev.get("septum_full_u", []):
        d.line((u, 0), (u, feed.steps[0][0]), layer="SEPTUM")
    for h in dev["holes"]:
        d.circle((h["u"], h["z"]), 0.5 * h["dia"])
    d.text((2, -8), f"GUIDE {feed.shape} {feed.f_ghz * 1000:.1f} MHz sheet {feed.wall:g} mm - "
                    f"{'bend lines on BEND, ' if dev['bends'] else ''}septum lines on SEPTUM, holes on HOLES", h=3.0)
    return d.text_lines()


# ------------------------------------------------------------------ 3D (CadQuery)
def solid(feed: SeptumFeed, holes: bool = True, probes: bool = True, septum_sheet: bool = True):
    """CadQuery Workplane with the whole feed: guide + back plate, septum, probes, choke (z = 0 at the inner face
    of the back plate)."""
    import cadquery as cq
    H, t, L, tb = feed.half, feed.wall, feed.length, feed.back_t
    if feed.shape == "square":
        body = cq.Workplane("XY").workplane(offset=-tb).rect(2 * (H + t), 2 * (H + t)).extrude(L + tb)
        body = body.cut(cq.Workplane("XY").rect(2 * H, 2 * H).extrude(L + 1))
    else:
        body = cq.Workplane("XY").workplane(offset=-tb).circle(H + t).extrude(L + tb)
        body = body.cut(cq.Workplane("XY").circle(H).extrude(L + 1))
    if feed.shape == "round" and feed.seat == "flat":    # spot face under each connector flange
        from .septum import seat_info
        si, a = seat_info(feed), feed.con.flange
        for p in probe_points(feed):
            s_ = 1 if p["y"] > 0 else -1
            y0 = si["flange_x"] if s_ > 0 else -(si["R_out"] + 1.0)
            body = body.cut(cq.Workplane("XY").box(a, si["R_out"] + 1.0 - si["flange_x"], a, centered=(True, False, True))
                            .translate((0, y0, p["z"])))
    if holes:
        for h in connector_holes(feed):
            y0 = feed.wall_y(0.0) if h["port"] == 1 else -feed.wall_y(0.0)
            s = 1 if h["port"] == 1 else -1
            cyl = (cq.Workplane("XZ", origin=(h["u"], y0 + s * (t + 3), h["z"]))
                   .circle(0.5 * h["dia"]).extrude(s * (t + 6)))
            body = body.cut(cyl)
    if feed.choke is not None:
        c = feed.choke
        z_rim = L - c.setback
        z_bot = z_rim - c.depth - c.wall
        cup = cq.Workplane("XY").workplane(offset=z_bot).circle(0.5 * c.diam + c.wall).extrude(c.depth + c.wall)
        cup = cup.cut(cq.Workplane("XY").workplane(offset=z_bot + c.wall).circle(0.5 * c.diam).extrude(c.depth + 1))
        inner = (cq.Workplane("XY").workplane(offset=z_bot).rect(2 * H, 2 * H) if feed.shape == "square" else
                 cq.Workplane("XY").workplane(offset=z_bot).circle(H)).extrude(c.depth + c.wall + 1)
        body = body.union(cup.cut(inner))
    # septum: the staircase extruded across its thickness, standing on the wall x = -H
    if septum_sheet:
        body = body.union(septum_solid(feed))
    for p in (probe_points(feed) if probes else []):
        s = 1 if p["y"] > 0 else -1
        rod = (cq.Workplane("XZ", origin=(0, p["y"], p["z"])).circle(0.5 * feed.probe_diam)
               .extrude(s * feed.probe_len))
        body = body.union(rod)
    return body


def septum_solid(feed: SeptumFeed):
    """The septum sheet in place: the staircase extruded across its thickness, standing on the wall x = −H."""
    import cadquery as cq
    H, t, L = feed.half, feed.wall, feed.length
    out = [(u - H, z) for u, z in feed.septum_outline()]
    sep = (cq.Workplane("XZ", origin=(0, 0.5 * feed.septum_t, 0)).polyline(out).close()
           .extrude(feed.septum_t))
    if feed.shape == "round":                       # trim the full-height part to the round wall
        sep = sep.intersect(cq.Workplane("XY").circle(H + 0.5 * t).extrude(L))
    return sep


def launcher_view(feed: SeptumFeed):
    """The septum's connectors seen as the «Coaxial input» launcher of the other feeds (coax3d, saddle adapter)."""
    from types import SimpleNamespace
    return SimpleNamespace(con=feed.con, guide_diam=feed.size, wall=feed.wall, connector=feed.connector,
                           seat=feed.seat if feed.shape == "round" else "shim", fix=feed.fix,
                           probe_z=[feed.probe_z], probe_len=feed.probe_len, probe_diam=feed.probe_diam,
                           lam_g=feed.lam_g, ports=2)


def saddle_bytes(feed: SeptumFeed, fmt: str = "step") -> bytes:
    """Saddle adapter between the round guide and the flat connector flange (OM6AA), one per connector."""
    import tempfile
    from types import SimpleNamespace
    import cadquery as cq
    from .cad import saddle_solid
    s = saddle_solid(SimpleNamespace(coax=launcher_view(feed)))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / f"saddle.{fmt}"
        if fmt == "stl":
            cq.exporters.export(s, str(p), tolerance=0.02, angularTolerance=0.1)
        else:
            cq.exporters.export(s, str(p))
        return p.read_bytes()


def holes_3d(feed: SeptumFeed) -> list:
    """Connector positions in the form coax3d.parts wants (angle about the axis, z): port 1 on +y, port 2 on −y."""
    return [{"angle_deg": 90.0 if p["port"] == 1 else 270.0, "z": p["z"], "port": p["port"]} for p in probe_points(feed)]


def _tess(shape, tol):
    v, f = shape.val().tessellate(tol, 0.2)
    return np.array([(p.x, p.y, p.z) for p in v]), np.array(f, dtype=int)


def full_figure(feed: SeptumFeed, cut: bool = True, exploded: bool = False, tr=lambda s: s, height: int = 620):
    """The whole feed as it is built (Ivan, 6/12/2026): guide, back plate, choke, septum, and the two N/SMA
    connectors with flange, PTFE, pin, probe, 4 screws each, nuts inside (through holes) and saddle or spot face
    (round guide). cut: the x > 0, y < 0 quarter of the guide removed, to see the septum inside."""
    import cadquery as cq
    import plotly.graph_objects as go
    from . import coax3d
    tol = max(0.1, feed.lam0 / 250)
    body = solid(feed, probes=False, septum_sheet=False)
    R = feed.outer_radius + 5.0
    if cut:
        body = body.cut(cq.Workplane("XY").workplane(offset=-feed.back_t - 1).center(R / 2, -R / 2).rect(R, R)
                        .extrude(feed.length + feed.back_t + 2))
    traces = []
    V, F = _tess(body, tol)
    traces.append(coax3d._mesh(V, F, "#a5b4c4", tr("Guida e piastra di fondo") + (" " + tr("(sezionata)") if cut else ""),
                               opacity=1.0))
    V, F = _tess(septum_solid(feed), tol)
    traces.append(coax3d._mesh(V, F, "#c9772b", tr("Setto"), opacity=1.0))
    lau = launcher_view(feed)
    ex = feed.con.flange * 1.2 if exploded else 0.0
    traces += coax3d.parts(lau, holes_3d(feed), exploded=ex, nuts=feed.fix == "nut", tr=tr, tube=False)
    for t_ in traces:                  # feed lying down: axis along the plot x, septum in the vertical plane
        x, y, z = t_.x, t_.y, t_.z
        t_.update(x=z, y=y, z=x)
    fig = go.Figure(traces)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.02),
                      scene=dict(aspectmode="data", xaxis_title=tr("asse del feed (mm)"), yaxis_title="y (mm)",
                                 zaxis_title="x (mm)", camera=dict(eye=dict(x=0.35, y=-1.6, z=0.9))))
    return fig


def step_bytes(feed: SeptumFeed) -> bytes:
    import tempfile
    import cadquery as cq
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "feed.step"
        cq.exporters.export(solid(feed), str(p))
        return p.read_bytes()


def stl_bytes(feed: SeptumFeed, tol: float | None = None) -> bytes:
    import tempfile
    import cadquery as cq
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "feed.stl"
        cq.exporters.export(solid(feed), str(p), tolerance=tol or max(0.05, 0.001 * feed.size), angularTolerance=0.2)
        return p.read_bytes()


def septum_step_bytes(feed: SeptumFeed) -> bytes:
    """Only the septum sheet (to nest it in a laser/CAM program that wants a solid)."""
    import tempfile
    import cadquery as cq
    out = [(z, u) for u, z in feed.septum_outline()]
    sep = cq.Workplane("XY").polyline(out).close().extrude(feed.septum_t)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "septum.step"
        cq.exporters.export(sep, str(p))
        return p.read_bytes()


# ------------------------------------------------------------------ 3D preview (plotly, no CadQuery needed)
def figure(feed: SeptumFeed, height: int = 520):
    """Light 3D view: guide wall (transparent), septum, probes, connectors, choke."""
    import plotly.graph_objects as go
    H, L, t = feed.half, feed.length, feed.wall
    traces = []
    if feed.shape == "square":
        X = [-H, H, H, -H, -H, H, H, -H]
        Y = [-H, -H, H, H, -H, -H, H, H]
        Z = [0, 0, 0, 0, L, L, L, L]
        traces.append(go.Mesh3d(x=X, y=Y, z=Z, i=[0, 0, 1, 1, 2, 2, 3, 3, 0, 0], j=[1, 4, 2, 5, 3, 6, 0, 7, 1, 2],
                                k=[5, 5, 6, 6, 7, 7, 4, 4, 2, 3], color="#9aa6b2", opacity=0.25, name="guida",
                                hoverinfo="name"))
    else:
        th = np.linspace(0, 2 * np.pi, 49)
        zz = np.array([0, L])
        TH, ZZ = np.meshgrid(th, zz)
        traces.append(go.Surface(x=H * np.cos(TH), y=H * np.sin(TH), z=ZZ, opacity=0.25, showscale=False,
                                 colorscale=[[0, "#9aa6b2"], [1, "#9aa6b2"]], name="guida", hoverinfo="name"))
        disc = go.Surface(x=np.outer(np.linspace(0, H, 2), np.cos(th)), y=np.outer(np.linspace(0, H, 2), np.sin(th)),
                          z=np.zeros((2, 49)), opacity=0.5, showscale=False,
                          colorscale=[[0, "#7d8793"], [1, "#7d8793"]], hoverinfo="skip")
        traces.append(disc)
    out = feed.septum_outline()
    xs = [u - H for u, _ in out]
    zs = [z for _, z in out]
    # septum as a filled flat polygon in y = 0 (fan triangulation from the wall corner, monotone staircase)
    vx, vz, I, J, K = [], [], [], [], []
    z0 = 0.0
    for Ls, h in feed.steps:
        x1 = -H + min(h, 2 * H)
        if feed.shape == "round" and h >= 2 * H - 1e-6:
            x1 = H
        b = len(vx)
        vx += [-H, x1, x1, -H]
        vz += [z0, z0, z0 + Ls, z0 + Ls]
        I += [b, b]
        J += [b + 1, b + 2]
        K += [b + 2, b + 3]
        z0 += Ls
    traces.append(go.Mesh3d(x=vx, y=[0.0] * len(vx), z=vz, i=I, j=J, k=K, color="#c9772b", opacity=0.95,
                            name="setto", hoverinfo="name"))
    traces.append(go.Scatter3d(x=xs + [xs[0]], y=[0.0] * (len(xs) + 1), z=zs + [zs[0]], mode="lines",
                               line=dict(color="#7a3e0d", width=4), hoverinfo="skip", showlegend=False))
    con = feed.con
    for p in probe_points(feed):
        s = 1 if p["y"] > 0 else -1
        traces.append(go.Scatter3d(x=[0, 0], y=[p["y"], p["y"] - s * feed.probe_len], z=[p["z"], p["z"]],
                                   mode="lines", line=dict(color="#d4a017", width=9),
                                   name=f"sonda {p['port']}", hoverinfo="name"))
        f = 0.5 * con.flange
        yy = p["y"] + s * t
        traces.append(go.Scatter3d(x=[-f, f, f, -f, -f], y=[yy] * 5, z=[p["z"] - f, p["z"] - f, p["z"] + f,
                                                                        p["z"] + f, p["z"] - f],
                                   mode="lines", line=dict(color="#2b6cb0", width=5),
                                   name=f"{feed.connector} porta {p['port']}", hoverinfo="name"))
    if feed.choke is not None:
        c = feed.choke
        th = np.linspace(0, 2 * np.pi, 61)
        rc = 0.5 * c.diam
        z_rim = L - c.setback
        TH, ZZ = np.meshgrid(th, np.array([z_rim - c.depth, z_rim]))
        traces.append(go.Surface(x=rc * np.cos(TH), y=rc * np.sin(TH), z=ZZ, opacity=0.2, showscale=False,
                                 colorscale=[[0, "#6b7d8f"], [1, "#6b7d8f"]], name="choke", hoverinfo="name"))
    # lay the feed down: plot axes (z, x, y), the feed axis horizontal
    for tr in traces:
        x, y, z = tr.x, tr.y, tr.z
        tr.update(x=z, y=x, z=y)
    fig = go.Figure(traces)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
                      scene=dict(aspectmode="data", xaxis_title="z (asse) mm", yaxis_title="x mm", zaxis_title="y mm",
                                 camera=dict(eye=dict(x=0.9, y=-1.5, z=0.9), up=dict(x=0, y=0, z=1))))
    return fig


# ------------------------------------------------------------------ PDF drawing (matplotlib)
def _dim(ax, p, q, text, off, vertical=False, fs=7):
    (x0, y0), (x1, y1) = p, q
    if vertical:
        xa = x0 + off
        ax.annotate("", (xa, y0), (xa, y1), arrowprops=dict(arrowstyle="<->", lw=0.6))
        ax.plot([x0, xa], [y0, y0], lw=0.3, color="k")
        ax.plot([x1, xa], [y1, y1], lw=0.3, color="k")
        ax.text(xa + 0.01 * abs(off) + 1, 0.5 * (y0 + y1), text, fontsize=fs, va="center", rotation=90)
    else:
        ya = y0 + off
        ax.annotate("", (x0, ya), (x1, ya), arrowprops=dict(arrowstyle="<->", lw=0.6))
        ax.plot([x0, x0], [y0, ya], lw=0.3, color="k")
        ax.plot([x1, x1], [y1, ya], lw=0.3, color="k")
        ax.text(0.5 * (x0 + x1), ya + (1.5 if off > 0 else -4.5), text, fontsize=fs, ha="center")


def drawing_pdf(feed: SeptumFeed, path: str | Path | None = None, title: str | None = None) -> bytes:
    """A3 landscape: 1) septum to cut, dimensioned; 2) section, front view, connector holes; 3) flat pattern."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Circle, Polygon, Rectangle

    title = title or f"Feed septum {feed.kind.upper()} - {feed.f_ghz * 1000:.1f} MHz"
    buf = io.BytesIO()
    A3 = (16.54, 11.69)
    with PdfPages(buf) as pdf:
        # ---- 1: septum
        fig = plt.figure(figsize=A3)
        ax = fig.add_axes([0.05, 0.22, 0.9, 0.68])
        pts = [(z, u) for u, z in feed.septum_outline()]
        ax.add_patch(Polygon(pts, closed=True, fc="#f3d9b8", ec="k", lw=1.0))
        z = 0.0
        S = feed.size
        for i, (Ls, h) in enumerate(feed.steps):
            _dim(ax, (z, h), (z + Ls, h), f"{Ls:.1f}", 0.06 * S + (0.05 * S if i % 2 else 0))
            _dim(ax, (z + Ls, 0), (z + Ls, h), f"{h:.1f}", 0.012 * feed.septum_len, vertical=True)
            z += Ls
        _dim(ax, (0, 0), (feed.septum_len, 0), f"{feed.septum_len:.1f}", -0.12 * S)
        ax.text(0, -0.25 * S, "Bordo inferiore: contro la parete della guida (saldare). Bordo sinistro: contro la "
                              "piastra di fondo.\nLower edge: on the guide wall (solder). Left edge: on the back plate.",
                fontsize=9, va="top")
        ax.set_aspect("equal")
        ax.set_xlim(-0.05 * feed.septum_len, 1.08 * feed.septum_len)
        ax.set_ylim(-0.35 * S, 1.3 * S)
        ax.axis("off")
        fig.text(0.05, 0.94, f"{title} — SETTO / SEPTUM", fontsize=15, weight="bold")
        fig.text(0.05, 0.915, f"Lamiera {feed.septum_t:g} mm (Al, ottone o rame). Quote in mm, tolleranza ±"
                              f"{max(0.1, round(0.002 * feed.lam0, 1)):g} mm. Il DXF 1:1 è nel pacchetto.",
                 fontsize=10)
        _table(fig, feed, [0.05, 0.03, 0.9, 0.16])
        pdf.savefig(fig)
        plt.close(fig)

        # ---- 2: section + front view
        fig = plt.figure(figsize=A3)
        ax = fig.add_axes([0.04, 0.1, 0.62, 0.8])
        H, t, L, tb = feed.half, feed.wall, feed.length, feed.back_t
        ax.add_patch(Rectangle((-tb, -H - t), tb, 2 * (H + t), fc="#bbb", ec="k"))
        ax.add_patch(Rectangle((0, H), L, t, fc="#bbb", ec="k"))
        ax.add_patch(Rectangle((0, -H - t), L, t, fc="#bbb", ec="k"))
        # the septum lies in y = 0: in this section (x = 0) it is the thin strip where it is taller than H
        z_cross = 0.0
        for Ls, h in feed.steps:
            if h <= H + 1e-6:
                break
            z_cross += Ls
        ax.add_patch(Rectangle((0, -0.5 * feed.septum_t), max(z_cross, 0.5), max(feed.septum_t, 0.004 * H),
                               fc="#c9772b", ec="#7a3e0d"))
        ax.plot([z_cross, feed.septum_len], [0, 0], color="#c9772b", lw=0.8, ls=":")
        ax.text(0.5 * feed.septum_len, 0.03 * H, "setto (qui di taglio; gradini a pag. 1)", fontsize=7, ha="center")
        for p in probe_points(feed):
            s = 1 if p["y"] > 0 else -1
            ax.add_patch(Rectangle((p["z"] - 0.5 * feed.probe_diam, p["y"] - s * feed.probe_len if s > 0 else p["y"]),
                                   feed.probe_diam, feed.probe_len, fc="#d4a017", ec="k"))
            ax.text(p["z"], p["y"] + s * (t + 0.08 * H), f"{feed.connector} - porta {p['port']}", ha="center",
                    fontsize=8)
        if feed.choke is not None:
            c = feed.choke
            zr = L - c.setback
            for s in (1, -1):
                ax.add_patch(Rectangle((zr - c.depth - c.wall, s * (H + t) if s > 0 else -0.5 * c.diam - c.wall),
                                       c.wall, 0.5 * c.diam + c.wall - H - t, fc="#bbb", ec="k"))
                ax.add_patch(Rectangle((zr - c.depth - c.wall, s * 0.5 * c.diam if s > 0 else -0.5 * c.diam - c.wall),
                                       c.depth + c.wall, c.wall, fc="#bbb", ec="k"))
        _dim(ax, (0, H + t), (L, H + t), f"{L:.1f}", 0.35 * H)
        _dim(ax, (0, -H - t), (feed.probe_z, -H - t), f"{feed.probe_z:.1f}", -0.3 * H)
        _dim(ax, (0, -H - t), (feed.septum_len, -H - t), f"{feed.septum_len:.1f}", -0.55 * H)
        _dim(ax, (L, -H), (L, H), f"{feed.size:.1f}", 0.04 * L, vertical=True)
        ax.text(feed.probe_z + 0.01 * L, 0.05 * H, f"sonda Ø{feed.probe_diam:g}\nL {feed.probe_len:.1f}", fontsize=7)
        ax.set_aspect("equal")
        R = feed.outer_radius
        ax.set_xlim(-0.08 * L, 1.1 * L)
        ax.set_ylim(-1.25 * max(R, H + t + 0.6 * H), 1.25 * max(R, H + t + 0.6 * H))
        ax.axis("off")
        ax.set_title("Sezione laterale nel piano delle sonde (x = 0) / Side section through the probes", fontsize=10)
        ax2 = fig.add_axes([0.68, 0.45, 0.3, 0.45])
        if feed.shape == "square":
            ax2.add_patch(Rectangle((-H - t, -H - t), 2 * (H + t), 2 * (H + t), fc="#bbb", ec="k"))
            ax2.add_patch(Rectangle((-H, -H), 2 * H, 2 * H, fc="w", ec="k"))
        else:
            ax2.add_patch(Circle((0, 0), H + t, fc="#bbb", ec="k"))
            ax2.add_patch(Circle((0, 0), H, fc="w", ec="k"))
        if feed.choke is not None:
            ax2.add_patch(Circle((0, 0), 0.5 * feed.choke.diam, fc="none", ec="k", ls="--"))
        for Ls, h in feed.steps[1:]:
            ax2.plot([-H, -H + h], [0, 0], color="#c9772b", lw=1)
        ax2.add_patch(Rectangle((-H, -0.5 * feed.septum_t), 2 * H, feed.septum_t, fc="#c9772b", ec="#7a3e0d", lw=0.5,
                                alpha=0.4))
        for p in probe_points(feed):
            s = 1 if p["y"] > 0 else -1
            ax2.plot([0, 0], [p["y"], p["y"] - s * feed.probe_len], color="#d4a017", lw=3)
            ax2.text(0.05 * H, p["y"] + s * (t + 0.05 * H), f"porta {p['port']}", fontsize=8,
                     va="bottom" if s > 0 else "top")
        ax2.text(-H + 0.03 * H, 0.04 * H, "setto (dal fondo verso la bocca si abbassa)", fontsize=6.5)
        lim = 1.1 * (0.5 * feed.choke.diam + feed.choke.wall if feed.choke else H + t)
        ax2.set_xlim(-lim, lim)
        ax2.set_ylim(-lim, lim)
        ax2.set_aspect("equal")
        ax2.axis("off")
        ax2.set_title("Vista dalla bocca / Front view", fontsize=10)
        ax3 = fig.add_axes([0.70, 0.08, 0.26, 0.32])
        from .probe import clear_hole
        from .septum import hardware, seat_info
        con = feed.con
        f = 0.5 * con.flange
        fix_d = con.tap_drill if feed.fix == "tap" else clear_hole(con.screw)
        ax3.add_patch(Rectangle((-f, -f), 2 * f, 2 * f, fc="none", ec="#2b6cb0", ls="--"))
        ax3.add_patch(Circle((0, 0), 0.5 * con.ptfe_diam, fc="none", ec="k"))
        s = 0.5 * con.spacing
        for dx, dy in ((s, s), (-s, s), (-s, -s), (s, -s)):
            ax3.add_patch(Circle((dx, dy), 0.5 * fix_d, fc="none", ec="k"))
        how = (f"4 fori Ø{fix_d:g} da filettare {con.screw}" if feed.fix == "tap" else
               f"4 fori passanti Ø{fix_d:g}, dado all'interno")
        ax3.text(0, -f - 2.5, f"Foro centrale Ø{con.ptfe_diam:g}, {how}, interasse {con.spacing:g} mm", ha="center",
                 fontsize=7)
        si = seat_info(feed)
        seat_txt = {"shim": "", "saddle": f"Adattatore a sella (STEP/STL nel pacchetto): {con.flange:g} × {con.flange:g} mm, "
                                           f"{si['saddle_centre']:.1f} mm al centro, {si['saddle_edge']:.2f} mm ai bordi",
                    "flat": f"Zona spianata sotto la flangia: {con.flange:g} × {con.flange:g} mm, profonda {si['gap']:.2f} mm, "
                            f"parete restante {si['wall_left']:.2f} mm"}[feed.seat if feed.shape == "round" else "shim"]
        ax3.text(0, -f - 5.5, "Viteria: " + hardware(feed), ha="center", fontsize=7, weight="bold")
        if seat_txt:
            ax3.text(0, -f - 8.5, seat_txt, ha="center", fontsize=7)
        ax3.set_xlim(-1.4 * f, 1.4 * f)
        ax3.set_ylim(-1.6 * f - 6, 1.3 * f)
        ax3.set_aspect("equal")
        ax3.axis("off")
        ax3.set_title(f"Foratura connettore {feed.connector} (centro sull'asse della sonda)", fontsize=9)
        fig.text(0.04, 0.94, f"{title} — ASSIEME / ASSEMBLY", fontsize=15, weight="bold")
        pdf.savefig(fig)
        plt.close(fig)

        # ---- 3: flat pattern
        dev = sheet_development(feed)
        fig = plt.figure(figsize=A3)
        ax = fig.add_axes([0.05, 0.1, 0.9, 0.78])
        W, Lg = dev["width"], dev["length"]
        ax.add_patch(Rectangle((0, 0), Lg, W, fc="#eee", ec="k"))
        for b in dev["bends"]:
            ax.plot([0, Lg], [b, b], "b--", lw=0.8)
        for u in dev.get("septum_u", []):
            ax.plot([0, feed.septum_len], [u, u], color="#c9772b", lw=1.2, ls="--")
        for u in dev.get("septum_full_u", []):
            ax.plot([0, feed.steps[0][0]], [u, u], color="#c9772b", lw=1.2, ls="--")
        for k, name in enumerate(dev.get("panels") or []):
            ax.text(0.98 * Lg, (k + 0.5) * (feed.size + feed.wall), name, fontsize=8, ha="right", va="center",
                    color="#555")
        for h in dev["holes"]:
            ax.add_patch(Circle((h["z"], h["u"]), 0.5 * h["dia"], fc="w", ec="r"))
        for p in (1, 2):
            hc = next(h for h in dev["holes"] if h["port"] == p and h["role"] == "centre")
            _dim(ax, (0, hc["u"]), (hc["z"], hc["u"]), f"{hc['z']:.1f}", 0.04 * W)
            ax.text(hc["z"] + 0.03 * Lg, hc["u"], f"porta {p}: u = {hc['u']:.1f}", fontsize=8, va="center")
        _dim(ax, (0, W), (Lg, W), f"{Lg:.1f}", 0.05 * W)
        _dim(ax, (Lg, 0), (Lg, W), f"{W:.1f}", 0.02 * Lg, vertical=True)
        ax.set_aspect("equal")
        ax.set_xlim(-0.05 * Lg, 1.12 * Lg)
        ax.set_ylim(-0.08 * W, 1.15 * W)
        ax.axis("off")
        txt = ("Sviluppo della lamiera (fibra neutra a metà spessore): righe blu = pieghe a 90°, ultima fascia = "
               "linguetta da saldare/rivettare. Righe arancio = dove si salda il setto." if feed.shape == "square" else
               "Sviluppo del tubo = π·(Ø + spessore): da usare come dima avvolta sul tubo commerciale per "
               "tracciare i fori. Riga arancio = dove si salda il setto.")
        fig.text(0.05, 0.94, f"{title} — SVILUPPO / FLAT PATTERN", fontsize=15, weight="bold")
        fig.text(0.05, 0.915, txt, fontsize=10)
        pdf.savefig(fig)
        plt.close(fig)
    data = buf.getvalue()
    if path:
        Path(path).write_bytes(data)
    return data


def _table(fig, feed, rect):
    ax = fig.add_axes(rect)
    ax.axis("off")
    rows = summary(feed)
    half = (len(rows) + 1) // 2
    for col, chunk in enumerate((rows[:half], rows[half:])):
        for i, (k, v) in enumerate(chunk):
            ax.text(0.5 * col, 1 - (i + 0.8) / max(half, 1), f"{k}: ", fontsize=8.5, weight="bold", va="center")
            ax.text(0.5 * col + 0.11, 1 - (i + 0.8) / max(half, 1), v, fontsize=8.5, va="center")


def package_zip(feed: SeptumFeed, with_step: bool = True) -> bytes:
    """Everything to build the feed in one zip: DXF (septum, back plate, flat pattern), PDF, STEP, STL, README."""
    import zipfile
    name = f"septum_{feed.kind}_{feed.f_ghz * 1000:.0f}MHz"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{name}_setto.dxf", septum_dxf(feed))
        z.writestr(f"{name}_piastra_fondo.dxf", back_plate_dxf(feed))
        z.writestr(f"{name}_sviluppo_guida.dxf", development_dxf(feed))
        z.writestr(f"{name}_disegno.pdf", drawing_pdf(feed))
        if with_step:
            z.writestr(f"{name}.step", step_bytes(feed))
            z.writestr(f"{name}.stl", stl_bytes(feed))
            z.writestr(f"{name}_setto.step", septum_step_bytes(feed))
            if feed.shape == "round" and feed.seat == "saddle":
                z.writestr(f"{name}_sella_connettore.step", saddle_bytes(feed, "step"))
                z.writestr(f"{name}_sella_connettore.stl", saddle_bytes(feed, "stl"))
        from .septum import hardware
        z.writestr("LEGGIMI.txt", "\n".join([f"{k}: {v}" for k, v in summary(feed)] + [f"Viteria: {hardware(feed)}", ""]
                                            + feed.notes +
                                            [""] + [f"ATTENZIONE: {w}" for w in feed.warnings]))
    return buf.getvalue()
