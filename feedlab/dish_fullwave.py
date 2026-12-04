# SPDX-License-Identifier: GPL-3.0-or-later
"""FeedLab LSC: results of the feed + dish openEMS model (DeepConfig.dish).

Bill KB2SA (December 2026): the dish and the feed interact (the feed sits in the field the dish reflects back, the
struts and the dish edge scatter), and that changes gain, S12, axial ratio and pattern; the usual analysis, feed
alone first and the dish added afterwards with physical optics (W1GHZ, FeedLab's fast model), does not see it.
Here the dish is in the FDTD model, so all of it comes straight out of the far field of the whole antenna:

* gain from the field of the whole antenna and the power accepted by the probe (no aperture integration),
  aperture efficiency G / (πD/λ)², beamwidths and first sidelobe in the E and H planes, cross-polar level;
* S11 and S21 between the two probes (isolation) with the dish in place;
* axial ratio, when both probes have been simulated (two runs: probe 1 fed, then probe 2): the far fields are combined
  as a 90° hybrid does;
* antenna temperature and G/T against elevation from the whole pattern (ANTC, M. Macaš and R. Galuščák 2009, the
  method Bill uses with CST; see noise.antenna_temp_pattern).

The script computes with the feed axis along +z, so the dish beam points to -z. Everything here is turned to the dish
frame first: beam along θ = 0, x (probe 1, E-plane) unchanged, y and z reversed (a 180° turn about x).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import noise, reflector, rxchain
from .deep_analysis import DeepResult, Sphere

ETA0 = 376.730313668
C0 = 299792458.0


def is_dish(r: DeepResult) -> bool:
    return bool((r.config or {}).get("dish"))


def _unit(th, ph):
    st, ct, sp, cp = np.sin(th), np.cos(th), np.sin(ph), np.cos(ph)
    t_hat = np.stack([ct * cp, ct * sp, -st])
    p_hat = np.stack([-sp, cp, np.zeros_like(th)])
    return t_hat, p_hat


@dataclass
class DishField:
    """Far field in the dish frame on a regular (theta, phi) grid, theta from the beam axis. E at r = 1 m (V/m)."""
    f_ghz: float
    theta: np.ndarray
    phi: np.ndarray
    Et: np.ndarray
    Ep: np.ndarray
    pacc: float

    @property
    def lam_mm(self) -> float:
        return C0 / (self.f_ghz * 1e9) * 1e3

    def power(self) -> np.ndarray:
        return np.abs(self.Et) ** 2 + np.abs(self.Ep) ** 2

    def gain(self) -> np.ndarray:
        """IEEE gain (linear) of every direction: 4π U / P_accepted, U = |E|² r² / 2η0 at r = 1 m."""
        return 4 * math.pi * self.power() / (2 * ETA0) / self.pacc

    def directivity(self) -> np.ndarray:
        w = noise._sphere_weights(self.theta, self.phi)
        U = self.power()
        return 4 * math.pi * U / float((U * w).sum())

    def ludwig3(self, phi_idx: int) -> tuple[np.ndarray, np.ndarray]:
        p = math.radians(self.phi[phi_idx])
        Et, Ep = self.Et[:, phi_idx], self.Ep[:, phi_idx]
        return Et * math.cos(p) - Ep * math.sin(p), Et * math.sin(p) + Ep * math.cos(p)

    def circular(self) -> tuple[np.ndarray, np.ndarray]:
        """RHCP and LHCP components (IEEE, wave leaving the antenna, e^{jωt}): E_R = (Eθ − jEφ)/√2, E_L = (Eθ + jEφ)/√2."""
        return (self.Et - 1j * self.Ep) / math.sqrt(2), (self.Et + 1j * self.Ep) / math.sqrt(2)

    def plane_cut(self, phi_deg: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Whole plane through the beam: angle −180..180 (negative side = phi + 180), Ludwig-3 co and cross."""
        i = int(np.argmin(np.abs(((self.phi - phi_deg) + 180) % 360 - 180)))
        j = int(np.argmin(np.abs(((self.phi - phi_deg - 180) + 180) % 360 - 180)))
        co_i, cr_i = self.ludwig3(i)
        co_j, cr_j = self.ludwig3(j)
        ang = np.concatenate([-self.theta[::-1], self.theta[1:]])
        co = np.concatenate([co_j[::-1], co_i[1:]])
        cr = np.concatenate([cr_j[::-1], cr_i[1:]])
        return ang, co, cr


def dish_frame(sph: Sphere, pacc: float | None = None) -> DishField:
    """Turn a script-frame sphere (beam to −z) into the dish frame (beam to θ = 0)."""
    th, ph = np.radians(sph.theta), np.radians(sph.phi)
    TH, PH = np.meshgrid(th, ph, indexing="ij")
    t_hat, p_hat = _unit(TH, PH)
    E = sph.Et[None] * t_hat + sph.Ep[None] * p_hat                 # cartesian, script frame
    E = np.stack([E[0], -E[1], -E[2]])                               # 180° about x
    # the same samples seen from the dish: θ' = 180 − θ, φ' = −φ
    th2 = math.pi - TH
    ph2 = (-PH) % (2 * math.pi)
    t2, p2 = _unit(th2, ph2)
    Et2 = (E * t2).sum(axis=0)
    Ep2 = (E * p2).sum(axis=0)
    theta = np.degrees(math.pi - th)[::-1]
    phi_new = np.degrees((-ph) % (2 * math.pi))
    order = np.argsort(phi_new)
    return DishField(sph.f_ghz, theta, phi_new[order], Et2[::-1][:, order], Ep2[::-1][:, order],
                     float(pacc if pacc is not None else sph.Pacc))


def _width(ang, db, level):
    """Full width (deg) where the cut stays above `level` dB around the peak."""
    i0 = int(np.argmax(db))
    r = i0
    while r < len(db) - 1 and db[r] > level:
        r += 1
    left = i0
    while left > 0 and db[left] > level:
        left -= 1
    if r == i0 or left == i0:
        return float("nan")
    xr = np.interp(level, [db[r], db[r - 1]], [ang[r], ang[r - 1]])
    xl = np.interp(level, [db[left], db[left + 1]], [ang[left], ang[left + 1]])
    return float(xr - xl)


def _first_sidelobe(ang, db):
    """First sidelobe (dB below the peak), the highest of the first local maxima on the two sides."""
    i0 = int(np.argmax(db))
    out = []
    for step in (1, -1):
        i = i0
        while 0 < i + step < len(db) - 1 and db[i + step] <= db[i]:
            i += step
        while 0 < i + step < len(db) - 1 and db[i + step] >= db[i]:
            i += step
        if 0 < i < len(db) - 1:
            out.append(db[i])
    return float(max(out) - db[i0]) if out else float("nan")


def cut_metrics(df: DishField, phi_deg: float) -> dict:
    ang, co, cr = df.plane_cut(phi_deg)
    ref = np.abs(co).max()
    db = 20 * np.log10(np.abs(co) / ref + 1e-15)
    xdb = 20 * np.log10(np.abs(cr) / ref + 1e-15)
    hp = _width(ang, db, -3.0)
    main = np.abs(ang) <= max(2 * (hp if np.isfinite(hp) else 10.0), 2.0)
    return {"hpbw_deg": hp, "bw10_deg": _width(ang, db, -10.0), "sidelobe_db": _first_sidelobe(ang, db),
            "xpol_db": float(xdb[main].max()), "squint_deg": float(ang[int(np.argmax(db))])}


def axial_ratio_db(E_R, E_L) -> np.ndarray:
    a, b = np.abs(E_R), np.abs(E_L)
    return 20 * np.log10((a + b) / np.maximum(np.abs(a - b), 1e-30))


def combine_cp(df1: DishField, df2: DishField, sense: str = "R") -> DishField:
    """Both probes through a 90° hybrid: E = (E1 ∓ jE2)/√2 (probe 2 lags for one sense, leads for the other); the
    accepted power of the pair is the sum of the two runs' halves (each run fed one probe with all the power)."""
    s = -1j if sense == "R" else 1j
    k = 1 / math.sqrt(2)
    return DishField(df1.f_ghz, df1.theta, df1.phi, k * (df1.Et + s * df2.Et), k * (df1.Ep + s * df2.Ep),
                     0.5 * (df1.pacc + df2.pacc))


def gt_vs_elevation(df: DishField, D_mm: float, elevs, model: str = "antc", tilt_phi_deg: float = 90.0,
                    nf_db: float = 0.3, line_loss_db: float = 0.0, rms_mm: float = 0.0, iso_db: float | None = None,
                    zenith_db: float = 0.05, t_ground: float = 290.0) -> dict:
    """T antenna, Tsys and G/T against elevation from the whole pattern. Gain at the LNA input: simulated gain
    × Ruze × line loss; Tsys at the LNA input as in rxchain.system_temp (the other probe's load adds T0/10^(S21/10))."""
    prof = noise.brightness_profile(model, df.f_ghz, zenith_db, t_ground)
    P = df.power()
    g = float(df.gain().max()) * reflector.ruze(rms_mm, df.lam_mm) * 10 ** (-line_loss_db / 10)
    trx = noise.receiver_temp(nf_db)
    iso_K = rxchain.isolation_noise_K(iso_db)
    rows = []
    for el in elevs:
        ta = noise.antenna_temp_pattern(df.theta, df.phi, P, float(el), prof, tilt_phi_deg)
        ts = rxchain.system_temp(ta, line_loss_db, trx, iso_K)
        rows.append({"elev": float(el), "t_ant": ta, "t_sys": ts["sys"], "g_over_t_db": 10 * math.log10(g / ts["sys"])})
    return {"gain_dbi": 10 * math.log10(g), "rows": rows, "model": model}


def analyze(r: DeepResult, partner: DeepResult | None = None) -> dict:
    """Main numbers of a feed + dish run (and of its partner run with the other probe fed, for CP)."""
    dsh = r.config["dish"]
    D = float(dsh["D"])
    if r.sphere is None:
        raise ValueError("feed + dish: the run has no full sphere")
    pacc = r.sphere.Pacc
    df = dish_frame(r.sphere, pacc)
    lam = df.lam_mm
    G = df.gain()
    i_max = np.unravel_index(int(np.argmax(G)), G.shape)
    g_peak = float(G[i_max])
    D_lin = float(df.directivity().max())
    out = {"f_ghz": df.f_ghz, "D_mm": D, "fD": float(dsh.get("fD") or dsh["f"] / D), "focus_mm": dsh.get("focus_mm"),
           "struts": dsh.get("struts") or {}, "gain_dbi": 10 * math.log10(g_peak),
           "directivity_dbi": 10 * math.log10(D_lin),
           "eta_ap": g_peak / (math.pi * D / lam) ** 2, "rad_eff": g_peak / D_lin,
           "peak_theta_deg": float(df.theta[i_max[0]]), "E": cut_metrics(df, 0.0), "H": cut_metrics(df, 90.0),
           "field": df}
    f = r.freq_ghz
    out["s11_f0_db"] = float(np.interp(df.f_ghz, f, r.s11_db))
    if r.s21 is not None:
        s21 = 20 * np.log10(np.abs(r.s21) + 1e-15)
        out["s21_db"] = s21
        out["iso_f0_db"] = float(-np.interp(df.f_ghz, f, s21))
        out["iso_min_db"] = float(-s21.max())
    # gain over the band from the cuts (boresight field and accepted power of each frequency)
    gb = []
    for ff in r.ff:
        if not np.isfinite(ff.Pacc) or ff.Pacc <= 0:
            continue
        k = int(np.argmin(np.abs(ff.theta - 180.0)))                 # the beam is at θ = 180° in the script
        U = float((np.abs(ff.Et[k]) ** 2 + np.abs(ff.Ep[k]) ** 2).max())
        gb.append({"f_ghz": ff.f_ghz, "gain_dbi": 10 * math.log10(4 * math.pi * U / (2 * ETA0) / ff.Pacc)})
    out["gain_band"] = gb
    if partner is not None and partner.sphere is not None:
        df2 = dish_frame(partner.sphere, partner.sphere.Pacc)
        cp = {}
        for sense in ("R", "L"):
            c = combine_cp(df, df2, sense)
            ER, EL = c.circular()
            ar = axial_ratio_db(ER, EL)
            co, cr = (ER, EL) if sense == "R" else (EL, ER)
            gco = 4 * math.pi * np.abs(co) ** 2 / (2 * ETA0) / c.pacc
            cp[sense] = {"ar_axis_db": float(ar[0, 0]), "gain_co_dbi": float(10 * math.log10(gco.max())),
                         "ar": ar, "field": c,
                         "xpd_db": float(20 * np.log10(np.abs(co[0, 0]) / max(np.abs(cr[0, 0]), 1e-30)))}
        out["cp"] = cp
    return out


def same_model(a: DeepResult, b: DeepResult) -> bool:
    """b is the same feed + dish with the other probe fed (partner run for circular polarisation)."""
    ca, cb = a.config or {}, b.config or {}
    if not (ca.get("dish") and cb.get("dish")):
        return False
    if int(ca.get("excite_port") or 1) == int(cb.get("excite_port") or 1):
        return False
    keys = ("dish", "cells_per_lambda", "air_cells_per_lambda", "f_lo", "f_hi")
    return all(ca.get(k) == cb.get(k) for k in keys) and a.geometry.get("polys") == b.geometry.get("polys")
