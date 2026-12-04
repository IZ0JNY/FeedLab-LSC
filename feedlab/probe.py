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

# connectors: name -> (centre pin Ø, suggested probe rod Ø, panel hole Ø for the flange-mount version, max GHz)
CONNECTORS = {
    "N": (3.04, 4.0, 4.6, 11.0),          # N chassis socket, 4-hole flange; probe: brass/copper rod Ø 3-4 mm
    "SMA": (1.27, 1.3, 4.1, 18.0),        # SMA flange socket with long PTFE; probe: the pin or a Ø 1.3-2 mm rod
}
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
           wall: float = 1.5, probe_len: float | None = None, probe_diam: float | None = None) -> Launcher:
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
    pin, rod, _hole, fmax = CONNECTORS[connector]
    if f_ghz > fmax:
        warns.append(f"connettore {connector} non adatto a {f_ghz:g} GHz")
    zs = [lg / 4] if ports == 1 else [lg / 4, 3 * lg / 4]
    pl = probe_len if probe_len is not None else PROBE_LEN_LAMBDA * lam
    if pl >= guide_diam / 2:
        warns.append("sonda più lunga del raggio della guida: tocca l'asse, accorciala")
    return Launcher(f_ghz, guide_diam, connector, ports, lam, lg, zs, pl,
                    probe_diam if probe_diam is not None else rod, zs[-1] + lg / 2, wall, warns)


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
