# SPDX-License-Identifier: GPL-3.0-or-later
"""Receive chain around the feed, for G/T (FeedLab LSCX): mesh of the dish, feed support struts, isolation between
the two probes, loss between the probe and the LNA.

The same functions are used by the fast laboratory (feedlab.explore) and by the openEMS deep analysis
(feedlab.deep_analysis), so that both give the same budget.

Sources
* Mesh: T. Y. Otoshi (JPL), Artech 2008 (see reflector.mesh_transmission_db). The power that goes through the
  mesh sees what is behind the dish (ground) instead of the sky.
* Struts: plane-wave shadow of n struts of width w over the radius (Baars, «The paraboloidal reflector antenna in
  radio astronomy and communication», 2007, §6.4: η = (1 − A_s/A)², A_s/A = n·w·(D/2) / (π D²/4)); the scattered
  power is about 2·A_s/A of the power on the dish and part of it goes to the warm ground. The fraction to the ground
  (STRUT_GROUND_FRAC) is set so that metal struts on a 1.9 m 23 cm dish add ≈ 3 K at 30° elevation, the value KB2SA
  found with CST against fibreglass struts («High performance 1.9m station for 23cm EME», 2024, §6.4).
  Fibreglass struts scatter much less (thin dielectric): STRUT_FACTOR.
* Isolation between the probes (two probes, dual linear or CP with a hybrid): the noise of the other port (its
  load or the TX line at ambient temperature) reaches the RX port attenuated by the isolation: T = T0 / 10^(S12/10)
  (KB2SA §8.6: 14 dB → 12 K, 1.2 dB of RX sensitivity).
* Loss between probe and LNA: every 0.1 dB adds T0·(10^(0.1/10) − 1) ≈ 7 K before the LNA (KB2SA §5.2: 0.1 dB of
  relay and connectors cost ≈ 1 dB of RX sensitivity on a quiet 23 cm EME system).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

T0 = 290.0
STRUT_FACTOR = {"none": 0.0, "fiberglass": 0.1, "metal": 1.0}   # shadow / scattering relative to metal
STRUT_GROUND_FRAC = 0.15                                          # part of the scattered power that sees the ground


@dataclass
class Struts:
    n: int = 0                 # number of struts (0 = none, or the feed is held by the dish centre)
    width_mm: float = 0.0      # width seen by the wave (tube Ø or flat side)
    material: str = "none"     # none | fiberglass | metal

    def area_ratio(self, D_mm: float) -> float:
        """Shadow of the struts over the aperture (plane wave from the dish to the focus)."""
        if self.n <= 0 or self.width_mm <= 0 or D_mm <= 0:
            return 0.0
        return self.n * self.width_mm * (D_mm / 2) / (math.pi * D_mm ** 2 / 4)

    def efficiency(self, D_mm: float) -> float:
        a = STRUT_FACTOR.get(self.material, 1.0) * self.area_ratio(D_mm)
        return max(0.0, 1 - a) ** 2

    def noise_K(self, D_mm: float, t_ground: float = T0) -> float:
        return STRUT_FACTOR.get(self.material, 1.0) * 2 * self.area_ratio(D_mm) * STRUT_GROUND_FRAC * t_ground


def isolation_noise_K(isolation_db: float | None, t_port: float = T0) -> float:
    """Noise from the other probe's port reaching the RX port (None = one probe, nothing)."""
    if isolation_db is None:
        return 0.0
    return t_port / 10 ** (isolation_db / 10)


def loss_noise_K(loss_db: float, t_phys: float = T0) -> float:
    """Noise of a loss in front of the LNA, referred to the LNA input."""
    return t_phys * (10 ** (max(loss_db, 0.0) / 10) - 1)


def mesh_leakage(mesh_mm: float | None, wire_mm: float | None, lam_mm: float) -> float:
    if not mesh_mm or not wire_mm:
        return 0.0
    from .reflector import mesh_leakage as _ml
    return _ml(mesh_mm, wire_mm, lam_mm)


def system_temp(t_ant: float, loss_db: float, t_rx: float, iso_K: float = 0.0) -> dict:
    """Tsys at the LNA input: antenna (and the other port's noise) attenuated by the losses in front of the LNA,
    plus the noise of those losses, plus the LNA."""
    line = 10 ** (-loss_db / 10)
    ant = t_ant * line
    iso = iso_K * line
    ln = (1 - line) * T0
    return {"ant": ant, "iso": iso, "line": ln, "rx": t_rx, "sys": ant + iso + ln + t_rx, "t_ant": t_ant,
            "loss_db": loss_db}


def gt_cost_of_loss_db(step_db: float, t_ant: float, t_rx: float) -> float:
    """dB of G/T lost by adding step_db of loss between the probe and the LNA (KB2SA §5.2)."""
    t1 = t_ant + t_rx
    line = 10 ** (-step_db / 10)
    t2 = t_ant * line + (1 - line) * T0 + t_rx
    return 10 * math.log10(t2 / (t1 * line))


def default_chain(dish_kind: str) -> dict:
    """Typical values when the user gives none (Ivan: «valori medi»): a prime-focus feed on 4 aluminium struts of
    about 20 mm, an offset feed on its arm out of the beam; two probes with 25 dB of isolation (a common value for
    dual-probe feeds, KB2SA measured 14 dB on a poor one)."""
    prime = dish_kind == "prime"
    return {"struts_n": 4 if prime else 0, "strut_w_mm": 20.0 if prime else 0.0,
            "strut_mat": "metal" if prime else "none", "iso_db": 25.0}


def extras(dish, chain: dict | None, ports: int = 1) -> dict:
    """Receive-chain fields for explore.Scenario and deep_analysis.DishSpec from the dish (mesh) and the chain set
    in the «Ingresso coassiale» tab (struts, isolation between the two probes)."""
    c = {**default_chain(getattr(dish, "kind", "offset")), **(chain or {})}
    mesh = getattr(dish, "surface", "solid") == "mesh"
    return {"mesh_mm": getattr(dish, "mesh_mm", None) if mesh else None,
            "wire_mm": getattr(dish, "wire_mm", None) if mesh else None,
            "struts_n": int(c["struts_n"] or 0), "strut_w_mm": float(c["strut_w_mm"] or 0.0),
            "strut_mat": str(c["strut_mat"] or "none"),
            "port_iso_db": float(c["iso_db"]) if int(ports or 1) == 2 and c.get("iso_db") is not None else None}
