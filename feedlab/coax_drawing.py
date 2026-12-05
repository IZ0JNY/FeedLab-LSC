# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Dimensioned sketch of a 4-hole panel connector (N or SMA): which measures FeedLab needs from the datasheet.

Ivan, 5/12/2026: the dimensions can be typed by hand, with a drawing that shows, for SMA and for N, which ones are
needed. The letters A-F of the sketch are the same as the fields of the «Ingresso coassiale» tab. The sketch is
drawn to scale with the values of the connector chosen (or typed), front view and side view mounted on the wall.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

LETTERS = {"flange": "A", "spacing": "B", "fix_hole": "C", "ptfe_diam": "D", "pin_diam": "E", "screw": "F"}
# outside of the connector (not needed by FeedLab, only to draw it): body Ø, body length, flange thickness
BODY = {"N": (15.9, 13.0, 2.0, "5/8-24 UNEF"), "SMA": (6.35, 8.5, 1.3, "1/4-36 UNS")}

_DIM = dict(color="#c92a2a", lw=1.0)
_TXT = dict(color="#c92a2a", fontsize=9, fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))


def _dim_h(ax, x0, x1, y, text, ext_from=None):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", **_DIM))
    if ext_from is not None:
        for x in (x0, x1):
            ax.plot([x, x], [ext_from, y], color=_DIM["color"], lw=0.5, ls=":")
    ax.text((x0 + x1) / 2, y, text, **_TXT)


def _dim_v(ax, y0, y1, x, text, ext_from=None):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", **_DIM))
    if ext_from is not None:
        for y in (y0, y1):
            ax.plot([ext_from, x], [y, y], color=_DIM["color"], lw=0.5, ls=":")
    ax.text(x, (y0 + y1) / 2, text, rotation=90, **_TXT)


def _leader(ax, xy, xytext, text):
    ax.annotate(text, xy, xytext, arrowprops=dict(arrowstyle="->", **_DIM), **{**_TXT, "ha": "left"})


def figure(connector: str, con, tr=lambda s: s, probe_len: float | None = None, probe_diam: float | None = None):
    """Front view of the flange and side view of the connector screwed on the guide wall, with the letters A-F."""
    bd, bl, ft, thread = BODY.get(connector, BODY["N"])
    a, b, c, d, e = con.flange, con.spacing, con.fix_hole, con.ptfe_diam, con.pin_diam
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6), gridspec_kw=dict(width_ratios=[1, 1.25]))
    for ax in (ax1, ax2):
        ax.set_aspect("equal")
        ax.axis("off")
    # ---------------------------------------------------------------- front view
    h = a / 2
    ax1.add_patch(Rectangle((-h, -h), a, a, fc="#dee2e6", ec="#343a40", lw=1.4))
    ax1.add_patch(Circle((0, 0), bd / 2, fc="#ced4da", ec="#495057", lw=1.0, ls="--"))
    ax1.add_patch(Circle((0, 0), d / 2, fc="#fff3bf", ec="#343a40", lw=1.2))
    ax1.add_patch(Circle((0, 0), e / 2, fc="#f08c00", ec="#343a40", lw=1.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax1.add_patch(Circle((sx * b / 2, sy * b / 2), c / 2, fc="white", ec="#343a40", lw=1.2))
    for x in (-b / 2, b / 2):
        ax1.plot([x, x], [-h - 0.08 * a, h + 0.08 * a], color="#868e96", lw=0.5, ls="-.")
    ax1.plot([-h - 0.08 * a, h + 0.08 * a], [0, 0], color="#868e96", lw=0.5, ls="-.")
    ax1.plot([0, 0], [-h - 0.08 * a, h + 0.08 * a], color="#868e96", lw=0.5, ls="-.")
    _dim_h(ax1, -h, h, -h - 0.22 * a, f"A = {a:g}", ext_from=-h)
    _dim_h(ax1, -b / 2, b / 2, h + 0.18 * a, f"B = {b:g}", ext_from=b / 2)
    _dim_v(ax1, -b / 2, b / 2, h + 0.2 * a, f"B = {b:g}", ext_from=b / 2)
    _leader(ax1, (-b / 2 + c / 2 * 0.7, b / 2 + c / 2 * 0.7), (-h - 0.05 * a, h + 0.42 * a), f"C = 4 × Ø {c:g}")
    _leader(ax1, (d / 2 * 0.7, -d / 2 * 0.7), (0.18 * a, -h - 0.5 * a), f"D = Ø {d:g} (PTFE)")
    _leader(ax1, (-e / 4, -e / 4), (-h - 0.1 * a, -h - 0.5 * a), f"E = Ø {e:g} (pin)")
    ax1.text(0, h + 0.62 * a, tr("Vista frontale della flangia"), ha="center", fontsize=10, fontweight="bold")
    ax1.set_xlim(-h - 0.35 * a, h + 0.45 * a)
    ax1.set_ylim(-h - 0.62 * a, h + 0.7 * a)
    # ---------------------------------------------------------------- side view, mounted on the guide wall
    wall = 1.5
    pl = probe_len if probe_len else 2.2 * a
    pd = probe_diam if probe_diam else e
    # wall of the guide (horizontal band), inside below
    W = max(a * 1.9, pl * 0.8)
    ax2.add_patch(Rectangle((-W / 2, -wall), W, wall, fc="#adb5bd", ec="#343a40", lw=1.0, hatch="///"))
    ax2.text(-W / 2, -wall - 0.4, tr("parete della guida"), fontsize=7.5, va="top", ha="left", color="#495057")
    ax2.add_patch(Rectangle((-d / 2, -wall), d, wall, fc="#fff3bf", ec="#343a40", lw=1.0))       # PTFE through the wall
    ax2.add_patch(Rectangle((-h, 0), a, ft, fc="#dee2e6", ec="#343a40", lw=1.2))                # flange
    ax2.add_patch(Rectangle((-bd / 2, ft), bd, bl, fc="#ced4da", ec="#343a40", lw=1.2, zorder=3))  # threaded body
    for y in [ft + k * bl / 9 for k in range(1, 9)]:
        ax2.plot([-bd / 2, bd / 2], [y, y + bl / 30], color="#868e96", lw=0.5, zorder=4)
    ax2.add_patch(Rectangle((-d / 2, ft), d, bl * 0.95, fc="none", ec="#495057", lw=0.6, ls="--", zorder=4))
    ax2.add_patch(Rectangle((-e / 2, -wall), e, ft + bl * 0.9, fc="#f08c00", ec="#343a40", lw=0.8, zorder=5))  # pin
    ax2.add_patch(Rectangle((-pd / 2, -wall - pl), pd, pl, fc="#e8590c", ec="#343a40", lw=0.8))      # probe rod
    for x in (-b / 2, b / 2):                                                                       # screws
        ax2.add_patch(Rectangle((x - c / 2 * 0.85, -wall - 0.8), c * 0.85, wall + ft + 0.8, fc="#495057", ec="#212529", lw=0.6))
        ax2.add_patch(Rectangle((x - c * 0.85, ft), c * 1.7, c * 0.6, fc="#343a40", ec="#212529", lw=0.6))
    _dim_h(ax2, -h, h, ft + bl + 0.25 * a, f"A = {a:g}", ext_from=ft)
    _dim_h(ax2, -b / 2, b / 2, -wall - 0.18 * a, f"B = {b:g}", ext_from=-wall)
    _leader(ax2, (d / 2, -wall / 2), (h + 0.15 * a, -wall - 0.42 * a), f"D = Ø {d:g}")
    _leader(ax2, (e / 2, ft + bl * 0.5), (h + 0.15 * a, ft + bl * 0.55), f"E = Ø {e:g}")
    _leader(ax2, (b / 2 + c * 0.6, ft + c * 0.3), (h + 0.15 * a, ft + 0.12 * a), f"F = {con.screw}")
    ax2.text(-bd / 2 - 0.3, ft + bl * 0.6, thread, rotation=90, fontsize=7, ha="right", va="center", color="#495057",
             zorder=6)
    ax2.text(pd / 2 + 0.6, -wall - pl * 0.6, tr("sonda (tondino saldato al pin)"), fontsize=7.5, va="center")
    ax2.text(0, -wall - pl - 0.12 * a, tr("dentro la guida"), fontsize=7.5, ha="center", va="top", color="#495057")
    ax2.text(0, ft + bl + 0.55 * a, tr("Vista laterale, montato sulla guida"), ha="center", fontsize=10, fontweight="bold")
    ax2.set_xlim(-W / 2 - 0.05 * a, h + 0.9 * a)
    ax2.set_ylim(-wall - pl - 0.3 * a, ft + bl + 0.7 * a)
    fig.suptitle(tr("Quote del connettore {c} che servono (mm)").replace("{c}", connector), fontsize=11, y=0.99)
    fig.tight_layout()
    return fig


def png(connector: str, con, tr=lambda s: s, **kw) -> bytes:
    import io
    fig = figure(connector, con, tr, **kw)
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=110)
    plt.close(fig)
    return b.getvalue()
