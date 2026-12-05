# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""FeedLab LSCX: indicative production cost of the feed, from its geometry (offline: nothing is sent anywhere).

The LSC feeds (23-6 cm) are big: they are not machined from solid as in FeedLab, but built from
  * commercial tube cut to length and faced on the lathe (input guide, cylinders up to Ø 200 mm),
  * laser-cut sheet: backshort, choke-ring floors, the developed cone of a W2IMU, septa (Ivan, 2026-12-05:
    «molte sono lamiere tagliate come i setti»),
  * rolled sheet with a seam weld, when a cylinder is wider than the commercial tubes,
  * joints (TIG welding for aluminium, brazing/soldering for copper and brass) and the connector holes.
3D-printed feeds get a print estimate by volume instead.

The parts come from the inner profile (cylinders and cones of the horn, wall `wall`), the backshort plate and every
extra metal section (choke rings: an L made of a flat floor and an outer band). Three price levels: online
services in Asia, Europe and the USA. The constants were set from public price lists of the online laser-cutting
and machining services and of metal retailers (2026), revised down on Ivan's check (2026-12-05: «500 euro è tantissimo»); the result is an order of magnitude (about ±40 %), shipping, VAT and customs excluded.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# ---------------------------------------------------------------- tunable constants
# eur_h: workshop rate (machine + operator + margin); laser_setup: programming of one laser order (shared by the
# quantity); laser_m: € per metre of cut in 2 mm aluminium; pierce: € per pierce; sheet_kg / tube_kg: € per kg of
# aluminium sheet / tube (other metals scale with MATERIAL); roll_setup / roll_pc: rolling of a cylinder or cone
# (set-up per order, per piece); weld_m: € per metre of TIG seam on aluminium; plating_dm2 / plating_setup:
# silver plating; min_order: smallest order line; print_cm3 / print_setup: 3D print (PETG/PLA, FDM).
LEVELS = {
    "asia": dict(eur_h=25.0, laser_setup=8.0, laser_m=0.5, pierce=0.04, sheet_kg=4.5, tube_kg=5.0,
                 roll_setup=8.0, roll_pc=6.0, weld_m=15.0, plating_dm2=0.8, plating_setup=25.0, min_order=10.0,
                 print_cm3=0.10, print_setup=5.0),
    "europe": dict(eur_h=50.0, laser_setup=15.0, laser_m=0.9, pierce=0.08, sheet_kg=7.0, tube_kg=8.0,
                   roll_setup=15.0, roll_pc=12.0, weld_m=30.0, plating_dm2=1.5, plating_setup=50.0, min_order=25.0,
                   print_cm3=0.20, print_setup=10.0),
    "usa": dict(eur_h=60.0, laser_setup=18.0, laser_m=1.0, pierce=0.10, sheet_kg=8.0, tube_kg=9.0,
                roll_setup=18.0, roll_pc=14.0, weld_m=35.0, plating_dm2=1.8, plating_setup=60.0, min_order=30.0,
                print_cm3=0.22, print_setup=12.0),
}
SPREAD = (0.7, 1.4)          # low / high end of the range around the central value
TUBE_MAX_OD = 220.0          # mm: wider cylinders are rolled from sheet (thin-wall tubes above this are rare)
SHEET_MARGIN = 10.0          # mm around every flat blank (nesting, holding)
FACE_MIN = 3.0               # lathe: minutes to cut and face one tube end at Ø 100 mm (grows with the diameter)
TAP_MIN = 1.2                # minutes per drilled + tapped hole (connector flange screws)
DRILL_MIN = 0.8              # minutes per plain hole (PTFE of the connector)
CONE_ROLL = 1.6              # a cone is harder to roll than a cylinder
LEARNING = 0.12              # unit time × quantity^-LEARNING
PRINT_BED = 250.0            # mm: largest piece of a common FDM printer (longer feeds are printed in pieces)

# per class: (material cost × aluminium, labour time ×, joint name)
MATERIAL = {"aluminium": (1.0, 1.0, "tig"), "brass": (2.6, 0.9, "braze"), "copper": (3.4, 1.2, "braze"),
            "steel": (1.4, 1.5, "tig")}
DENSITY = {"aluminium": 2.70, "brass": 8.47, "copper": 8.94, "steel": 8.0}


def material_class(name: str) -> str | None:
    """Price class of the app material; None for a 3D-printed feed."""
    n = (name or "").lower()
    if "stampa 3d" in n or "3d print" in n:
        return None
    if "inox" in n or "acciaio" in n or "steel" in n:
        return "steel"
    if "rame" in n or "copper" in n or "bronzo" in n or "bronze" in n:
        return "copper"
    if "ottone" in n or "brass" in n:
        return "brass"
    return "aluminium"


def plated(name: str) -> bool:
    n = (name or "").lower()
    return "argentat" in n or "dorat" in n or "silver" in n or "gold" in n


# ---------------------------------------------------------------- parts of the feed
@dataclass
class Part:
    name: str                    # Italian label (translated by the caller)
    process: str                 # "tube" | "rolled" | "cone" | "laser"
    t: float                     # wall / sheet thickness (mm)
    dims: dict                   # process data: tube {od, L}; rolled {d, L}; cone {r1, r2, s}; laser {od, id}
    holes: dict = field(default_factory=dict)      # {"tap": n, "drill": n}
    qty: int = 1                 # identical pieces in one feed

    # ---- derived quantities
    @property
    def area_dm2(self) -> float:
        """Metal surface (both sides) for plating, dm²."""
        d = self.dims
        if self.process in ("tube", "rolled"):
            a = math.pi * d["d"] * d["L"]
        elif self.process == "cone":
            a = math.pi * d["s"] * (d["r1"] + d["r2"])
        else:
            a = math.pi / 4 * (d["od"] ** 2 - d["id"] ** 2)
        return 2 * a / 1e4

    @property
    def volume_cm3(self) -> float:
        return self.area_dm2 / 2 * 1e4 * self.t / 1e3

    @property
    def blank_mm2(self) -> float:
        """Sheet used: bounding rectangle of the flat blank (with margin)."""
        d, m = self.dims, SHEET_MARGIN
        if self.process == "rolled":
            return (math.pi * d["d"] + m) * (d["L"] + m)
        if self.process == "cone":
            r1, r2, s = d["r1"], d["r2"], d["s"]
            R2 = s * r2 / (r2 - r1) if r2 > r1 + 1e-6 else 1e9
            ang = 2 * math.pi * r2 / R2                # developed sector of the frustum
            if ang >= math.pi:
                return (2 * R2 + m) ** 2
            w = 2 * R2 * math.sin(ang / 2)
            return (w + m) * (R2 - (R2 - s) * math.cos(ang / 2) + m)
        if self.process == "laser":
            return (d["od"] + m) ** 2
        return 0.0

    @property
    def cut_m(self) -> float:
        """Laser cut length (m) and pierces of the flat blank."""
        d = self.dims
        if self.process == "rolled":
            return 2 * (math.pi * d["d"] + d["L"]) / 1e3
        if self.process == "cone":
            r1, r2, s = d["r1"], d["r2"], d["s"]
            return (2 * math.pi * (r1 + r2) + 2 * s) / 1e3
        if self.process == "laser":
            return math.pi * (d["od"] + d["id"]) / 1e3
        return 0.0

    @property
    def pierces(self) -> int:
        return (1 if self.process in ("rolled", "cone") else 1 + (self.dims.get("id", 0) > 0)) + \
            sum(self.holes.values())

    @property
    def seam_m(self) -> float:
        """Longitudinal seam of a rolled cylinder or cone (m)."""
        if self.process == "rolled":
            return self.dims["L"] / 1e3
        if self.process == "cone":
            return self.dims["s"] / 1e3
        return 0.0


@dataclass
class Joint:
    name: str                    # Italian label
    length_m: float              # circumferential seam


def _cyl(name, r_in, L, t, holes=None) -> Part:
    od = 2 * (r_in + t)
    kind = "tube" if od <= TUBE_MAX_OD else "rolled"
    return Part(name, kind, t, {"d": 2 * r_in + t, "od": od, "L": L}, holes or {})


def parts_of(geo) -> tuple[list[Part], list[Joint]]:
    """How the feed is built: parts and joints, from the inner profile, the backshort and the extra sections."""
    t = float(geo.params.get("wall", 1.5))
    ft = float(geo.params.get("flange_thickness", t))
    parts: list[Part] = []
    joints: list[Joint] = []
    # connector holes in the input guide wall: the PTFE hole + the flange screws (tapped in the wall)
    ch = getattr(geo, "coax_holes", None) or []
    holes = {"drill": len(ch), "tap": sum(len(h.get("fix", ())) for h in ch)} if ch else {}
    prof = [(float(z), float(r)) for z, r in geo.profile]
    segs = []
    for (z0, r0), (z1, r1) in zip(prof[:-1], prof[1:]):
        if z1 - z0 <= 1e-6:
            continue
        if segs and abs(r0 - r1) < 1e-6 and segs[-1][0] == "cyl" and abs(segs[-1][2] - r0) < 1e-6:
            segs[-1] = ("cyl", segs[-1][1], r0, segs[-1][3] + z1 - z0)
        else:
            segs.append(("cyl", z0, r0, z1 - z0) if abs(r1 - r0) < 1e-6 else ("cone", z0, (r0, r1), z1 - z0))
    for i, s in enumerate(segs):
        if s[0] == "cyl":
            parts.append(_cyl("Guida d'ingresso" if i == 0 else "Cilindro dell'apertura", s[2], s[3], t,
                              holes if i == 0 else None))
            parts[-1].name += " (tubo)" if parts[-1].process == "tube" else " (lamiera calandrata)"
        else:
            r0, r1 = s[2]
            a, b = min(r0, r1) + t / 2, max(r0, r1) + t / 2
            parts.append(Part("Cono (lamiera sviluppata e calandrata)", "cone", t,
                              {"r1": a, "r2": b, "s": math.hypot(s[3], b - a)}))
        if i > 0:
            r = s[2] if s[0] == "cyl" else min(s[2])
            joints.append(Joint("Giunzione tra i tronchi del feed", 2 * math.pi * (r + t) / 1e3))
    if True:                      # LSC feeds always have the closed backshort
        od = float(geo.params.get("flange_diam", 2 * (geo.r_input + t)))
        parts.append(Part("Fondo (backshort, lamiera)", "laser", ft, {"od": od, "id": 0.0}))
        joints.append(Joint("Fondo → guida", 2 * math.pi * (geo.r_input + t) / 1e3))
    # extra sections (choke rings): floor (laser-cut annulus) + outer band (tube or rolled sheet)
    for k, poly in enumerate(geo.polygons[1:], start=1):
        rs = [float(p[0]) for p in poly]
        zs = [float(p[1]) for p in poly]
        r_a, r_b, z0, z1 = min(rs), max(rs), min(zs), max(zs)
        # floor thickness: the second z level above z0; band thickness: the second r level below r_b
        zl = sorted({round(z, 3) for z in zs})
        rl = sorted({round(r, 3) for r in rs})
        tf = (zl[1] - zl[0]) if len(zl) > 2 else (z1 - z0)
        tw = (rl[-1] - rl[-2]) if len(rl) > 2 else (r_b - r_a)
        n = len(geo.polygons) - 1
        lab = "Anello choke" if n == 1 else f"Anello choke {k}"
        parts.append(Part(f"{lab}: fondo (lamiera)", "laser", tf, {"od": 2 * r_b, "id": 2 * r_a}))
        if z1 - z0 - tf > 1.0:
            band = _cyl(f"{lab}: parete esterna", r_b - tw, z1 - z0 - tf, tw)
            band.name += " (tubo)" if band.process == "tube" else " (lamiera calandrata)"
            parts.append(band)
            joints.append(Joint(f"{lab}: parete → fondo", 2 * math.pi * r_b / 1e3))
        joints.append(Joint(f"{lab}: fondo → guida", 2 * math.pi * r_a / 1e3))
    return parts, joints


# ---------------------------------------------------------------- price
def _labour_h(p: Part, mc: str, qty: int) -> float:
    """Workshop hours for one piece (lathe facing, rolling handling, holes), learning included."""
    m = 0.0
    if p.process == "tube":
        m += 2 * FACE_MIN * max(p.dims["od"] / 100.0, 0.5)
    m += TAP_MIN * p.holes.get("tap", 0) + DRILL_MIN * p.holes.get("drill", 0)
    m += 3.0                                      # deburring, inspection
    return m * MATERIAL[mc][1] * qty ** -LEARNING / 60.0


def unit_price(p: Part, level: str, qty: int, material: str, diy: bool = False, share: float = 1.0) -> float:
    """Central price (€) of one piece when `qty` feeds are ordered."""
    mc = material_class(material) or "aluminium"
    L = LEVELS[level]
    qty = max(int(qty), 1)
    fm, ft_, _j = MATERIAL[mc]
    kg_cm3 = DENSITY[mc] / 1e3
    price = _labour_h(p, mc, qty) * L["eur_h"]
    if p.process == "tube":
        kg = math.pi * p.dims["d"] * p.t * (p.dims["L"] + 2 * SHEET_MARGIN) / 1e3 * kg_cm3
        price += kg * L["tube_kg"] * fm
    else:
        kg = p.blank_mm2 * p.t / 1e3 * kg_cm3
        thick = 0.6 + 0.2 * p.t                     # thicker sheet cuts slower
        price += kg * L["sheet_kg"] * fm + p.cut_m * L["laser_m"] * thick * ft_ + p.pierces * L["pierce"]
        price += L["laser_setup"] * share / qty        # one laser order for all the blanks
    if p.process in ("rolled", "cone") and not diy:
        k = CONE_ROLL if p.process == "cone" else 1.0
        price += (L["roll_setup"] / qty + L["roll_pc"]) * k
        price += p.seam_m * L["weld_m"] * ft_
    if plated(material):
        price += p.area_dm2 * L["plating_dm2"]
    return price


def joint_price(j: Joint, level: str, qty: int, material: str) -> float:
    mc = material_class(material) or "aluminium"
    L = LEVELS[level]
    return j.length_m * L["weld_m"] * MATERIAL[mc][1] * max(int(qty), 1) ** -LEARNING


def joining(material: str) -> str:
    """Italian name of the joining method for the material."""
    mc = material_class(material) or "aluminium"
    return {"tig": "saldatura TIG", "braze": "brasatura o stagnatura"}[MATERIAL[mc][2]]


@dataclass
class Estimate:
    qty: int
    rows: list                   # [(label, process, {level: central € per feed})]
    total: dict                  # {level: (low, mid, high) per feed}
    diy: dict = field(default_factory=dict)   # {level: € per feed} only cut parts: rolling and joints by the user


def estimate(geo, qty: int, material: str) -> Estimate:
    """Cost per feed when `qty` feeds are ordered. A 3D-printed feed gets one row: the print by volume."""
    qty = max(int(qty), 1)
    rows = []
    mc = material_class(material)
    parts, joints = parts_of(geo)
    n_sheet = max(1, sum(p.process != "tube" for p in parts))
    if mc is None:
        vol = sum(p.volume_cm3 * p.qty for p in parts) * 1.25       # infill, walls thicker than the metal
        n_pieces = max(1, math.ceil(geo.z_aperture / PRINT_BED)) * \
            max(1, math.ceil(2 * geo.outer_radius / PRINT_BED))
        r = {lv: L["print_setup"] / qty * n_pieces + vol * L["print_cm3"] for lv, L in LEVELS.items()}
        rows.append(("Stampa 3D (FDM) in {n} pezzi", "print", r, n_pieces))
    else:
        for p in parts:
            rows.append((p.name, p.process, {lv: unit_price(p, lv, qty, material, share=1 / n_sheet) * p.qty for lv in LEVELS}, 1))
        if joints:
            rows.append(("Giunzioni ({j}, {m:.1f} m in tutto)", "joint",
                         {lv: sum(joint_price(j, lv, qty, material) for j in joints) for lv in LEVELS},
                         sum(j.length_m for j in joints)))
        if plated(material):
            rows.append(("Argentatura: avvio lavorazione", "plating",
                         {lv: L["plating_setup"] / qty for lv, L in LEVELS.items()}, 1))
    diy = {}
    if mc is not None:              # radio-amateur way: buy the cut tube and the laser blanks, roll and rivet/solder
        for lv, L in LEVELS.items():
            diy[lv] = max(sum(unit_price(p, lv, qty, material, diy=True, share=1 / n_sheet) * p.qty for p in parts),
                          L["min_order"] / qty)
    total = {}
    for lv, L in LEVELS.items():
        mid = max(sum(r[2][lv] for r in rows), L["min_order"] / qty)
        total[lv] = (mid * SPREAD[0], mid, mid * SPREAD[1])
    return Estimate(qty, rows, total, diy)


def round_eur(x: float) -> int:
    """Prices shown rounded: to 1 € below 20, 5 € below 200, 10 € above."""
    step = 1 if x < 20 else 5 if x < 200 else 10
    return int(max(step, round(x / step) * step))


# ---------------------------------------------------------------- files for the laser-cutting shop
def flat_blanks(geo) -> list[tuple[str, float, list]]:
    """Flat blanks of the sheet parts: (label, thickness, entities) with entities ("circle", cx, cy, r),
    ("arc", cx, cy, r, a0_deg, a1_deg), ("line", x0, y0, x1, y1), each blank drawn around (0, 0).
    Tubes are not here (they are bought and cut to length); the connector holes are drilled after rolling."""
    out = []
    for p in parts_of(geo)[0]:
        d = p.dims
        if p.process == "laser":
            ent = [("circle", 0.0, 0.0, d["od"] / 2)]
            if d["id"] > 0:
                ent.append(("circle", 0.0, 0.0, d["id"] / 2))
        elif p.process == "rolled":
            w, h = math.pi * d["d"], d["L"]
            ent = [("line", -w / 2, -h / 2, w / 2, -h / 2), ("line", w / 2, -h / 2, w / 2, h / 2),
                   ("line", w / 2, h / 2, -w / 2, h / 2), ("line", -w / 2, h / 2, -w / 2, -h / 2)]
        elif p.process == "cone":
            r1, r2, s = d["r1"], d["r2"], d["s"]
            R2 = s * r2 / (r2 - r1)
            R1 = R2 - s
            ang = math.degrees(2 * math.pi * r2 / R2)
            a0, a1 = 90 - ang / 2, 90 + ang / 2
            ent = [("arc", 0.0, 0.0, R2, a0, a1), ("arc", 0.0, 0.0, R1, a0, a1)]
            for a in (a0, a1):
                c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
                ent.append(("line", R1 * c, R1 * sn, R2 * c, R2 * sn))
        else:
            continue
        out.append((p.name, p.t, ent))
    return out


def _bbox(ent):
    xs, ys = [], []
    for e in ent:
        if e[0] == "line":
            xs += [e[1], e[3]]
            ys += [e[2], e[4]]
        else:                                   # circle / arc: points along the curve
            a0, a1 = (e[4], e[5]) if e[0] == "arc" else (0.0, 360.0)
            for i in range(73):
                a = math.radians(a0 + (a1 - a0) * i / 72)
                xs.append(e[1] + e[3] * math.cos(a))
                ys.append(e[2] + e[3] * math.sin(a))
    return min(xs), min(ys), max(xs), max(ys)


def _text(rows, x, y, h, txt, centre=False):
    rows += ["0", "TEXT", "8", "LABELS", "10", f"{x:.3f}", "20", f"{y:.3f}", "40", f"{h:.2f}", "1", txt]
    if centre:                                  # horizontal centre, alignment point = insertion point
        rows += ["72", "1", "11", f"{x:.3f}", "21", f"{y:.3f}"]


def blanks_dxf(geo, tr=lambda s: s) -> bytes:
    """DXF (R12, mm) with every flat blank side by side: under each blank its number and thickness (short, so it
    stays inside the blank width), and below all of them the legend with the part names. One layer per blank.
    Text height 1 % of the drawing width, so the labels stay readable and inside the drawing."""
    blanks = flat_blanks(geo)
    boxes = [_bbox(ent) for _n, _t, ent in blanks]
    gap = 20.0
    # rows no wider than ~1 m (or the widest blank): a long strip does not stretch the drawing
    row_w = max([1000.0] + [b[2] - b[0] for b in boxes])
    rows_of, cur, w = [], [], 0.0
    for k, b in enumerate(boxes):
        bw = b[2] - b[0]
        if cur and w + gap + bw > row_w:
            rows_of.append(cur)
            cur, w = [], 0.0
        w += (gap if cur else 0.0) + bw
        cur.append(k)
    if cur:
        rows_of.append(cur)
    h = max(3.0, min(12.0, row_w / 100.0))
    rows = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    y_top = 0.0
    for ks in rows_of:
        tall = max(boxes[k][3] - boxes[k][1] for k in ks)
        x = 0.0
        for k in ks:
            name, t, ent = blanks[k]
            x0, y0, x1, y1 = boxes[k]
            dx, dy = x - x0, y_top - y1                      # blanks of a row aligned on their top edge
            lay = f"BLANK_{k + 1}"
            for e in ent:
                if e[0] == "circle":
                    rows += ["0", "CIRCLE", "8", lay, "10", f"{e[1] + dx:.3f}", "20", f"{e[2] + dy:.3f}", "40", f"{e[3]:.3f}"]
                elif e[0] == "arc":
                    rows += ["0", "ARC", "8", lay, "10", f"{e[1] + dx:.3f}", "20", f"{e[2] + dy:.3f}", "40",
                             f"{e[3]:.3f}", "50", f"{e[4]:.4f}", "51", f"{e[5]:.4f}"]
                else:
                    rows += ["0", "LINE", "8", lay, "10", f"{e[1] + dx:.3f}", "20", f"{e[2] + dy:.3f}",
                             "11", f"{e[3] + dx:.3f}", "21", f"{e[4] + dy:.3f}"]
            hk = min(h, max(2.0, (x1 - x0) / 6.0))           # short label, never wider than its blank
            _text(rows, x + (x1 - x0) / 2, y_top - tall - 1.8 * h, hk, f"{k + 1}  ({t:.1f} mm)", centre=True)
            x += (x1 - x0) + gap
        y_top -= tall + 4.0 * h
    for k, (name, t, _e) in enumerate(blanks, 1):         # legend, left-aligned under the blanks
        label = f"{k}. {tr(name)} - {t:.1f} mm".encode("ascii", "replace").decode()
        _text(rows, 0.0, y_top - 1.6 * k * h, h, label)
    rows += ["0", "ENDSEC", "0", "EOF"]
    return ("\n".join(rows) + "\n").encode("ascii")


def cut_list_csv(geo, material: str, tr=lambda s: s) -> bytes:
    """Bill of parts for the quote request: part, process, thickness and sizes (mm)."""
    proc = {"tube": "tubo tagliato e sfacciato", "rolled": "lamiera tagliata, calandrata e saldata",
            "cone": "lamiera sviluppata, calandrata a cono e saldata", "laser": "lamiera tagliata al laser"}
    lines = [";".join(tr(h) for h in ("Pezzo", "Lavorazione", "Materiale", "Spessore (mm)", "Misure (mm)"))]
    for p in parts_of(geo)[0]:
        d = p.dims
        size = {"tube": f"OD {d.get('od', 0):.1f} x L {d.get('L', 0):.1f}",
                "rolled": f"D medio {d.get('d', 0):.1f} x L {d.get('L', 0):.1f}",
                "cone": f"r {d.get('r1', 0):.1f} -> {d.get('r2', 0):.1f}, s {d.get('s', 0):.1f}",
                "laser": f"OD {d.get('od', 0):.1f}" + (f" / ID {d['id']:.1f}" if d.get("id") else "")}[p.process]
        if p.holes:
            size += f" + {p.holes.get('drill', 0)} + {p.holes.get('tap', 0)} " + tr("fori connettore")
        lines.append(";".join([tr(p.name), tr(proc[p.process]), material, f"{p.t:.1f}", size]))
    return ("\n".join(lines) + "\n").encode("utf-8-sig")
