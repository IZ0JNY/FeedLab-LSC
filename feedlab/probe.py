# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Coaxial probe launcher for the circular input guide of the low-band feeds (FeedLab LSC, 1.2-6 GHz).

On 23/13/9/6 cm the feed is not screwed to a WR flange: a coaxial connector (N or SMA) on the wall of the
circular guide carries a probe (a rod along a diameter) and the back of the guide is closed by a flat plate
(backshort). Classic design rules (W1GHZ Microwave Antenna Book, ch. 6; VE4MA / W2IMU practice):

* the probe stands λg/4 in front of the backshort: the short is transformed into an open circuit at the probe,
  so all the power goes forward;
* for two linear ports (dual polarisation, or circular with an external 90° hybrid) the second probe is
  rotated by 90° and stands 3λg/4 from the backshort, λg/2 in front of the first one;
* the probe length is a starting value (≈ 0.23 λ0 from the inner wall): it is trimmed for minimum S11 by
  measurement or with openEMS. A thicker probe gives more bandwidth;
* after the last probe at least λg/2 of plain guide lets the evanescent modes of the probe die out before the
  horn starts.

All lengths in mm.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .waveguide import wavelength_mm

@dataclass(frozen=True)
class Connector:
    """Square 4-hole flange jack (female) screwed on the outside of the guide wall. The dielectric (PTFE) goes
    through the wall, the probe is the centre pin (or a rod soldered to it) that sticks into the guide."""
    name: str
    pin_diam: float            # centre contact Ø
    ptfe_diam: float           # dielectric Ø = centre hole in the wall (the wall becomes the outer conductor)
    flange: float              # flange side (square)
    spacing: float             # fixing holes, centre to centre (along a side)
    fix_hole: float            # fixing holes Ø of the connector flange (datasheet); the screw must pass them
    tap_drill: float           # tap drill Ø to thread the wall (else clearance hole of the screw + nut)
    screw: str
    f_max_ghz: float
    rod_diam: float            # suggested probe rod Ø (thicker = more bandwidth)
    parts: tuple = ()          # (maker, code, note) commercial references
    sources: tuple = ()


# Dimensions from the makers' drawings (December 2026):
#  N: Telegärtner J01021A0202 / J01021C0103 (flange 25.4, holes 18.25, Ø 3.3), Amphenol 332100 (25.40, 18.20);
#     N line outer conductor Ø 7.0 mm (IEC 61169-16), centre conductor Ø 3.04 mm.
#  SMA: Pasternack PE4111 and Fairview FMCN1685 (flange 12.70, holes 8.64, flange holes Ø 2.59, recommended
#     2.72), Bulgin RFSMAA4JCC… (12.70 / 8.60, extended PTFE Ø 3.9-4.1 mm).
CONNECTORS = {
    "N": Connector("N", 3.04, 7.0, 25.4, 18.25, 3.3, 2.5, "M3", 11.0, 4.0,
                   parts=(("Telegärtner", "J01021A0202", "flangia 25,4 mm, fori 18,25 mm, 0-11 GHz"),
                          ("Telegärtner", "J01021C0103", "N con flangia a 4 fori, a saldare"),
                          ("Amphenol RF", "172117", "N da pannello, flangia 4 fori, terminale tondo")),
                   sources=("https://www.telegaertner.com/fileadmin/pdms_files/J01021A0202KP.pdf",
                            "https://telegaertner.com/fileadmin/pdms_files/J01021C0103KP.pdf",
                            "https://www.amphenolrf.com/172117-30.html")),
    "SMA": Connector("SMA", 1.27, 4.1, 12.7, 8.64, 2.6, 1.6, "M2", 18.0, 1.3,
                     parts=(("Bulgin", "RFSMAA4JCCDGFI", "PTFE prolungato Ø 3,9 × 15 mm, pin 0,64 mm"),
                            ("Pasternack", "PE4111", "flangia 12,7 mm, fori 8,64 mm, a saldare"),
                            ("Fairview Microwave", "FMCN1685", "flangia 12,7 mm, fori 8,64 mm, coppa a saldare")),
                     sources=("https://bulgin.com/products/pub/media/bulgin/data/SMA_Series_RF_Connectors.pdf",
                              "https://pasternack.com/images/ProductPDF/PE4111.pdf",
                              "https://fairviewmicrowave.com/content/dam/infinite-electronics/product-assets/fairview-microwave/product-datasheets/FMCN1685.pdf")),
}


@dataclass(frozen=True)
class Flange:
    """Square 4-hole flange of a panel connector: the variants differ between makers (Ivan: check the datasheet)."""
    flange: float              # side of the square
    spacing: float             # fixing holes, centre to centre (along a side)
    fix_hole: float            # holes Ø of the flange (the screw passes them)
    tap_drill: float           # tap drill Ø to thread the wall
    screw: str
    makers: str = ""           # who makes it (examples)
    source: str = ""


# Flange variants seen on the makers' drawings (December 2026). The first one of each connector is the default.
#  N 25.4: Telegärtner J01021A0202 / J01021C0103 (25.4, 18.25, Ø 3.3), Amphenol 332100 (25.40, 18.20)
#  N 17.5: Coax-Connectors 25-371-2-B3 (17.5, 12.7, 4 x Ø 3.2), G-Wave N-KFD0901 (17.5 x 17.5, spacing 12.7)
#  SMA 12.7: Pasternack PE4111, Fairview FMCN1685 (12.70, 8.64, Ø 2.59-2.72), Bulgin RFSMAA4JCC… (12.70 / 8.60)
FLANGES = {
    "N": {"25.4": Flange(25.4, 18.25, 3.3, 2.5, "M3", "Telegärtner J01021A0202 / J01021C0103, Amphenol 172117",
                         "https://www.telegaertner.com/fileadmin/pdms_files/J01021A0202KP.pdf"),
          "17.5": Flange(17.5, 12.7, 3.2, 2.5, "M3", "Coax-Connectors 25-371-2-B3, G-Wave N-KFD0901",
                         "https://coax-connectors.com/wp-content/uploads/2021/08/25-371-2-B3-REV-A00-1.pdf")},
    "SMA": {"12.7": Flange(12.7, 8.64, 2.6, 1.6, "M2", "Pasternack PE4111, Fairview FMCN1685, Bulgin RFSMAA4JCC…",
                           "https://pasternack.com/images/ProductPDF/PE4111.pdf")},
}
CUSTOM = "custom"                          # flange measured by the user on his connector / datasheet
FLANGE_KEYS = ("flange", "spacing", "fix_hole", "tap_drill", "screw")
CUSTOM_KEYS = FLANGE_KEYS + ("ptfe_diam", "pin_diam")   # + centre hole (PTFE) and pin of the user's connector
SCREWS = ("M2", "M2.5", "M3", "M4", "4-40 UNC", "2-56 UNC")
# usual drills for each screw: (clearance hole Ø, tap drill Ø), mm (ISO 273 medium; #33/#43 and #44/#50 for UNC)
SCREW_DRILLS = {"M2": (2.4, 1.6), "M2.5": (2.9, 2.05), "M3": (3.4, 2.5), "M4": (4.5, 3.3),
                "4-40 UNC": (2.9, 2.26), "2-56 UNC": (2.3, 1.85)}


def flange_of(connector: str, variant: str | None = None, custom: dict | None = None) -> Flange:
    """The flange of a connector: a listed variant, the user's own measures (variant 'custom'), or the default."""
    if variant == CUSTOM and custom:
        base = next(iter(FLANGES[connector].values()))
        c = {k: custom[k] for k in FLANGE_KEYS if custom.get(k)}
        return Flange(**{**{k: getattr(base, k) for k in FLANGE_KEYS},
                         **c}, makers="misure dell'utente")
    v = FLANGES[connector]
    return v.get(variant or "", next(iter(v.values())))


SCREW_D = {"M2": 2.0, "M2.5": 2.5, "M3": 3.0, "M4": 4.0, "4-40 UNC": 2.845, "2-56 UNC": 2.184}
SCREW_PITCH = {"M2": 0.4, "M2.5": 0.45, "M3": 0.5, "M4": 0.7, "4-40 UNC": 25.4 / 40, "2-56 UNC": 25.4 / 56}
FIX_MODES = ("tap", "nut")                 # threaded holes in the wall, or through holes with screw and nut
# how the flat flange sits on the round tube (Ivan, 5/12/2026): shim/file by hand, saddle adapter, flattened wall
SEATS = ("shim", "saddle", "flat")
SADDLE_MIN = 1.5                           # saddle adapter: thickness at its thinnest line (centre), mm
FLAT_MIN_WALL = 1.0                        # flattened wall: at least this much wall left under the flange, mm
FLANGE_T = {"N": 2.0, "SMA": 1.3}          # flange thickness of the panel jacks (for the screw length)
SCREW_LENGTHS = (4, 5, 6, 8, 10, 12, 14, 16, 20, 25, 30)


def hardware_text(screw: str, length: float, fix: str, connectors: int = 1, tr=None) -> str:
    """Screws and nuts to buy for the connectors (Ivan, 6/12/2026: «the model of screw»): 4 per connector,
    socket head cap screws in stainless steel, hex nuts inside the guide when the holes are through holes."""
    if tr is None:
        from .i18n import tr
    unc = "UNC" in screw
    n = 4 * max(1, int(connectors))
    txt = tr("{n} viti {std} {s} × {l} mm, inox A2").format(n=n, std="ASME B18.3" if unc else "ISO 4762", s=screw,
                                                            l=f"{length:g}")
    if fix == "nut":
        txt += " + " + tr("{n} dadi {std} {s}, inox A2").format(n=n, std="ASME B18.2.2" if unc else "ISO 4032", s=screw)
    return txt


def clear_hole(screw: str, fl_hole: float | None = None) -> float:
    """Through hole in the guide wall for the screw (+ nut inside): ISO 273 medium; never smaller than needed."""
    return SCREW_DRILLS.get(screw, (3.4, 2.5))[0]


def screw_for(fl_hole: float) -> str:
    """The biggest screw that passes the flange holes with at least 0.15 mm of play (metric first)."""
    best = "M2"
    for name in ("M2", "M2.5", "M3", "M4"):
        if fl_hole >= SCREW_D[name] + 0.15:
            best = name
    return best


def screw_check(fl: Flange, wall: float | None = None) -> list[str]:
    """The screw must pass the flange holes; the tap drill must be the one of that screw; enough threads in the
    wall for a tapped hole (else through holes with nuts)."""
    out = []
    d = SCREW_D.get(fl.screw)
    if d and fl.fix_hole < d + 0.1:
        out.append(f"la vite {fl.screw} non passa nei fori Ø {fl.fix_hole:g} mm della flangia: usa {screw_for(fl.fix_hole)}")
    std = SCREW_DRILLS.get(fl.screw)
    if std and abs(fl.tap_drill - std[1]) > 0.2:
        out.append(f"preforo Ø {fl.tap_drill:g} mm non adatto alla vite {fl.screw} (serve Ø {std[1]:g} mm)")
    if wall and SCREW_PITCH.get(fl.screw) and wall / SCREW_PITCH[fl.screw] < 3:
        out.append(f"parete da {wall:.2f} mm: solo {wall / SCREW_PITCH[fl.screw]:.1f} filetti della {fl.screw}, "
                   "meglio fori passanti con dado")
    return out


def flange_check(fl: Flange, ptfe_diam: float) -> list[str]:
    """Holes inside the flange and clear of the centre hole."""
    out = []
    if fl.spacing / 2 + fl.fix_hole / 2 > fl.flange / 2 - 0.5:
        out.append(f"fori di fissaggio troppo vicini al bordo della flangia ({fl.spacing:g} mm in {fl.flange:g} mm)")
    if fl.spacing / math.sqrt(2) - fl.fix_hole / 2 < ptfe_diam / 2 + 1.0:
        out.append("fori di fissaggio troppo vicini al foro centrale")
    return out


PROBE_LEN_LAMBDA = 0.23                    # probe length / λ0, starting value (trim it)
TE11_CUTOFF = 1.8412                       # first root of J1'
TM01_CUTOFF = 2.4048                       # first root of J0


def default_connector(f_ghz: float) -> str:
    """N on 23, 13 and 9 cm (power, mechanical strength); SMA is offered too and is the usual choice on 6 cm."""
    return "N" if f_ghz < 5.0 else "SMA"


@dataclass
class Launcher:
    f_ghz: float
    guide_diam: float                     # inner Ø of the circular input guide
    connector: str
    ports: int                            # 1 = single linear, 2 = two orthogonal probes (dual / CP with hybrid)
    lam0: float
    lam_g: float
    probe_z: list                         # distance of each probe from the backshort
    probe_len: float                      # from the inner wall towards the axis
    probe_diam: float
    min_guide_len: float                  # backshort -> start of the horn, at least
    wall: float = 1.5
    warnings: list = field(default_factory=list)
    flange: str = ""                      # flange variant (FLANGES key or CUSTOM), "" = the default one
    custom: dict = field(default_factory=dict)
    fix: str = "tap"                      # fixing holes: "tap" (threaded in the wall) or "nut" (through + nut)
    seat: str = "shim"                    # flange on the tube: "shim" (by hand), "saddle" (adapter), "flat" (spot face)

    @property
    def con(self) -> Connector:
        """The connector with the flange variant chosen (holes, screws)."""
        import dataclasses
        fl = flange_of(self.connector, self.flange, self.custom)
        base = CONNECTORS[self.connector]
        own = self.custom if self.flange == CUSTOM else {}
        return dataclasses.replace(base, flange=fl.flange, spacing=fl.spacing,
                                   fix_hole=fl.fix_hole, tap_drill=fl.tap_drill, screw=fl.screw,
                                   ptfe_diam=float(own.get("ptfe_diam") or base.ptfe_diam),
                                   pin_diam=float(own.get("pin_diam") or base.pin_diam))

    @property
    def sheet_length(self) -> float:
        """Developed length of the sheet rolled into the input tube (neutral fibre at mid wall)."""
        return math.pi * (self.guide_diam + self.wall)


def guide_wavelength(f_ghz: float, diam: float) -> float:
    lam = wavelength_mm(f_ghz)
    lc = math.pi * diam / TE11_CUTOFF
    if lam >= lc:
        return float("inf")
    return lam / math.sqrt(1 - (lam / lc) ** 2)


def design(f_ghz: float, guide_diam: float, connector: str | None = None, ports: int = 1,
           wall: float = 1.5, probe_len: float | None = None, probe_diam: float | None = None,
           flange: str | None = None, custom: dict | None = None, fix: str = "tap",
           seat: str = "shim") -> Launcher:
    connector = connector or default_connector(f_ghz)
    if connector not in CONNECTORS:
        raise ValueError(f"unknown connector {connector}")
    lam = wavelength_mm(f_ghz)
    lg = guide_wavelength(f_ghz, guide_diam)
    warns = []
    if math.isinf(lg):
        warns.append(f"guida Ø {guide_diam:.1f} mm sotto il cutoff del TE11 a {f_ghz:g} GHz "
                     f"(serve Ø > {TE11_CUTOFF * lam / math.pi:.1f} mm)")
        lg = 4 * lam                       # placeholder so that the rest is still drawn
    if guide_diam > TM01_CUTOFF * lam / math.pi:
        warns.append(f"guida Ø {guide_diam:.1f} mm: propaga anche il TM01 (oltre {TM01_CUTOFF * lam / math.pi:.1f} mm); "
                     "la sonda deve restare ben centrata")
    con = CONNECTORS[connector]
    rod, fmax = con.rod_diam, con.f_max_ghz
    if f_ghz > fmax:
        warns.append(f"connettore {connector} non adatto a {f_ghz:g} GHz")
    zs = [lg / 4] if ports == 1 else [lg / 4, 3 * lg / 4]
    pl = probe_len if probe_len is not None else PROBE_LEN_LAMBDA * lam
    if pl >= guide_diam / 2:
        warns.append("sonda più lunga del raggio della guida: tocca l'asse, accorciala")
    if flange not in (None, "", CUSTOM) and flange not in FLANGES[connector]:
        flange = None                      # a variant of the other connector (N <-> SMA): its default
    fl = flange_of(connector, flange, custom)
    ptfe = float((custom or {}).get("ptfe_diam") or con.ptfe_diam) if flange == CUSTOM else con.ptfe_diam
    warns += flange_check(fl, ptfe)
    fix = fix if fix in FIX_MODES else "tap"
    seat = seat if seat in SEATS else "shim"
    sg = _seat(guide_diam / 2 + wall, fl.flange, wall, seat)
    if seat == "flat" and sg["wall_left"] <= 0:
        warns.append(f"zona spianata: la parete da {wall:g} mm è più sottile della freccia di {sg['gap']:.2f} mm, "
                     "la spianatura la bucherebbe: usa l'adattatore a sella")
    elif seat == "flat" and sg["wall_left"] < FLAT_MIN_WALL:
        warns.append(f"zona spianata: sotto la flangia restano {sg['wall_left']:.2f} mm di parete (ne servono almeno "
                     f"{FLAT_MIN_WALL:g} mm): usa l'adattatore a sella o una parete più spessa")
    # threads in the wall along a screw: with the spot face, from the flat plane down to the inner surface
    b, r_in = fl.spacing / 2, guide_diam / 2
    w_screw = sg["flange_x"] - math.sqrt(max(r_in * r_in - b * b, 0.0)) if seat == "flat" else wall
    warns += [w for w in screw_check(fl, max(w_screw, 0.0) or None)
              if fix == "tap" or "filetti" not in w]
    if flange == CUSTOM and (custom or {}).get("pin_diam") and float(custom["pin_diam"]) >= ptfe:
        warns.append("pin più grosso del foro centrale: controlla le quote del connettore")
    return Launcher(f_ghz, guide_diam, connector, ports, lam, lg, zs, pl,
                    probe_diam if probe_diam is not None else rod, zs[-1] + lg / 2, wall, warns,
                    flange or "", dict(custom or {}) if flange == CUSTOM else {}, fix, seat)


def guide_diam_of(geo) -> float:
    """Inner Ø of the feed's input guide (where the probe goes)."""
    return 2 * float(geo.r_input)


def input_length_of(geo) -> float:
    """Length of plain cylinder from the backshort (z = 0) to the first change of radius."""
    prof = geo.profile
    return float(_last_z_at(prof, prof[0][1]))


def _last_z_at(prof, r0):
    z_last = prof[0][0]
    for z, r in prof:
        if abs(r - r0) > 1e-6:
            break
        z_last = z
    return z_last


def check_feed(geo, launcher: Launcher) -> list[str]:
    """Warnings of the launcher fitted into this feed's input guide."""
    out = list(launcher.warnings)
    L = input_length_of(geo)
    if L + 1e-6 < launcher.min_guide_len:
        out.append(f"guida d'ingresso lunga {L:.1f} mm: per {'le sonde' if launcher.ports == 2 else 'la sonda'} "
                   f"servono almeno {launcher.min_guide_len:.1f} mm dal fondo all'inizio della tromba")
    return out


def holes(launcher: Launcher, z0: float = 0.0) -> list[dict]:
    """Holes to drill in the input guide wall for each connector: z from the backshort, angle around the axis
    (0° and 90° for two probes), centre hole Ø and the 4 fixing holes (offsets on the flattened wall, mm).
    z0: z of the inner face of the backshort in the feed's coordinates (the base plate thickness)."""
    con = launcher.con
    h = con.spacing / 2
    out = []
    for k, z in enumerate(launcher.probe_z):
        clear = clear_hole(con.screw)
        out.append({"z": z0 + z, "angle_deg": 90.0 * k, "centre_diam": con.ptfe_diam, "fix_diam": con.fix_hole,
                    "tap_drill": con.tap_drill, "clear_diam": clear, "screw": con.screw, "fix_mode": launcher.fix,
                    "drill": con.tap_drill if launcher.fix == "tap" else clear, "seat": launcher.seat,
                    "flange_side": con.flange,
                    "fix": [(-h, -h), (h, -h), (h, h), (-h, h)]})
    return out


def _seat(R_out: float, flange: float, wall: float, seat: str) -> dict:
    h = flange / 2
    gap = R_out - math.sqrt(max(R_out * R_out - h * h, 0.0))
    if seat == "saddle":
        x = R_out + SADDLE_MIN                   # flat top of the adapter = inner face of the flange
    elif seat == "flat":
        x = R_out - gap                          # the wall is milled flat down to the corners of the flange
    else:
        x = R_out                                # flange touching the tube on its centre line
    return {"R_out": R_out, "gap": gap, "flange_x": x, "wall_left": wall - gap if seat == "flat" else wall,
            "saddle_centre": SADDLE_MIN, "saddle_edge": SADDLE_MIN + gap}


def seat_info(launcher: Launcher) -> dict:
    """Where the flange sits and what it needs: gap under the corners, flange inner face distance from the axis,
    wall left by the spot face, saddle thickness (centre / edges), screw length (flange + saddle + wall + nut)."""
    con = launcher.con
    R_out = launcher.guide_diam / 2 + launcher.wall
    sg = _seat(R_out, con.flange, launcher.wall, launcher.seat)
    b = con.spacing / 2
    R_in = launcher.guide_diam / 2
    d = SCREW_D.get(con.screw, 3.0)
    # along a screw: flange + (saddle or gap) + wall, down to the inner surface of the guide at that offset
    grip = FLANGE_T.get(launcher.connector, 2.0) + sg["flange_x"] - math.sqrt(max(R_in * R_in - b * b, 0.0))
    need = grip + (0.8 * d + 1.0 if launcher.fix == "nut" else 0.0)
    sg["screw_len"] = next((L for L in SCREW_LENGTHS if L >= need), math.ceil(need))
    sg["screw_need"] = need
    sg["probe_extra"] = max(sg["flange_x"] - R_out, 0.0)  # pin has to reach the wall through the saddle
    return sg


def flat_spot_ok(launcher: Launcher) -> tuple[bool, float]:
    """The square flange sits on a round tube: the gap under its corners (sagitta over the half diagonal of the
    flange) must stay small, else a flat seat (spot face) or a saddle is needed. Returns (ok, gap mm)."""
    con = launcher.con
    R = launcher.guide_diam / 2 + launcher.wall
    half = con.flange / 2
    gap = R - math.sqrt(max(R * R - half * half, 0.0))
    return gap <= 0.3, gap
