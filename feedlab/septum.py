# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Septum feeds for 23, 13, 9 and 6 cm (FeedLab LSC, phase 2 of PIANO_LSC.md).

A septum polariser is a guide (square or round) split at the back by a metal plate, the septum, into two half
guides. Each half has its own coaxial probe (N or SMA): one port radiates RHCP, the other LHCP, with no hybrid.
Towards the aperture the septum gets lower in steps, and the steps turn the two half-guide modes into the two
circular polarisations of the full guide.

Feeds (all with coaxial ports, never a waveguide input):

* ``ok1dfc``: square guide 0.626 λ with the 4-step septum of Zdeněk Samek OK1DFC (his calculation sheet at
  1296 MHz, on Chen & Tsandoulas): side 144.9 mm, septum 370.4 mm, 1 λ of guide in front of it.
* ``w1ghz``: the same square septum feed inside a round choke Ø 1.8 λ, 0.52 λ deep, rim flush with the aperture
  (Paul Wade W1GHZ, «Septum Polarizers and Feeds»: 419 × 121 mm at 1296 MHz) for f/D 0.33-0.43.
* ``om6aa``: round guide Ø 0.8 λ with a 5-step septum (Rastislav Galuščák OM6AA and Pavel Hazdra), optional choke
  0.61 λ wide, 0.47 λ deep, 0.15 λ behind the aperture for f/D 0.5. OM6AA has not published the step sizes: the
  steps here are FeedLab's own, the OK1DFC proportions moved to the round guide and then optimised with openEMS
  (S11, isolation and axial ratio) — see fdtd/RISULTATI_septum.md.

Coordinates: z along the axis, z = 0 on the inner face of the back plate, aperture at z = length. The septum lies
in the plane y = 0 and stands on the wall at x = −half width; its height h is measured from that wall along +x
(full height = side or Ø). Probe 1 enters the upper half (y > 0) through the wall at x = 0, probe 2 the lower one.
All lengths in mm.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

from . import probe as _probe
from .probe import CONNECTORS, default_connector
from .waveguide import wavelength_mm

SEPTUM_TYPES = {
    "om6aa": "OM6AA septum circolare (guida tonda Ø 0,8λ)",
    "ok1dfc": "OK1DFC septum quadrato (0,63λ)",
    "w1ghz": "Septum quadrato con choke tondo, W1GHZ",
}
SEPTUM_TYPES_EN = {
    "om6aa": "OM6AA circular septum (round guide Ø 0.8λ)",
    "ok1dfc": "OK1DFC square septum (0.63λ)",
    "w1ghz": "Square septum with round choke, W1GHZ",
}

# f/D the feed is made for (sources above): shown next to the dish of the sidebar
FD_RANGE = {"om6aa": (0.35, 0.40), "ok1dfc": (0.35, 0.40), "w1ghz": (0.33, 0.43)}
FD_RANGE_CHOKE = {"om6aa": (0.38, 0.50)}       # openEMS: η ≥ 70 % from 0.35 to 0.50 (best 0.40)

# --- OK1DFC, calculation sheet «23.pdf» at 1296 MHz (λ = 231.48 mm), read 5/12/2026:
#   guide side 144.9 (0.626 λ); tooth heights F..J 18.5 / 41.2 / 69.7 / 113.7 / 144.9; distances A..E 78.2 / 138.2 /
#   200.9 / 222.5 / 370.4 measured from the septum tip; feed length 602 = septum 370.4 + 1 λ (K = 231) of guide;
#   dipole (probe) 44 long (L, 0.19 λ), 43 from the rear wall (M, 0.185 λ).
# Steps from the back (length, height), in λ:
_LAM_DFC = 231.481
OK1DFC_SIDE = 144.9 / _LAM_DFC
OK1DFC_STEPS = [((370.4 - 222.5) / _LAM_DFC, 1.0),
                ((222.5 - 200.9) / _LAM_DFC, 113.7 / 144.9),
                ((200.9 - 138.2) / _LAM_DFC, 69.7 / 144.9),
                ((138.2 - 78.2) / _LAM_DFC, 41.2 / 144.9),
                (78.2 / _LAM_DFC, 18.5 / 144.9)]
OK1DFC_FRONT = 231.0 / _LAM_DFC
# probe (distance from the back, length) in λ: sheet 43 / 44 mm; openEMS optimisation of the probe alone
# (fdtd/results/septum_ok1dfc_probe_best.json, 30 cells/λ, ±2.5 %): 41.8 / 42.5 mm → S11 −21.4 dB worst in band
# (sheet −15.8 dB), isolation and AR unchanged
OK1DFC_PROBE_SHEET = (43.0 / _LAM_DFC, 44.0 / _LAM_DFC)
OK1DFC_PROBE = (0.1807, 0.1836)

# --- OM6AA round guide: Ø 0.8 λ (184 mm at 1296 MHz, 100 mm at 2363 MHz), 5 steps. Steps and probe: FeedLab's
# optimisation with openEMS (fdtd/optimize_septum.py, see RISULTATI_septum.md); heights as a fraction of Ø.
OM6AA_DIAM = 0.80
# steps: fdtd/results/septum_om6aa_best.json (123 openEMS runs at 30 cells/λ, ±2.5 %): S11 −11.8 dB, isolation 17.4 dB,
# AR 1.45 dB worst in band (start: −9.8 / 15.9 / 1.7); at 1296 MHz S11 −21.4 dB, isolation 20.2 dB, AR 1.3 dB
OM6AA_STEPS = [(0.5562, 1.0), (0.0852, 0.7841), (0.2429, 0.4866), (0.2328, 0.2680), (0.3037, 0.1317)]
OM6AA_FRONT = 0.90
OM6AA_PROBE = (0.2361, 0.2097)     # probe alone, 32 more runs (septum_om6aa_probe_best.json): S11 −18.4 dB worst in band
OM6AA_CHOKE = dict(width=0.61, depth=0.47, setback=0.15)     # λ, f/D 0.5 (OM6AA Fig. 15)

W1GHZ_CHOKE = dict(diam=1.81, depth=0.523, setback=0.0)    # λ, 419 × 121 mm at 1296 MHz, rim flush

DEFAULT_WALL = 2.5          # mm, guide wall on every band (Ivan, 5/12/2026)

# standard sheet thicknesses (mm) for the septum and the walls
SHEETS = [0.5, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0]


def sheet_for(lam_mm: float, frac: float = 0.0085) -> float:
    """Standard sheet nearest to frac·λ (2 mm on 23 cm, 1 mm on 13 cm, 0.8 mm on 6 cm)."""
    want = frac * lam_mm
    return min(SHEETS, key=lambda s: abs(s - want))


@dataclass
class Choke:
    """Round choke cup around the aperture: bottom disc and outer cylinder, the guide wall is its inner wall."""
    diam: float                   # inner Ø of the outer cylinder
    depth: float                  # bottom of the cup -> rim
    setback: float                # rim behind the aperture plane (0 = flush)
    wall: float

    @property
    def width(self) -> float:
        return 0.0


@dataclass
class SeptumFeed:
    kind: str
    f_ghz: float
    shape: str                    # "square" | "round"
    size: float                   # inner side (square) or inner Ø (round)
    steps: list                   # [(length, height)] from the back; the first one is full height (= size)
    front: float                  # plain guide between the septum tip and the aperture
    septum_t: float               # septum sheet thickness
    wall: float                   # guide wall thickness
    back_t: float                 # back plate thickness
    connector: str
    probe_z: float                # probe axis from the back plate (both probes)
    probe_len: float              # from the inner wall towards the septum
    probe_diam: float
    choke: Choke | None = None
    notes: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    flange: str = ""              # flange variant of the connector (probe.FLANGES key or probe.CUSTOM), "" = default
    custom: dict = field(default_factory=dict)   # the user's own flange (variant CUSTOM)
    fix: str = "tap"              # fixing holes: "tap" (threaded wall) or "nut" (through holes + nuts inside)
    seat: str = "shim"            # flange on a round tube: "shim", "saddle" (adapter), "flat" (spot face)

    # ---------------------------------------------------------------- connector
    @property
    def con(self):
        """The connector with the flange variant chosen (as the «Coaxial input» tab of the other feeds)."""
        import dataclasses
        fl = _probe.flange_of(self.connector, self.flange or None, self.custom)
        base = CONNECTORS[self.connector]
        own = self.custom if self.flange == _probe.CUSTOM else {}
        return dataclasses.replace(base, flange=fl.flange, spacing=fl.spacing, fix_hole=fl.fix_hole,
                                   tap_drill=fl.tap_drill, screw=fl.screw,
                                   ptfe_diam=float(own.get("ptfe_diam") or base.ptfe_diam),
                                   pin_diam=float(own.get("pin_diam") or base.pin_diam))

    # ---------------------------------------------------------------- derived sizes
    @property
    def lam0(self) -> float:
        return wavelength_mm(self.f_ghz)

    @property
    def half(self) -> float:
        return 0.5 * self.size

    @property
    def septum_len(self) -> float:
        return float(sum(L for L, _ in self.steps))

    @property
    def length(self) -> float:
        """Inner length, back plate face -> aperture."""
        return self.septum_len + self.front

    @property
    def outer_radius(self) -> float:
        r = self.half + self.wall
        if self.shape == "square":
            r = math.hypot(r, r)
        if self.choke is not None:
            r = max(r, 0.5 * self.choke.diam + self.choke.wall)
        return r

    @property
    def gap(self) -> float:
        """Coaxial aperture in the wall bridged by the 50 Ω lumped port (PTFE annulus)."""
        con = self.con
        return max(0.5 * (con.ptfe_diam - con.pin_diam), 0.5)

    @property
    def cutoff_ghz(self) -> float:
        """Cut-off of the fundamental mode of the full guide (TE10 square, TE11 round)."""
        c = 299.792458
        return c / (2 * self.size) if self.shape == "square" else c * 1.8412 / (math.pi * self.size)

    @property
    def lam_g(self) -> float:
        """Guide wavelength of the full guide at f0."""
        lam, fc = self.lam0, self.cutoff_ghz
        return lam / math.sqrt(max(1e-9, 1 - (fc / self.f_ghz) ** 2))

    def wall_y(self, x: float) -> float:
        """Inner wall above the septum plane at abscissa x (square: flat, round: circle)."""
        if self.shape == "square":
            return self.half
        return math.sqrt(max(0.0, self.half ** 2 - x * x))

    def septum_outline(self) -> list[tuple[float, float]]:
        """Septum sheet as cut: points (u, z), u = height from the wall it stands on (0 .. size), z from the back
        plate. Closed staircase, counter-clockwise, starting at the back corner on the wall."""
        pts = [(0.0, 0.0)]
        z = 0.0
        for L, h in self.steps:
            pts.append((h, z))
            z += L
            pts.append((h, z))
        pts.append((0.0, z))
        out = []
        for p in pts:                                       # drop repeated points (equal heights)
            if not out or abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9:
                out.append(p)
        return out

    def to_dict(self) -> dict:
        d = asdict(self)
        d.update(lam0=self.lam0, length=self.length, septum_len=self.septum_len, lam_g=self.lam_g)
        return d


def _round(v: float, q: float = 0.1) -> float:
    return round(v / q) * q


def design(kind: str, f_ghz: float, connector: str | None = None, septum_t: float | None = None,
           wall: float | None = None, choke: bool | None = None, probe_len: float | None = None,
           probe_z: float | None = None, opt: dict | None = None, flange: str | None = None,
           custom: dict | None = None, fix: str = "tap", seat: str = "shim") -> SeptumFeed:
    """Septum feed `kind` (SEPTUM_TYPES) for f_ghz. The dimensions scale with λ; sheets and probe Ø are rounded to
    what can be bought. probe_len/probe_z override the starting values (trim them for minimum S11).
    opt (optimiser, fdtd/optimize_septum.py): steps [(L/λ, h/size)], front/λ, size/λ, probe (z/λ, len/λ)."""
    if kind not in SEPTUM_TYPES:
        raise ValueError(f"unknown septum feed {kind}")
    lam = wavelength_mm(f_ghz)
    con = connector or default_connector(f_ghz)
    if con not in CONNECTORS:
        raise ValueError(f"unknown connector {con}")
    t_s = float(septum_t) if septum_t else sheet_for(lam)
    t_w = float(wall) if wall else DEFAULT_WALL
    notes, warns = [], []
    if kind in ("ok1dfc", "w1ghz"):
        shape, size = "square", OK1DFC_SIDE * lam
        rel = OK1DFC_STEPS
        front = OK1DFC_FRONT * lam
        pz, pl = OK1DFC_PROBE
        notes.append("Setto OK1DFC (foglio di calcolo a 1296 MHz, su Chen & Tsandoulas), scalato con λ.")
    else:
        shape, size = "round", OM6AA_DIAM * lam
        rel = OM6AA_STEPS
        front = OM6AA_FRONT * lam
        pz, pl = OM6AA_PROBE
        notes.append("Guida tonda Ø 0,8λ e setto a 5 gradini come OM6AA; gradini di FeedLab ottimizzati con openEMS "
                     "(OM6AA non ha pubblicato le misure dei gradini).")
    if rel_over := (opt or {}):
        size = rel_over.get("size", size / lam) * lam
        rel = rel_over.get("steps", rel)
        front = rel_over.get("front", front / lam) * lam
        pz, pl = rel_over.get("probe", (pz, pl))
    q = 0.01 if rel_over else 0.1
    steps = [(_round(Lr * lam, q), _round(hr * size, q)) for Lr, hr in rel]
    steps[0] = (steps[0][0], _round(size, q))
    ch = None
    use_choke = (kind == "w1ghz") if choke is None else (bool(choke) and kind in ("om6aa", "w1ghz"))
    if use_choke and kind == "w1ghz":
        ch = Choke(_round(W1GHZ_CHOKE["diam"] * lam), _round(W1GHZ_CHOKE["depth"] * lam),
                   _round(W1GHZ_CHOKE["setback"] * lam), t_w)
        notes.append("Choke tondo W1GHZ Ø 1,8λ, profondo 0,52λ, bordo a filo della bocca (f/D 0,33-0,43).")
    elif use_choke:
        c = OM6AA_CHOKE
        ch = Choke(_round(size + 2 * t_w + 2 * c["width"] * lam), _round(c["depth"] * lam),
                   _round(c["setback"] * lam), t_w)
        notes.append("Choke OM6AA 0,61λ × 0,47λ, 0,15λ dietro la bocca (f/D 0,5).")
    p_d = max(_round(0.02 * lam, 0.5), CONNECTORS[con].pin_diam)
    feed = SeptumFeed(kind, float(f_ghz), shape, _round(size, q), steps, _round(front, q), t_s, t_w,
                      back_t=max(t_w, 2.0), connector=con,
                      probe_z=_round(probe_z if probe_z else pz * lam, q),
                      probe_len=_round(probe_len if probe_len else pl * lam, q),
                      probe_diam=p_d, choke=ch, notes=notes, warnings=warns,
                      flange=flange if flange in (_probe.CUSTOM, *_probe.FLANGES[con]) else "",
                      custom=dict(custom or {}) if flange == _probe.CUSTOM else {},
                      fix=fix if fix in _probe.FIX_MODES else "tap",
                      seat=seat if (seat in _probe.SEATS and shape == "round") else "shim")
    check(feed)
    return feed


def check(feed: SeptumFeed) -> list[str]:
    """Fills feed.warnings: things that make the feed not work or not buildable."""
    w = feed.warnings
    con = feed.con
    if feed.f_ghz > con.f_max_ghz:
        w.append(f"connettore {feed.connector} oltre la sua frequenza massima ({con.f_max_ghz:g} GHz)")
    if feed.f_ghz < 1.08 * feed.cutoff_ghz:
        w.append(f"guida troppo vicina al taglio ({feed.cutoff_ghz:.3f} GHz)")
    room = feed.wall_y(0.0) - 0.5 * feed.septum_t
    if feed.probe_len > room - 1.0:
        w.append(f"sonda troppo lunga: tocca il setto (spazio {room:.1f} mm)")
    if feed.probe_z - 0.5 * con.flange < -feed.back_t:
        w.append("la flangia del connettore sporge dietro la piastra di fondo: allontana la sonda dal fondo")
    if feed.probe_z + 0.5 * con.flange > feed.steps[0][0]:
        w.append("la flangia del connettore va oltre il tratto a tutta altezza del setto")
    if feed.shape == "round" and feed.seat == "shim":
        R, half = feed.half + feed.wall, 0.5 * con.flange
        gap = R - math.sqrt(max(R * R - half * half, 0.0))
        if gap > 0.3:                                # as in the «Coaxial input» tab: a note, not an error
            feed.notes.append(f"La flangia piana appoggia su un tubo Ø {2 * R:.0f} mm: agli angoli resta una luce di "
                              f"{gap:.2f} mm. Spiana una piccola sede, oppure metti sotto la flangia una piastrina "
                              "sagomata o un po' di stagno, così il connettore non si storce stringendo le viti.")
    si = seat_info(feed)
    if feed.seat == "flat" and si["wall_left"] < _probe.FLAT_MIN_WALL:
        w.append(f"zona spianata: restano {si['wall_left']:.2f} mm di parete (minimo {_probe.FLAT_MIN_WALL:g} mm): "
                 "usa l'adattatore a sella o una parete più spessa")
    return w


def seat_info(feed: SeptumFeed) -> dict:
    """Where the connector flange sits and the screws it needs (as probe.seat_info for the other feeds).
    Square guide: flat wall, the flange sits on it. Round guide: shim, saddle adapter or spot face."""
    con = feed.con
    t = feed.wall
    if feed.shape == "square":
        R_out = feed.half + t
        sg = {"R_out": R_out, "gap": 0.0, "flange_x": R_out, "wall_left": t, "saddle_centre": 0.0, "saddle_edge": 0.0}
        inner = feed.half
    else:
        sg = _probe._seat(feed.half + t, con.flange, t, feed.seat)
        b = 0.5 * con.spacing
        inner = math.sqrt(max(feed.half ** 2 - b * b, 0.0))
    d = _probe.SCREW_D.get(con.screw, 3.0)
    grip = _probe.FLANGE_T.get(feed.connector, 2.0) + sg["flange_x"] - inner
    need = grip + (0.8 * d + 1.0 if feed.fix == "nut" else 0.0)
    sg["screw_len"] = next((L for L in _probe.SCREW_LENGTHS if L >= need), math.ceil(need))
    sg["screw_need"] = need
    return sg


def hardware(feed: SeptumFeed) -> str:
    """Screws (and nuts) of the two connectors, for the tab and the drawing."""
    return _probe.hardware_text(feed.con.screw, seat_info(feed)["screw_len"], feed.fix, connectors=2)


def probe_points(feed: SeptumFeed) -> list[dict]:
    """The two probes: wall point (x, y, z), direction into the guide, and the port label."""
    yw = feed.wall_y(0.0)
    return [{"port": 1, "x": 0.0, "y": yw, "z": feed.probe_z, "dir": (0.0, -1.0, 0.0)},
            {"port": 2, "x": 0.0, "y": -yw, "z": feed.probe_z, "dir": (0.0, 1.0, 0.0)}]


def connector_holes(feed: SeptumFeed) -> list[dict]:
    """Holes of each connector in the wall, in the wall's own frame (u across, z along): centre hole = PTFE Ø,
    4 fixing holes on the flange square: tap drill (threaded wall) or clearance hole (screw + nut inside)."""
    con = feed.con
    fix_d = con.tap_drill if feed.fix == "tap" else _probe.clear_hole(con.screw)
    s = 0.5 * con.spacing
    out = []
    for p in probe_points(feed):
        out.append({"port": p["port"], "u": 0.0, "z": p["z"], "dia": con.ptfe_diam, "role": "centre"})
        for du, dz in ((s, s), (-s, s), (-s, -s), (s, -s)):
            out.append({"port": p["port"], "u": du, "z": p["z"] + dz, "dia": fix_d, "role": "fix"})
    return out


def sheet_development(feed: SeptumFeed) -> dict:
    """Flat pattern of the guide: square = 4 panels in a row with 3 bend lines (+ a solder flap), round = the
    tube rolled out (π·(Ø + wall)), with the connector holes. u along the pattern, z along the axis."""
    t, a, L = feed.wall, feed.size, feed.length
    if feed.shape == "square":
        side = a + t                                 # neutral fibre at mid wall, sharp bends
        flap = max(8.0, 0.06 * a)
        # around the guide counter-clockwise seen from the aperture: +y (port 1), −x (septum), −y (port 2), +x
        panels = ["top (port 1)", "side x- (septum)", "bottom (port 2)", "side x+"]
        width = 4 * side + flap
        bends = [side * k for k in (1, 2, 3, 4)]
        holes = []
        for h in connector_holes(feed):
            u0 = 0.5 * side if h["port"] == 1 else 2.5 * side
            holes.append({**h, "u": u0 + h["u"]})
        return {"shape": "square", "width": width, "length": L, "bends": bends, "panels": panels, "flap": flap,
                "holes": holes, "septum_u": [1.5 * side], "septum_full_u": [3.5 * side]}
    circ = math.pi * (a + t)
    holes = []
    for h in connector_holes(feed):
        u0 = 0.25 * circ if h["port"] == 1 else 0.75 * circ
        holes.append({**h, "u": u0 + h["u"]})
    # septum lines: where it is soldered (x = −R, all its length) and where its full-height part touches (x = +R)
    return {"shape": "round", "width": circ, "length": L, "bends": [], "panels": [], "flap": 0.0, "holes": holes,
            "septum_u": [0.5 * circ], "septum_full_u": [0.0, circ]}


def summary(feed: SeptumFeed) -> list[tuple[str, str]]:
    """Main dimensions for tables (label, value)."""
    lam = feed.lam0
    rows = [("Frequenza", f"{feed.f_ghz * 1000:.1f} MHz (λ {lam:.1f} mm)"),
            ("Guida", f"{'lato interno' if feed.shape == 'square' else 'Ø interno'} {feed.size:.1f} mm "
                      f"({feed.size / lam:.3f} λ), parete {feed.wall:g} mm"),
            ("Lunghezza interna", f"{feed.length:.1f} mm (setto {feed.septum_len:.1f} + guida libera {feed.front:.1f})"),
            ("Setto", f"lamiera {feed.septum_t:g} mm, {len(feed.steps)} gradini"),
            ("Sonde", f"{feed.connector}, Ø {feed.probe_diam:g} mm, lunghe {feed.probe_len:.1f} mm, "
                      f"distanza dal fondo {feed.probe_z:.1f} mm"),
            ("Taglio guida", f"{feed.cutoff_ghz * 1000:.0f} MHz")]
    for i, (L, h) in enumerate(feed.steps):
        rows.append((f"Gradino {i + 1}", f"{L:.1f} × {h:.1f} mm (lunghezza × altezza)"))
    if feed.choke is not None:
        c = feed.choke
        rows.append(("Choke", f"Ø {c.diam:.1f} mm, profondo {c.depth:.1f} mm, bordo {c.setback:.1f} mm dietro la bocca"))
    return rows
