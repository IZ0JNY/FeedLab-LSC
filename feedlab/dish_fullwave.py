# SPDX-License-Identifier: GPL-3.0-or-later
"""FeedLab LSCX: results of the feed + dish openEMS model (DeepConfig.dish).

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
        """RHCP and LHCP components (IEEE, wave leaving the antenna, e^{jωt} as openEMS: its DFT uses e^{−jωt}):
        RHCP turns from θ̂ to φ̂ (right hand around r̂), θ̂ − jφ̂, so E_R = (Eθ + jEφ)/√2 and E_L = (Eθ − jEφ)/√2.
        (Before 5/12/2026 the two were swapped.)"""
        return (self.Et + 1j * self.Ep) / math.sqrt(2), (self.Et - 1j * self.Ep) / math.sqrt(2)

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
    if (r.config or {}).get("septum"):
        # septum feed: each port radiates one circular polarisation by itself (no hybrid): the run and its partner
        # give the two senses directly
        cp = {}
        for run, fld in ((r, df), (partner, None)):
            if run is None or run.sphere is None:
                continue
            fld = fld or dish_frame(run.sphere, run.sphere.Pacc)
            ER, EL = fld.circular()
            sense = "R" if abs(ER[0, 0]) >= abs(EL[0, 0]) else "L"
            co, cr = (ER, EL) if sense == "R" else (EL, ER)
            gco = 4 * math.pi * np.abs(co) ** 2 / (2 * ETA0) / fld.pacc
            cp[sense] = {"ar_axis_db": float(axial_ratio_db(ER, EL)[0, 0]), "gain_co_dbi": float(10 * math.log10(gco.max())),
                         "ar": axial_ratio_db(ER, EL), "field": fld, "port": int((run.config or {}).get("excite_port") or 1),
                         "xpd_db": float(20 * np.log10(np.abs(co[0, 0]) / max(np.abs(cr[0, 0]), 1e-30)))}
        out["cp"] = cp
    elif partner is not None and partner.sphere is not None:
        df2 = dish_frame(partner.sphere, partner.sphere.Pacc)
        cp = {}
        for phase in ("R", "L"):
            c = combine_cp(df, df2, phase)
            ER, EL = c.circular()
            ar = axial_ratio_db(ER, EL)
            # the sense of the beam, from the field (the dish reverses the sense of the feed)
            sense = "R" if abs(ER[0, 0]) >= abs(EL[0, 0]) else "L"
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
    keys = ("dish", "cells_per_lambda", "air_cells_per_lambda", "f_lo", "f_hi", "septum")
    return (all(ca.get(k) == cb.get(k) for k in keys) and a.geometry.get("polys") == b.geometry.get("polys")
            and a.geometry.get("septum") == b.geometry.get("septum"))


# ------------------------------------------------------------------ 3D view of the model (feed + dish + struts)
def _lathe(r, z, n_phi: int = 48):
    """Surface of revolution of the polyline (r, z) about the z axis: vertices and triangles."""
    r, z = np.asarray(r, float), np.asarray(z, float)
    ph = np.linspace(0, 2 * np.pi, n_phi, endpoint=False)
    v = np.stack([np.outer(r, np.cos(ph)).ravel(), np.outer(r, np.sin(ph)).ravel(), np.repeat(z, n_phi)], axis=1)
    f = []
    m = len(r)
    for i in range(m - 1):
        for j in range(n_phi):
            a, b = i * n_phi + j, i * n_phi + (j + 1) % n_phi
            c, d = a + n_phi, b + n_phi
            f += [(a, b, d), (a, d, c)]
    return v, np.array(f, int)


def _tube(p0, p1, rad: float, n: int = 12):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    w = d / L
    u = np.cross(w, [0.0, 0.0, 1.0] if abs(w[2]) < 0.9 else [1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    vv = np.cross(w, u)
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = rad * (np.outer(np.cos(ang), u) + np.outer(np.sin(ang), vv))
    v = np.vstack([p0 + ring, p1 + ring])
    f = []
    for j in range(n):
        a, b = j, (j + 1) % n
        f += [(a, b, b + n), (a, b + n, a + n)]
    return v, np.array(f, int)


def model_figure(geo, dish: dict, height: int = 520, mesh_surface: bool = False, elev_deg: float = 30.0,
                 environment: bool = True):
    """Plotly 3D view of what the openEMS / CST model holds: the feed (body of revolution), its probes, the
    paraboloid, the struts and the focus. Same coordinates as the model (mm): feed axis z, dish in front (+z)."""
    import plotly.graph_objects as go
    from .i18n import tr as _tr
    light = dict(ambient=0.5, diffuse=0.8, specular=0.3)
    tr = []

    def mesh(v, f, color, name, opacity=1.0, show=True):
        tr.append(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color=color,
                            opacity=opacity, flatshading=True, lighting=light, name=name, showlegend=show,
                            hoverinfo="name"))
    first = True
    for p in geo.polygons:
        r, z = [float(a) for a, _ in p], [float(b) for _, b in p]
        v, f = _lathe(r + [r[0]], z + [z[0]])
        mesh(v, f, "#b87333", "feed", show=first)
        first = False
    cx = getattr(geo, "coax", None)
    if cx is not None:
        r_in = float(geo.r_input)
        t0 = float(geo.params.get("flange_thickness") or 0.0)
        v, f = _lathe([0.0, r_in, r_in, 0.0], [0.0, 0.0, t0 or 1.0, t0 or 1.0])
        mesh(v, f, "#8c5a2b", "backshort", show=False)
        for k, z in enumerate(cx.probe_z):
            a = np.radians(90.0 * k)
            u = np.array([np.cos(a), np.sin(a), 0.0])
            zz = t0 + float(z)
            v, f = _tube(u * (r_in - cx.probe_len) + [0, 0, zz], u * r_in + [0, 0, zz], 0.5 * cx.probe_diam)
            mesh(v, f, "#ffd700", f"{_tr('sonda')} {k + 1}")
    if dish:
        R, fl = 0.5 * dish["D"], dish["f"]
        z_v = dish["z_focus"] + fl
        if mesh_surface:     # wire-mesh dish: drawn as a net (rings + spokes, not at the real pitch, too fine to see)
            n_r, n_s = 14, 48
            xs, ys, zs = [], [], []
            ph = np.linspace(0, 2 * np.pi, 145)
            for rr in np.linspace(R / n_r, R, n_r):
                xs += list(rr * np.cos(ph)) + [None]; ys += list(rr * np.sin(ph)) + [None]
                zs += [z_v - rr ** 2 / (4 * fl)] * len(ph) + [None]
            rr = np.linspace(0, R, 30)
            for a in np.linspace(0, 2 * np.pi, n_s, endpoint=False):
                xs += list(rr * np.cos(a)) + [None]; ys += list(rr * np.sin(a)) + [None]
                zs += list(z_v - rr ** 2 / (4 * fl)) + [None]
            tr.append(go.Scatter3d(x=xs, y=ys, z=zs, mode="lines", line=dict(color="#7b8794", width=2),
                                   name=_tr("parabola") + " (" + _tr("rete") + ")", hoverinfo="name"))
        else:                # solid dish: fine mesh, smooth shading and a grey shade growing with depth (concave look)
            r = np.linspace(0.0, R, 90)
            v, f = _lathe(r, z_v - r ** 2 / (4 * fl), 180)
            tr.append(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2],
                                intensity=np.hypot(v[:, 0], v[:, 1]), colorscale=[[0, "#6f7c89"], [1, "#d5dde4"]],
                                showscale=False, flatshading=False, name=_tr("parabola"), showlegend=True,
                                lighting=dict(ambient=0.45, diffuse=0.9, specular=0.25, roughness=0.6,
                                              facenormalsepsilon=0, vertexnormalsepsilon=0),
                                lightposition=dict(x=3e4, y=-3e4, z=5e4), hoverinfo="name"))
        st = dish.get("struts") or {}
        for k in range(int(st.get("n") or 0)):
            a = np.radians(st["angle0"] + 360.0 * k / st["n"])
            u = np.array([np.cos(a), np.sin(a), 0.0])
            r_rim = R - 0.5 * st["w"]
            p1 = u * r_rim + [0, 0, z_v - r_rim ** 2 / (4 * fl)]
            p0 = u * st["r_feed"] + [0, 0, st["z_feed"]]
            v, f = _tube(p0, p1, 0.5 * st["w"])
            mesh(v, f, "#444444" if st["mat"] == "metal" else "#c8e6a0", _tr("supporti"), show=k == 0)
        tr.append(go.Scatter3d(x=[0], y=[0], z=[dish["z_focus"]], mode="markers", marker=dict(size=5, color="red"),
                               name=_tr("fuoco")))
    # shown like a real antenna (Ivan, 2026-12-05: "seen from below it looks like an umbrella"): the dish on its mast,
    # pointing up at elev_deg towards +x, feed and struts in front of it. Only the view turns, not the model.
    if dish and environment:
        tr += _beam_traces(geo, dish, _tr)
    e = np.radians(elev_deg)
    th = np.arctan2(-np.cos(e), -np.sin(e))            # rotation about y taking the beam (−z) to (cos e, 0, sin e)
    c_, s_ = np.cos(th), np.sin(th)
    piv = (dish["z_focus"] + dish["f"] + 0.06 * dish["D"]) if dish else 0.0   # pivot just behind the dish vertex
    h = 0.62 * dish["D"] if (dish and environment) else 0.0                     # pivot height above the ground
    for t_ in tr:
        x_, z_ = np.asarray(t_.x, float), np.asarray(t_.z, float) - piv
        t_.x, t_.z = x_ * c_ + z_ * s_, -x_ * s_ + z_ * c_ + h
        if isinstance(t_.meta, dict) and "spill_dirs" in t_.meta:    # spillover: red where it looks at the ground
            dv = np.asarray(t_.meta.pop("spill_dirs"), float)
            up = (-dv[:, 0] * s_ + dv[:, 2] * c_) / np.linalg.norm(dv, axis=1)
            t_.intensity = np.clip(up / 0.02, -1, 1)
            t_.meta = None
    if dish and environment:
        tr = _environment_traces(dish, float(elev_deg), h, _tr) + tr
    fig = go.Figure(tr)
    ax = dict(visible=False)
    sc = dict(aspectmode="data", xaxis=ax, yaxis=ax, zaxis=ax)
    if dish and environment:          # fixed box: the same zoom at every elevation (the slider only turns the dish)
        D = dish["D"]
        rx, ry, rz = [-1.1 * D, 2.1 * D], [-1.6 * D, 1.6 * D], [0.0, h + 1.45 * D]
        sc = dict(aspectmode="manual", aspectratio=dict(x=1.0, y=1.0, z=(rz[1] - rz[0]) / (3.2 * D)),
                  xaxis=dict(ax, range=rx), yaxis=dict(ax, range=ry), zaxis=dict(ax, range=rz))
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"),
                      scene=dict(**sc,
                                 bgcolor=SKY_TOP if (dish and environment) else None,
                                 camera=dict(eye=dict(x=1.05, y=-1.35, z=0.4) if not (dish and environment)
                                             else dict(x=0.3, y=-0.8, z=0.17),
                                             center=dict(x=0.04, y=0, z=0.0) if (dish and environment) else None,
                                             up=dict(x=0, y=0, z=1))))
    return fig


VIEW_ELEV_DEG = 30.0      # default elevation of the dish in the 3D view
SKY_TOP = "#e3eef8"
GROUND_IN = "#9fb884"
SPILL_HOT, SPILL_COLD = "#f03e3e", "#a5c8e4"


def rim_half_angle_deg(fD: float) -> float:
    """Half angle under which the feed sees the rim of a prime-focus dish: 2·atan(1 / 4(f/D))."""
    return math.degrees(2 * math.atan(1.0 / (4.0 * fD)))


def _beam_traces(geo, dish: dict, _tr) -> list:
    """Main beam (in front of the aperture, as wide as the dish then opening at the −3 dB width, widened for
    the eye when it is very narrow) and the spillover: the feed's radiation that misses the rim, a cone from the
    focus between the rim angle ψ0 and ψ0 + 14°, drawn as a short collar around the rim. Model coordinates (feed axis z, beam to −z). Each spillover vertex
    carries the vertical component of its direction (filled in by model_figure after turning to the elevation)."""
    import plotly.graph_objects as go
    D, fl = dish["D"], dish["f"]
    R = 0.5 * D
    z_v = dish["z_focus"] + fl
    z_ap = z_v - R ** 2 / (4 * fl)
    lam = 299.792458 / float(geo.f_ghz)
    hp = math.radians(max(70.0 * lam / D, 4.0))          # the beam is drawn at least 4° wide, else it is a line
    L = 1.15 * D
    s = np.linspace(0.0, 1.0, 24)
    zz = z_ap - s * L
    rr = 0.92 * R * (1 - s) ** 0.6 + np.tan(hp / 2) * s * L     # aperture-wide near the dish, then the −3 dB cone
    v, f = _lathe(rr, zz, 64)
    out = [go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], intensity=np.repeat(s, 64),
                     colorscale=[[0, "#fcc419"], [1, "#fff3bf"]], opacity=0.26, showscale=False, flatshading=False,
                     lighting=dict(ambient=0.9, diffuse=0.2, specular=0.0), name=_tr("fascio principale"),
                     hoverinfo="name", showlegend=True)]
    psi0 = math.radians(rim_half_angle_deg(dish["fD"]))
    rho0 = 2 * fl / (1 + math.cos(psi0))
    n_a, n_p = 10, 72
    ps = np.linspace(psi0, psi0 + math.radians(14.0), n_a)
    ph = np.linspace(0, 2 * np.pi, n_p, endpoint=False)
    P, F = np.meshgrid(ps, ph, indexing="ij")
    d = rho0 * (1.0 + 0.16 * (P - psi0) / (ps[-1] - psi0))
    pts = np.stack([d * np.sin(P) * np.cos(F), d * np.sin(P) * np.sin(F), dish["z_focus"] + d * np.cos(P)], -1)
    pts = pts.reshape(-1, 3)
    tri = []
    for i in range(n_a - 1):
        for j in range(n_p):
            a, b = i * n_p + j, i * n_p + (j + 1) % n_p
            tri += [(a, b, b + n_p), (a, b + n_p, a + n_p)]
    tri = np.array(tri, int)
    sp = go.Mesh3d(x=pts[:, 0], y=pts[:, 1], z=pts[:, 2], i=tri[:, 0], j=tri[:, 1], k=tri[:, 2],
                   opacity=0.55, flatshading=False, showscale=False, cmin=-1, cmax=1, showlegend=True,
                   colorscale=[[0, SPILL_HOT], [0.5, SPILL_HOT], [0.5, SPILL_COLD], [1, SPILL_COLD]],
                   lighting=dict(ambient=0.9, diffuse=0.2, specular=0.0),
                   name=_tr("spillover (oltre il bordo)"), hoverinfo="name")
    sp.meta = {"spill_dirs": (pts - [0.0, 0.0, dish["z_focus"]]).tolist()}
    out.append(sp)
    return out


def _environment_traces(dish: dict, elev_deg: float, h: float, _tr) -> list:
    """Ground (a disc fading into the sky colour at the horizon), the mast, and outside the dish
    the elevation indicator: horizon, beam axis and the arc between them with its label. World coordinates."""
    import plotly.graph_objects as go
    D = dish["D"]
    Rg = 1.6 * D
    x0 = 0.5 * D
    out = []
    r = np.linspace(0.0, Rg, 24)
    v, f = _lathe(r, np.zeros_like(r), 120)
    v[:, 0] += x0
    out.append(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2],
                         intensity=np.hypot(v[:, 0] - x0, v[:, 1]) / Rg,
                         colorscale=[[0, GROUND_IN], [0.55, GROUND_IN], [1, SKY_TOP]], showscale=False,
                         lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0), name=_tr("terreno (290 K)"),
                         hoverinfo="name", showlegend=True))
    v, f = _tube([0.0, 0.0, 0.0], [0.0, 0.0, h], 0.022 * D, 16)
    out.append(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color="#868e96",
                         flatshading=True, lighting=dict(ambient=0.5, diffuse=0.8, specular=0.3), name=_tr("palo"),
                         hoverinfo="name", showlegend=False))
    # elevation indicator in the vertical plane of the beam, outside the dish (radius > D/2): the horizon, the beam
    # axis and the arc between them
    y = 0.0
    r1, r2 = 0.56 * D, 1.0 * D
    e = math.radians(elev_deg)
    out.append(go.Scatter3d(x=[r1, r2], y=[y, y], z=[h, h], mode="lines", hoverinfo="skip", showlegend=False,
                            line=dict(color="#495057", width=3, dash="dash")))
    out.append(go.Scatter3d(x=[r1 * math.cos(e), (r2 + 0.25 * D) * math.cos(e)], y=[y, y],
                            z=[h + r1 * math.sin(e), h + (r2 + 0.25 * D) * math.sin(e)], mode="lines",
                            hoverinfo="skip", showlegend=False, line=dict(color="#c92a2a", width=4)))
    ra = 0.8 * D
    aa = np.linspace(0.0, e, 48)
    out.append(go.Scatter3d(x=ra * np.cos(aa), y=np.full_like(aa, y), z=h + ra * np.sin(aa), mode="lines",
                            hoverinfo="skip", showlegend=False, line=dict(color="#c92a2a", width=5)))
    am = 0.5 * e
    out.append(go.Scatter3d(x=[(ra + 0.13 * D) * math.cos(am)], y=[y], z=[h + (ra + 0.13 * D) * math.sin(am)],
                            mode="text", text=[f"<b>{elev_deg:.0f}°</b>"], textfont=dict(size=18, color="#c92a2a"),
                            hoverinfo="skip", showlegend=False))
    out.append(go.Scatter3d(x=[r2], y=[y], z=[h], mode="text", text=["  " + _tr("orizzonte")],
                            textfont=dict(size=12, color="#495057"), textposition="middle right", hoverinfo="skip",
                            showlegend=False))
    return out


# ------------------------------------------------------------------ CST far-field text files (ANTC input)
def read_cst_farfield(text: str) -> dict:
    """Far field exported by CST (Farfield > Export > ASCII, θ/φ grid, the format ANTC reads): returns theta, phi
    (deg), the directivity or gain grid (linear, [theta, phi]) and which quantity it is. The grid must be regular."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    head = lines[0] if lines else ""
    rows = []
    for ln in lines:
        try:
            v = [float(x) for x in ln.replace(",", " ").split()]
        except ValueError:
            continue
        if len(v) >= 3:
            rows.append(v[:3])
    a = np.array(rows, float)
    if a.size == 0:
        raise ValueError("no numeric rows")
    th, ph = np.unique(np.round(a[:, 0], 6)), np.unique(np.round(a[:, 1], 6))
    if len(th) * len(ph) != len(a):
        raise ValueError("the far field is not a regular theta/phi grid")
    it = np.searchsorted(th, np.round(a[:, 0], 6))
    ip = np.searchsorted(ph, np.round(a[:, 1], 6))
    grid = np.empty((len(th), len(ph)))
    grid[it, ip] = a[:, 2]
    unit_db = "dB" in head or grid.min() < 0
    quantity = "gain" if ("Gain" in head or "gain" in head) else "directivity"
    if ph[-1] - ph[0] > 359.5:                 # 0 and 360 both present: drop 360 (same direction)
        ph, grid = ph[:-1], grid[:, :-1]
    i_t = np.unravel_index(np.argmax(grid), grid.shape)[0]
    flipped = bool(th[i_t] > 90.0 and th[0] <= 0.0 + 1e-9 and th[-1] >= 180.0 - 1e-9)
    if flipped:                                # beam to −z (FeedLab's CST macro): seen from the dish, θ' = 180 − θ,
        th = 180.0 - th[::-1]                  # φ' = −φ, so the main beam is at θ = 0 as ANTC wants
        phn = (-ph) % 360.0
        order = np.argsort(phn)
        ph, grid = phn[order], grid[::-1][:, order]
    return {"theta": th, "phi": ph, "value": 10 ** (grid / 10) if unit_db else grid, "quantity": quantity,
            "header": head.strip(), "flipped": flipped}


def antenna_temp_curve(theta, phi, value, elevs, model: str = "antc", tilt_phi_deg: float = 90.0, f_ghz: float = 1.296,
                       zenith_db: float = 0.05) -> list[float]:
    prof = noise.brightness_profile(model, f_ghz, zenith_db)
    return [noise.antenna_temp_pattern(theta, phi, value, float(el), prof, tilt_phi_deg) for el in elevs]


def write_cst_farfield(df: DishField) -> str:
    """The whole antenna's far field in CST's ASCII layout on a 1° grid (θ 0-180, φ 0-359), as ANTC reads it:
    Theta, Phi, Dir.Abs, Dir.Th, Dir.Ph, Left, Right (dBi)."""
    from scipy.interpolate import RegularGridInterpolator
    w = noise._sphere_weights(df.theta, df.phi)
    U = df.power()
    k = 4 * math.pi / float((U * w).sum())
    ER, EL = df.circular()
    comps = [U, np.abs(df.Et) ** 2, np.abs(df.Ep) ** 2, np.abs(EL) ** 2, np.abs(ER) ** 2]
    ph_ext = np.concatenate([df.phi, [df.phi[0] + 360.0]])
    th1, ph1 = np.arange(0.0, 181.0), np.arange(0.0, 360.0)
    T, P = np.meshgrid(th1, ph1, indexing="ij")
    pts = np.stack([T.ravel(order="F"), P.ravel(order="F")], axis=1)      # θ fastest, as CST/ANTC
    cols = []
    for c in comps:
        c_ext = np.concatenate([c, c[:, :1]], axis=1)
        f = RegularGridInterpolator((df.theta, ph_ext), c_ext * k)
        cols.append(10 * np.log10(np.maximum(f(pts), 1e-30)))
    out = ["Theta [deg.]    Phi [deg.]     Dir.Abs [dBi  ]    Dir.Th [dBi  ]    Dir.Ph [dBi  ]      Left [dBi  ]     "
           "Right [dBi  ] ", "-" * 122]
    for i, (t, p) in enumerate(pts):
        out.append("%8.3f        %8.3f        " % (t, p) + "    ".join("%14.3e" % c[i] for c in cols))
    return "\n".join(out) + "\n"
