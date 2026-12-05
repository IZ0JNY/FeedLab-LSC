"""FeedLab GUI — run with:  feedlab-gui   (or: streamlit run feedlab/app.py)"""
from __future__ import annotations

import html
import io
import inspect
import json
import math
import contextlib
import os
import tempfile
import time
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as _st
import streamlit.components.v1 as _components

import feedlab
from feedlab import credits as _credits_mod
from feedlab import filenames as _filenames
from feedlab import outdir as _outdir
from feedlab import sim_export as _sim_export

from feedlab import i18n
from feedlab import diagnostics as _diag
from feedlab import section_marks
from feedlab import mesh3d as _mesh3d
from feedlab import flanges as flanges_mod

_diag.setup()                     # log file of the errors (also when app.py runs without feedlab_main.py)


def _T(tpl: str, **kw) -> str:
    """Whole-sentence template: translated as one catalogue entry, then filled in."""
    return i18n.tr(tpl).format(**kw)

st = i18n.wrap(_st)

from feedlab import (app_openems, cad, dishes, drawing, efficiency, explore, materials, plate, geometry, modematch, noise, openems_local, openems_sim, patterns, tolerance,
                     reflector, wizard)
from feedlab.waveguide import F_MAX_GHZ, F_MIN_GHZ, HAM_BANDS_GHZ, is_x_band, wavelength_mm

S = st.session_state


def _fragment(fn):
    """st.fragment where available: widgets inside rerun only that function, not the whole page (13 tabs)."""
    frag = getattr(_st, "fragment", None)
    return frag(fn) if frag else fn

if "lang" not in S:
    S.lang = i18n.default_lang()
i18n.set_lang(S.lang)
st.set_page_config(page_title="FeedLab LSCX — feed per parabole a 23, 13, 9, 6 e 3 cm", page_icon="📡", layout="wide")
from feedlab import beta as _beta
_bst = _beta.status()
if _bst["expiry"]:                                 # 30-day test builds only (off since 0.4.15)
    if _bst["expired"]:
        st.error(f"⛔ FeedLab {feedlab.__version__} BETA TEST: la versione di prova è scaduta "
                 f"(valida {_beta.VALID_DAYS} giorni dall'installazione). Scarica la versione aggiornata.")
        st.link_button("⬇️ Scarica l'ultima versione", _beta.RELEASES_URL)
        st.stop()
    if not S.get("beta_seen"):                     # pop-up once per launch (new session = new launch)
        S["beta_seen"] = True

        @_st.dialog("🧪 BETA TEST")
        def _beta_popup():
            st.markdown(f"**FeedLab {feedlab.__version__} BETA TEST**")
            st.write(_T("Versione di prova valida {n} giorni dall'installazione.", n=_beta.VALID_DAYS))
            _c1, _c2 = st.columns(2)
            _c1.metric("Giorni rimasti", _bst["days_left"])
            _c2.metric("Scadenza", f"{_bst['expires']:%d/%m/%Y}")
            st.write("Alla scadenza il programma si disattiva: scarica la versione aggiornata da GitHub.")
            st.markdown("<div style='text-align:center;font-weight:600;margin-top:0.8em'>"
                        + i18n.tr("Chiudere questa finestra per continuare (✕ in alto a destra).") + "</div>",
                        unsafe_allow_html=True)

        _beta_popup()
if "update_info" not in S:                         # new version on GitHub: checked once per launch
    from feedlab import updates as _updates
    S["update_info"] = _updates.check(feedlab.__version__, i18n.get_lang())
    if S["update_info"]:
        _upd = S["update_info"]

        @_st.dialog(i18n.tr("🆕 Nuova versione disponibile"), width="large")
        def _update_popup():
            st.markdown(_T("**FeedLab {new}** è disponibile (stai usando la {cur}).", new=_upd["version"],
                           cur=feedlab.__version__))
            st.markdown(f"**{i18n.tr('Cosa c’è di nuovo')}**")
            _st.markdown(_upd["notes"] or i18n.tr("Vedi le note di rilascio su GitHub."))   # already in the right language
            st.link_button("⬇️ Scarica la nuova versione", _upd["url"])

        _update_popup()
WORK = Path(tempfile.gettempdir()) / "feedlab_work"
WORK.mkdir(exist_ok=True)

BANDS = {f"{v * 1000:.0f} MHz ({k})": v for k, v in HAM_BANDS_GHZ.items()}
# outputs of a 3 cm feed: WR-75 or WR-90 as FeedLab 1.1.0 (Ivan 5/12/2026: «Niente SMA per i 10 GHz»)
X_OUTPUTS = {"WR-75": "WR-75", "WR-90": "WR-90"}


# ---------------------------------------------------------------- helpers
DEFAULT_MATERIAL = "Alluminio 6082/6061 T6"


def _defaults():
    S.setdefault("f_ghz", None)                       # start blank: the user picks frequency, dish, feed, material
    S.setdefault("dish", None)
    S.setdefault("feed_kind", None)
    S.setdefault("material_sel", DEFAULT_MATERIAL)    # feed material preset at start (a loaded project overrides it)
    S.setdefault("material", S["material_sel"])
    S.setdefault("overrides", {})
    S.setdefault("wall", None)
    S.setdefault("cands", None)
    S.setdefault("fullwave", None)


_defaults()


class _Skip(Exception):
    """raised inside a tab when frequency, dish, feed type or material are not chosen yet"""


def _missing():
    return [t for t, ok in (("frequenza", S.f_ghz), ("parabola", S.dish), ("tipo di feed", S.feed_kind),
                            ("materiale", S.material)) if not ok]


def _need():
    """stop the current tab (not the whole page) until the start-up choices are made"""
    miss = _missing()
    if miss:
        st.info(_T("Per iniziare seleziona: {what}. Frequenza e materiale nella barra laterale, la parabola nella "
                   "Procedura guidata, il tipo di feed in Progetto feed.", what=", ".join(_T(m) for m in miss)))
        raise _Skip


_ANGLES = ("alpha", "a1", "a2", "angle", "flare_angle")


def _big_changes(over, base):
    """keys of the RF geometry changed a lot from the starting design (> 5 % on a dimension, > 2° on an angle);
    the input guide length is left out (it does not change the radiation)"""
    out = []
    for k, v in (over or {}).items():
        b = base.get(k)
        if "input_length" in k or not isinstance(v, (int, float)) or not isinstance(b, (int, float)):
            continue
        if (abs(v - b) > 2.0) if (k in _ANGLES or k.endswith("_deg")) else (abs(v - b) > 0.05 * max(abs(b), 1e-6)):
            out.append(k)
    return out


def _start_values(kind):
    """dimensions of the starting design (no user changes) under the names used by the overrides"""
    dish = S.dish or wizard.dish_from_prime(600, 0.6)
    base = {}
    try:
        g0 = geometry.build_rect_kind(kind, S.f_ghz, _fd_design(), S.get("wr_wg") or wizard._wg_for(S.f_ghz), wall=S.wall) \
            if kind in geometry.RECT_KINDS else geometry.build(kind, S.f_ghz, fD=_fd_design(), wall=S.wall)
        base.update({k: v for k, v in g0.params.items() if isinstance(v, (int, float))})
    except Exception:
        pass
    try:
        base.update(explore.base_values(kind, S.f_ghz, _fd_design(), S.wall))
    except Exception:
        pass
    return base


def _openems_hint(keys):
    """reminder only (never blocks): significant geometry changes are worth a full-wave check"""
    if keys:
        st.info(_T("Geometria modificata in modo significativo rispetto al progetto di partenza ({keys}): il simulatore "
                   "rapido resta indicativo, è consigliabile verificarla con una simulazione openEMS (scheda Full-wave "
                   "openEMS) prima di costruire.", keys=", ".join(keys)), icon="💡")


def _sync_taper(src: str, dst: str):
    """The edge-taper slider exists in the wizard and in the Laboratory: moving one moves the other and switches the
    illumination to the user's taper (the feed is redesigned at once for it)."""
    S[dst] = S[src]
    S["ill_taper"] = S[src]
    S["ill_mode"] = "taper"


def _fd_design() -> float:
    """f/D the feed is designed for: from the illumination chosen in the wizard (edge taper or goal), else the
    dish f/D. Every tab builds the feed with it; the efficiency is always evaluated on the real dish."""
    return float(S.get("fd_design") or (S.dish.fD if S.dish else 0.6))


_DIAG_INPUT = ("La tromba diagonale si alimenta dalla sua guida quadrata d'ingresso, eccitata lungo la diagonale "
               "(sonda a 45° o transizione da guida WR ruotata di 45°): piastrina non necessaria.")


def _rect_input_info(geo) -> str:
    """How a pyramidal / diagonal horn connects to the waveguide (Plate and Drawing tabs, sidebar)."""
    wg = geo.params.get("wg")
    fl = None
    if wg:
        from feedlab import flanges as _fl
        fl = _fl.FLANGES.get(wg)
    if geo.kind == "rect_horn":
        if fl is None:
            return i18n.tr("La tromba rettangolare si collega direttamente alla guida WR: piastrina non necessaria.")
        return _T("La tromba rettangolare si collega direttamente alla guida {wg}: la base è la sua flangia {name} "
                  "({shape}, con i fori standard). Piastrina non necessaria.", wg=wg, name=fl.name,
                  shape=i18n.tr("flangia rotonda" if fl.shape == "round" else "flangia quadrata"))
    if fl is None:
        return i18n.tr(_DIAG_INPUT)
    return _T("La tromba diagonale si alimenta dalla sua guida quadrata d'ingresso, eccitata lungo la diagonale. "
              "La base è la flangia {name} della {wg} ({shape}) ruotata di 45°: l'apertura della {wg} attraversa la "
              "base ed entra a gradino nella guida quadrata (transizione WR → guida quadrata a 45°, così il campo E "
              "della {wg} cade lungo la diagonale). Il gradino non è adattato: verificalo con una misura. "
              "Piastrina non necessaria.", wg=wg, name=fl.name,
              shape=i18n.tr("flangia rotonda" if fl.shape == "round" else "flangia quadrata"))


def current_geometry():
    dish = S.dish or wizard.dish_from_prime(600, 0.6)
    kind = S.feed_kind
    ov = dict(S.overrides.get(kind, {}))
    if kind in geometry.RECT_KINDS:
        return geometry.build_rect_kind(kind, S.f_ghz, _fd_design(), S.get("wr_wg") or wizard._wg_for(S.f_ghz),
                                        wall=S.wall, **ov)
    return geometry.build(kind, S.f_ghz, fD=_fd_design(), wall=S.wall, **ov)


def _plate_rf_now(geo, wg):
    """(polarisation, circular-guide Ø, corner radius, optimised) of the λ/4 plate for the feed and waveguide shown
    NOW. Both the mounting tab and the plate tab read it, before their widgets, so neither ever uses the Ø or the
    radius of a previous band, feed or waveguide (the mounting tab comes first in the page: it used to get the plate
    of the previous run → "below cutoff" at 24 GHz after two quick band changes, Ivan 2026-12-03)."""
    from feedlab.waveguide import RECT_WG as _rw
    dc0 = float(round(2 * geo.r_input, 3))
    if S.get("plate_w_dcirc_src") != dc0:
        if S.get("plate_w_dcirc_src") is not None or "plate_w_dcirc" not in S:   # None: a project's Ø stays
            S["plate_w_dcirc"] = dc0
        S["plate_w_dcirc_src"] = dc0
    rr0 = float(round(min(2.0, 0.08 * _rw[wg].a_mm), 2)) if wg in _rw else 0.0
    if S.get("plate_w_rr_wg") != wg or "plate_w_rr" not in S:
        S["plate_w_rr"], S["plate_w_rr_wg"] = rr0, wg
    rf = ("H" if S.get("plate_w_pol") == "Orizzontale" else "V", float(S["plate_w_dcirc"]),
          float(S["plate_w_rr"]), bool(S.get("plate_w_opt", True)))
    S["plate_rf"] = rf
    return rf


def _plate_rf_sync(geo):
    """_plate_rf_now for the tabs drawn before the mounting and plate tabs (Drawing & STEP, openEMS): their «λ/4
    plate + WR» option read plate_rf of the previous run, so it was off at the first run («open the WR plate tab
    once» did nothing: opening a tab does not run anything) and after a band change it used the plate of the
    previous band (check 1.0.4)."""
    wg = S.get("wr_wg")
    if wg and not isinstance(geo, geometry.RectHornGeometry):
        from feedlab.waveguide import RECT_WG as _rw
        if wg in _rw:
            _plate_rf_now(geo, wg)


@st.cache_data(show_spinner=False)
def run_modematch(sections: tuple, f_list: tuple, n_modes: int):
    r = modematch.simulate(list(sections), np.array(f_list), n_modes=n_modes)
    return r


@st.cache_data(show_spinner=False)
def quick_pattern(kind: str, sections: tuple, f0: float, rect_params: tuple | None):
    if rect_params:
        a, b, AH, AE, L = rect_params
        g = geometry.RectHornGeometry(kind, f0, {"a": a, "b": b, "aperture_H": AH, "aperture_E": AE, "axial_length": L})
        return geometry.rect_pattern(g, n=80, n_theta=361), None
    r = modematch.simulate(list(sections), [f0], n_modes=16)
    return modematch.aperture_pattern(r, 0, f0, n_rho=48, n_phi=60, n_theta=361), r.aperture_modes[0]


def angle_at_db(theta_deg, level_db, at=-10.0) -> float | None:
    """Total angle (°) between the two directions where the pattern first falls to `at` dB (linear interpolation)."""
    th = np.asarray(theta_deg, float); v = np.asarray(level_db, float)
    idx = np.where(v <= at)[0]
    if not idx.size or idx[0] == 0:
        return None
    i = idx[0]
    t = th[i - 1] + (at - v[i - 1]) * (th[i] - th[i - 1]) / (v[i] - v[i - 1])
    return 2 * float(t)


# st.metric with an informative note under the value (not a change): grey, without the ↑/↓ arrow (delta_arrow
# exists only in newer Streamlit; the arrow made «± 0.087» or «davanti all'apertura» read as a rise, check 1.0.4)
_INFO_DELTA = {"delta_color": "off", **({"delta_arrow": "off"} if "delta_arrow" in inspect.signature(_st.metric).parameters
                                         else {})}
FILL_3D = 0.90         # every 3D view shows the whole part at 90 % of the largest size that fits the window (Ivan)
LOBE_FILL_3D = 0.95    # 3D lobe: the circle it can turn in fills 95 % of the plot (whole lobe at any angle, Ivan)
_ORTHO = 0.463         # orthographic camera: an axis with aspectratio 1 spans this fraction of the plot height (measured)


def _bbox3d(fig):
    """Lowest and highest corner of all the 3D data of a figure and (a sample of) its points; None if it has none."""
    pts = []
    for tr_ in fig.data:
        xyz = [getattr(tr_, a, None) for a in ("x", "y", "z")]
        if any(v is None for v in xyz):
            continue
        a = [np.asarray(v, dtype=float).ravel() for v in xyz]
        if len({len(v) for v in a}) == 1 and a[0].size:
            p_ = np.column_stack(a)
            pts.append(p_[np.all(np.isfinite(p_), axis=1)])
    if not pts or not sum(len(p_) for p_ in pts):
        return None
    pts = np.concatenate(pts)
    if len(pts) > 20000:                              # enough points for the silhouette
        pts = pts[np.linspace(0, len(pts) - 1, 20000).astype(int)]
    return pts.min(axis=0), pts.max(axis=0), pts


def _far(fig, fill: float = FILL_3D, width_px: int = 900, h_min: int = 360, h_max: int = 820, any_turn: bool = False):
    """Fit a 3D view: the whole part fills `fill` of the plot, centred, and the plot height follows the part's
    shape (a squat feed gets a lower plot instead of a big empty page).

    Orthographic camera (Ivan, 2026-12-02): with plotly's perspective camera the part had to be seen from close
    up to fill the frame, and a round plate looked bent. In orthographic projection the size on screen does not
    depend on the camera distance or on the plot width: aspectratio 1 is _ORTHO of the plot height, and the part is scaled through
    aspectratio. `width_px` is the narrowest plot width the part must also fit in.

    any_turn (3D lobe, Ivan 2026-12-05): the frame holds the sphere around the middle of the data, so the whole
    lobe stays visible however it is turned with the mouse, for any feed, band and dynamic range."""
    bb = _bbox3d(fig)
    eye = fig.layout.scene.camera.eye
    e = np.array([eye.x, eye.y, eye.z], float) if eye.x is not None else np.array([1.25, 1.25, 1.25])
    if bb is None or fig.layout.scene.aspectmode not in ("data", None):
        return fig
    span = bb[1] - bb[0]
    span = np.maximum(span, 1e-3 * span.max() + 1e-12)
    dn = span / span.max()                          # true proportions, longest side 1
    pts = (bb[2] - (bb[0] + bb[1]) / 2) / span * dn  # the part's own points, box centred on the origin
    f_ = -e / np.linalg.norm(e)
    up = np.array([0.0, 0.0, 1.0]) if abs(f_[2]) < 0.999 else np.array([0.0, 1.0, 0.0])
    r_ = np.cross(f_, up); r_ /= np.linalg.norm(r_); u_ = np.cross(r_, f_)
    px, py = pts @ r_, pts @ u_
    ex, ey = float(np.ptp(px)), float(np.ptp(py))   # projected size (longest side of the part = 1)
    if any_turn:                                    # turning about the middle never leaves this circle
        ex = ey = 2.0 * float(np.max(np.linalg.norm(pts, axis=1)))
        px = py = np.zeros(1)
    top = (fig.layout.margin.t if fig.layout.margin.t is not None else 40) if fig.layout.title.text else 0
    leg = 40 if any(getattr(t, "showlegend", None) for t in fig.data) and fig.layout.legend.orientation == "h" else 0
    h = int(min(max(0.75 * width_px * ey / max(ex, 1e-9) + top + leg, h_min), h_max))
    hs = max(h - top - leg, 1)
    k = fill / (_ORTHO * max(ey, ex * hs / width_px))   # scene units per unit of the part
    sh = k * ((px.max() + px.min()) / 2 * r_ + (py.max() + py.min()) / 2 * u_)   # middle of the part
    d_ = sh - f_ * 4.0 * k                          # far enough not to clip; the distance does not zoom
    fig.update_layout(height=h, margin=dict(l=0, r=0, b=0, t=top),
                      scene_aspectmode="manual", scene_aspectratio=dict(x=float(dn[0] * k), y=float(dn[1] * k),
                                                                        z=float(dn[2] * k)),
                      scene_camera=dict(eye=dict(x=float(d_[0]), y=float(d_[1]), z=float(d_[2])),
                                        center=dict(x=float(sh[0]), y=float(sh[1]), z=float(sh[2])),
                                        projection=dict(type="orthographic")))
    return fig


def polar_fig(p: patterns.Pattern, title: str, floor: float = -40, dish_fD: float | None = None):
    e, h = p.db()
    fig = go.Figure()
    ang = {}
    for name, v, col, key in (("Piano E (φ=0°)", e, "#d62728", "E"), ("Piano H (φ=90°)", h, "#1f77b4", "H")):
        th = np.concatenate([-p.theta_deg[::-1], p.theta_deg])
        vv = np.clip(np.concatenate([v[::-1], v]), floor, 0) - floor
        fig.add_trace(go.Scatterpolar(theta=th, r=vv, mode="lines", name=name, line=dict(color=col)))
        a = angle_at_db(p.theta_deg, v, -10.0)
        ang[key] = a
        if a:                                  # the two −10 dB points of this plane
            fig.add_trace(go.Scatterpolar(theta=[a / 2, -a / 2], r=[-10 - floor] * 2, mode="markers",
                                          marker=dict(color=col, size=9, symbol="diamond"), showlegend=False,
                                          hovertemplate="−10 dB: %{theta:.1f}°<extra></extra>"))
    sub = []
    if ang.get("E") or ang.get("H"):
        sub.append(_T("−10 dB: {e} (E) / {h} (H)", e=f"{ang['E']:.1f}°" if ang.get("E") else "—",
                      h=f"{ang['H']:.1f}°" if ang.get("H") else "—"))
    if dish_fD:
        psi = reflector.half_angle_from_fD(dish_fD)
        fig.add_trace(go.Scatterpolar(theta=[psi, psi, None, -psi, -psi], r=[0, -floor, None, 0, -floor], mode="lines",
                                      line=dict(color="green", dash="dot"), name=i18n.tr("bordo parabola")))
        sub.append(_T("parabola: {a:.1f}°", a=2 * psi))
    if sub:
        title = f"{title}<br><sup>{' · '.join(sub)}</sup>"
    fig.update_layout(title=title, height=460, polar=dict(
        angularaxis=dict(rotation=90, direction="clockwise", tickmode="array",
                         tickvals=list(range(0, 360, 30))),
        # dB scale along 135° (between the 120° and 150° labels, where the lobe is weak): not on top of "90°"
        radialaxis=dict(angle=-45, tickvals=[0, 10, 20, 30, 40], ticktext=[f"{floor}", f"{floor + 10}", f"{floor + 20}",
                                                                 f"{floor + 30}", "0 dB"])))
    return fig


def _grid_mesh(X, Y, Z, C, **kw):
    """A coloured surface on a grid (lobe, illuminated dish) as a Mesh3d instead of go.Surface.

    Ivan, 2026-12-04 (1.0.3 on Windows): the 3D lobe and the illuminated dish were empty (only the colour bar and
    the legend), the meshes of the feed were fine. go.Surface goes through a different WebGL renderer than Mesh3d;
    in FeedLab's window (WebView2) it drew nothing, and the whole scene with it. Same grid, two triangles per cell,
    colour from `C` (intensity); the 3D views that always worked use only Mesh3d and lines."""
    X, Y, Z, C = (np.asarray(a, dtype=float) for a in (X, Y, Z, C))
    nr, nc = X.shape
    a = (np.arange(nr - 1)[:, None] * nc + np.arange(nc - 1)[None, :]).ravel()
    i = np.concatenate([a, a + 1])
    j = np.concatenate([a + 1, a + nc + 1])
    k = np.concatenate([a + nc, a + nc])
    return go.Mesh3d(x=X.ravel(), y=Y.ravel(), z=Z.ravel(), i=i, j=j, k=k, intensity=C.ravel(),
                     intensitymode="vertex", flatshading=False, **kw)


def lobe3d_fig(p: patterns.Pattern, floor: float = -35):
    th = np.radians(p.theta_deg)
    ph = np.radians(np.arange(0, 361, 4))
    T, PH = np.meshgrid(th, ph, indexing="ij")
    n = p.normalized()
    P = np.abs(n.E)[:, None] ** 2 * np.cos(PH) ** 2 + np.abs(n.H)[:, None] ** 2 * np.sin(PH) ** 2
    db = 10 * np.log10(P + 1e-12)
    R = np.clip(db - floor, 0, None) / -floor
    X, Y, Z = R * np.sin(T) * np.cos(PH), R * np.sin(T) * np.sin(PH), R * np.cos(T)
    fig = go.Figure(_grid_mesh(X, Y, Z, np.clip(db, floor, 0), colorscale="Turbo", cmin=floor, cmax=0,
                               colorbar=dict(title="dB"), hovertemplate="%{intensity:.1f} dB<extra></extra>",
                               lighting=dict(ambient=0.75, diffuse=0.5, specular=0.1)))
    fig.update_layout(height=560, scene=dict(aspectmode="data", xaxis_title="x (piano E)", yaxis_title="y (piano H)",
                                             zaxis_title="z (verso il riflettore)"),
                      title="Lobo di irradiazione 3D del feed (normalizzato)")
    return _far(fig, fill=LOBE_FILL_3D, any_turn=True)


def model3d_fig(geo, cut: bool):
    detailed = isinstance(geo, geometry.RectHornGeometry) or getattr(geo, "mount", None) is not None or \
        bool(geo.params.get("base_square"))
    v = None
    if detailed:                                  # real solid (OpenCascade): holes, counterbores, square base
        try:
            v, f = cad.mesh(geo, cut=cut)
        except Exception:
            _diag.log_exc("3D model (OpenCascade), simple model shown")
            v = None
    if v is None:
        v, f = cad.profile_mesh(geo, n_phi=64, cut_deg=90 if cut else 0)
    fig = go.Figure(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2],
                              color=materials.color(S.get("material", "")), flatshading=False, lighting=dict(ambient=0.45, diffuse=0.8, specular=0.6, facenormalsepsilon=0, vertexnormalsepsilon=0),
                              opacity=1.0))
    fig.update_layout(height=900, margin=dict(l=0, r=0, t=40, b=0),
                      scene=dict(aspectmode="data", xaxis_title="x mm", yaxis_title="y mm", zaxis_title="z mm",
                                 camera=dict(eye=dict(x=1.25, y=1.25, z=0.9))),
                      title=f"Modello 3D ({S.get('material', 'Ottone CuZn39Pb3')}) — z = 0 flangia d'ingresso")
    return _far(fig)


@st.cache_data(show_spinner=False, max_entries=200)
def _cnc_thumb_png(polys: tuple, color: str, selected: bool) -> bytes:
    """Small picture of the axial section (upper and lower half) for the CNC outer-profile choices (Ivan,
    2026-12-04: «small previews of the suggested options»)."""
    import io

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as _Pg
    fig, ax = plt.subplots(figsize=(2.6, 1.15), dpi=110)
    fig.subplots_adjust(0.02, 0.04, 0.98, 0.96)
    zs, rs = [], []
    for poly in polys:
        for sgn in (1, -1):
            ax.add_patch(_Pg([(z, sgn * r) for r, z in poly], closed=True, facecolor=color, edgecolor="k", lw=0.6))
        zs += [z for _, z in poly]; rs += [r for r, _ in poly]
    zl, zh, R = min(zs), max(zs), max(rs)
    pad = 0.05 * (zh - zl)
    ax.set_xlim(zl - pad, zh + pad); ax.set_ylim(-1.1 * R, 1.1 * R)
    ax.axhline(0, color="0.5", lw=0.4, ls="-.")
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(selected); sp.set_color("#d62728"); sp.set_linewidth(2)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    return buf.getvalue()


def section_fig(geo):
    if isinstance(geo, geometry.RectHornGeometry):
        return None
    from plotly.subplots import make_subplots
    fig = make_subplots(rows=1, cols=2, column_widths=[0.68, 0.32], horizontal_spacing=0.09,
                        subplot_titles=(i18n.tr("Sezione laterale"), i18n.tr("Vista dalla bocca")))
    for poly in geo.polygons:
        for s in (1, -1):
            P = np.vstack([poly, poly[:1]])
            fig.add_trace(go.Scatter(x=P[:, 1], y=s * P[:, 0], fill="toself", mode="lines",
                                     line=dict(color="black", width=1), fillcolor=materials.rgba(S.get("material", ""), 0.75),
                                     showlegend=False, hoverinfo="skip"))
    _front_view(fig, geo)
    _section_mark_traces(fig, geo)
    t = float(geo.params.get("wall", 0) or 0)
    # axes fitted to the part (same scale on z and r): the part fills 90 % of the frame
    R_all, z_lo, z_hi = _section_frame(geo)
    span = z_hi - z_lo
    pad = 0.0556 * span
    xr, yr = [z_lo - pad, z_hi + pad], [-R_all * 1.111, R_all * 1.111]
    fig.add_trace(go.Scatter(x=xr, y=[0, 0], mode="lines", line=dict(color="gray", dash="dashdot", width=1),
                             showlegend=False, hoverinfo="skip"), row=1, col=1)   # centreline, only over the section
    # height from the shape of the part: about 900 px wide for the section, 360…720 px high
    height = int(min(720, max(360, 900 * (yr[1] - yr[0]) / (xr[1] - xr[0]) + 90)))
    fig.update_xaxes(range=xr, constrain="domain", title_text="z (mm)", row=1, col=1)
    fig.update_yaxes(range=yr, scaleanchor="x", scaleratio=1, constrain="domain", title_text="r (mm)", row=1, col=1)
    fig.update_xaxes(range=[-R_all * 1.111, R_all * 1.111], constrain="domain", title_text="x (mm)", row=1, col=2)
    fig.update_yaxes(range=[-R_all * 1.111, R_all * 1.111], scaleanchor="x2", scaleratio=1, constrain="domain", title_text="y (mm)",
                     row=1, col=2)
    fig.update_layout(height=height, title=f"Sezione assiale · parete {t:.2f} mm", margin=dict(t=60, b=10, l=10, r=10),
                      hovermode="closest")
    return fig


def _section_frame(geo):
    """Outer radius (flange included) and axial extent of the drawn part."""
    R_all = max(max(float(np.max(np.abs(p_[:, 0]))) for p_ in geo.polygons), geo.outer_radius)
    z_lo = min(float(np.min(p_[:, 1])) for p_ in geo.polygons)
    z_hi = max(float(np.max(p_[:, 1])) for p_ in geo.polygons)
    return R_all, z_lo, z_hi


def _front_view(fig, geo):
    """Front view (looking into the mouth of the feed): metal face, the circles of every inner diameter
    (steps, slots, rings) and the outer rim. Right-hand subplot."""
    ph = np.linspace(0, 2 * np.pi, 145)
    col = materials.rgba(S.get("material", ""), 0.75)
    R_all = max(max(float(np.max(np.abs(p_[:, 0]))) for p_ in geo.polygons), geo.outer_radius)

    def disk(r, fill, line="black", width=1, dash=None):
        fig.add_trace(go.Scatter(x=r * np.cos(ph), y=r * np.sin(ph), mode="lines", fill="toself", fillcolor=fill,
                                 line=dict(color=line, width=width, dash=dash), hoverinfo="skip", showlegend=False),
                      row=1, col=2)

    if R_all > geo.outer_radius + 1e-6:                       # base / flange behind the horn
        disk(R_all, "rgba(128,128,128,0.15)", line="gray", dash="dot")
    disk(geo.outer_radius, col)
    if geo.kind in geometry.CORRUGATED_KINDS:                 # slots: darker rings between the walls
        p = geo.params
        a_s = max(p["Ds"], p["Di"]) / 2
        for k in range(7, -1, -1):
            r_in = a_s + p["delta"] + k * p["pitch"]
            disk(r_in + p["w"], "rgba(60,60,60,0.45)")
            disk(r_in, col)
        disk(a_s, "white")
        if p["Di"] / 2 < a_s - 1e-6:
            disk(p["Di"] / 2, "white")
    else:
        if geo.kind in geometry.CHOKE_KINDS:                  # choke rings around the horn
            p = geo.params
            t = float(p.get("wall", 0) or 0)
            r_in = p["horn_diam"] / 2 + t
            rings = []
            for _ in range(int(p.get("rings", 1) or 1)):
                rings.append((r_in, r_in + p["ring_width"]))
                r_in += p["ring_width"] + p.get("ring_wall", t)
            disk(r_in, col)
            for a, b in reversed(rings):
                disk(b, "rgba(60,60,60,0.45)")
                disk(a, col)
        r_ap = max(r for _, r in geo.profile)
        disk(r_ap, "white")
        for r in sorted({round(r, 4) for _, r in geo.profile}, reverse=True)[1:]:   # steps seen inside
            disk(r, "rgba(0,0,0,0)", line="gray")
    fig.add_shape(type="line", x0=-R_all * 1.1, x1=R_all * 1.1, y0=0, y1=0, line=dict(color="gray", dash="dashdot", width=1),
                  xref="x2", yref="y2")
    fig.add_shape(type="line", y0=-R_all * 1.1, y1=R_all * 1.1, x0=0, x1=0, line=dict(color="gray", dash="dashdot", width=1),
                  xref="x2", yref="y2")


# how the part being edited is highlighted (mouse over its field or over the part)
#   "blue": the part in bright blue, thick line · "fade": as "blue", and the rest of the feed fades out ·
#   "glow": light-blue halo with a dark-blue core
HIGHLIGHT_STYLE = os.environ.get("FEEDLAB_HL_STYLE", "marker")   # orange highlighter, chosen by Ivan (2026-12-02)
HIGHLIGHT_COLOR = os.environ.get("FEEDLAB_HL_COLOR", "#ff7f0e")


def _section_mark_traces(fig, geo):
    """Per editable dimension (section_marks) a highlight of the part it changes, hidden until the mouse
    passes over its field or over the part (it is also the hover target that shows name and value). On the
    section and, for diameters and radial sizes, on the front view."""
    ang = np.radians(35)
    style = HIGHLIGHT_STYLE

    def dense(segs):
        xs, ys = [], []
        for x0, y0, x1, y1 in segs:
            n = 16
            xs += [x0 + (x1 - x0) * i / n for i in range(n + 1)] + [None]
            ys += [y0 + (y1 - y0) * i / n for i in range(n + 1)] + [None]
        return xs, ys

    def band(k, segs, hover, col):
        xs, ys = dense(segs)
        if style == "marker":                                 # translucent highlighter over the part
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="rgba(255,127,14,0.45)", width=16),
                                     opacity=0, showlegend=False, meta={"fl": k}, name=k, **hover), row=1, col=col)
            return
        if style == "glow":
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="rgba(66,165,245,0.35)", width=16),
                                     opacity=0, showlegend=False, meta={"fl": k}, hoverinfo="skip"), row=1, col=col)
            line = dict(color="#0d47a1", width=3)
        else:
            line = dict(color=HIGHLIGHT_COLOR, width=6)
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=line, opacity=0,
                                 showlegend=False, meta={"fl": k}, name=k, **hover), row=1, col=col)

    for k, segs in section_marks.marks(geo).items():
        v = float(geo.params.get("flange_thickness" if k == "base_t" else k, 0) or 0)
        name = i18n.tr("spessore della parete") + " · wall" if k == "wall" else \
            i18n.tr("spessore della base del feed") if k == "base_t" else \
            (f"{i18n.tr(PARAM_NAMES[k])} · {k}" if k in PARAM_NAMES else k)
        val = f"{v:.2f}°" if k.endswith("_deg") else f"{v:.4f} mm"
        hover = dict(hovertemplate=f"<b>{html.escape(name)}</b><br>{val}<extra></extra>",
                     hoverlabel=dict(bgcolor="#e3f2fd", bordercolor="#1565c0", font=dict(color="#000")))
        mirror = [(z0, -r0, z1, -r1) for z0, r0, z1, r1 in segs if min(r0, r1) >= 0]
        band(k, segs + mirror, hover, 1)
        if all(abs(z1 - z0) < 1e-6 for z0, _, z1, _ in segs):   # radial: also on the front view
            fr = []
            for _, r0, _, r1 in segs[-1:]:
                if r0 < 0 < r1 or r1 < 0 < r0:
                    fr.append((min(r0, r1), 0.0, max(r0, r1), 0.0))
                else:
                    fr.append((r0 * np.cos(ang), r0 * np.sin(ang), r1 * np.cos(ang), r1 * np.sin(ang)))
            band(k, fr, hover, 2)
    fig.update_layout(meta={"fl_fade": style == "fade", "fl_color": HIGHLIGHT_COLOR})



def _wheel_js():
    """3D views (all of them): the mouse wheel scrolls the page, Ctrl + wheel (⌘ + wheel on a Mac) zooms the view
    (Ivan, 2026-12-03: scrolling the page over a 3D zoomed it into the part). The 🏠 button of the plotly toolbar
    goes back to the whole part at 90 %. One listener on the page, before plotly sees the event."""
    _components.html(r"""<script>
(function () {
  const P = window.parent, D = P.document;
  if (P.__flWheelInit) return;
  P.__flWheelInit = true;
  D.addEventListener('wheel', e => {
    const gd = e.target && e.target.closest && e.target.closest('.js-plotly-plot');
    const fl = gd && gd._fullLayout, ids = fl && fl._subplots && fl._subplots.gl3d;
    if (!ids || !ids.length) return;
    const zoom = e.ctrlKey || e.metaKey;
    if (gd._context && gd._context._scrollZoom) gd._context._scrollZoom.gl3d = zoom;
    for (const id of ids) { const sc = fl[id] && fl[id]._scene; if (sc && sc.camera) sc.camera.enableWheel = zoom; }
    if (zoom) e.preventDefault();            // zoom the view, not the browser page
    else e.stopImmediatePropagation();       // plotly never sees it: the page scrolls
  }, {capture: true, passive: false});
})();
</script>""", height=0)


def _zoom_hint(where=st):
    where.caption("Rotella: scorre la pagina · Ctrl + rotella (⌘ + rotella su Mac): zoom · trascina: ruota · "
                  "🏠 nella barra del grafico: torna al pezzo intero")

def _section_hover_js():
    """Links the dimension fields on the left with the axial section: the mouse over a field lights up its
    dimension in the drawing (orange); the mouse over the drawing lights up the field and shows the name.
    Streamlit has no hover events, so a tiny script in a 0-height component listens in the page."""
    _components.html(r"""<script>
(function () {
  const P = window.parent, D = P.document;
  if (P.__flAxialInit) return;
  P.__flAxialInit = true;
  const keyOf = box => {
    const lab = box && box.querySelector('label');
    if (!lab) return null;
    const t = lab.innerText.trim();
    let m = t.match(/·\s*([A-Za-z0-9_]+)\s*\((?:mm|°)\)\s*$/);
    if (m) return m[1];
    if (/^(Spessore parete|Wall thickness) \(mm\)$/.test(t)) return 'wall';
    return /^(Spessore base del feed|Feed base thickness) \(mm\)$/.test(t) ? 'base_t' : null;
  };
  const plot = () => {
    for (const gd of D.querySelectorAll('.js-plotly-plot'))
      if (gd.data && gd.data.some(t => t.meta && t.meta.fl)) return gd;
    return null;
  };
  const boxes = () => D.querySelectorAll('[data-testid="stNumberInput"]');
  let cur = null;
  const show = (key) => {
    if (key === cur) return;
    cur = key;
    const gd = plot();
    if (gd) {
      const amap = (gd.layout && gd.layout.meta && gd.layout.meta.fl_ann) || {};
      const on = new Set((amap[key] || []).map(String)), all = new Set([].concat(...Object.values(amap)).map(String));
      gd.querySelectorAll('.annotation').forEach(node => {
        const i = node.getAttribute('data-index');
        if (all.has(i)) node.style.opacity = on.has(i) ? 1 : 0;
      });
      const fade = !!(gd.layout && gd.layout.meta && gd.layout.meta.fl_fade);
      gd.querySelectorAll('.scatterlayer .trace').forEach(node => {
        const d = node.__data__, t = d && d[0] && d[0].trace;
        if (t && t.meta && t.meta.fl) node.style.opacity = (t.meta.fl === key) ? 1 : 0;
        else if (fade) node.style.opacity = key ? 0.25 : 1;     // the rest of the feed fades out
      });
    }
    boxes().forEach(b => {
      const on = key && keyOf(b) === key;
      const gdc = plot(), c = (gdc && gdc.layout && gdc.layout.meta && gdc.layout.meta.fl_color) || '#ff7f0e';
      b.style.outline = on ? '2px solid ' + c : '';
      b.style.outlineOffset = on ? '3px' : '';
      b.style.borderRadius = on ? '6px' : '';
    });
  };
  const hook = () => {
    const box = D.querySelector('.st-key-fl_axial_section'), app = D.querySelector('.stApp');
    const wrap = box && box.parentElement;     // the sticky panel: same background as the app (theme chosen in the app)
    const bg = app && P.getComputedStyle(app).backgroundColor;
    if (wrap && bg && !/^rgba\(.*,\s*0\)$|^transparent$/.test(bg)) wrap.style.backgroundColor = bg;
    const gd = plot();
    if (!gd || gd.__flHooked || !gd.on) return;
    gd.__flHooked = true;
    gd.on('plotly_hover', e => {
      const p = e.points && e.points[0];
      const k = p && p.data && p.data.meta && p.data.meta.fl;
      if (k) show(k);
    });
    gd.on('plotly_unhover', () => show(null));
  };
  D.addEventListener('mouseover', e => {
    hook();
    const box = e.target.closest && e.target.closest('[data-testid="stNumberInput"]');
    if (box) { const k = keyOf(box); if (k) show(k); return; }
    if (cur && !(e.target.closest && e.target.closest('.js-plotly-plot'))) show(null);
  }, true);
  new P.MutationObserver(hook).observe(D.body, {childList: true, subtree: true});
})();
</script>""", height=0)


# readable name of each feed dimension (the code next to it is the label on the section drawing)
PARAM_NAMES = {
    'A_input': "diametro della guida d'ingresso",
    'B_aperture': "diametro dell'apertura",
    'C_phasing': 'lunghezza della sezione di fase',
    'D_aperture': "diametro dell'apertura",
    'Di': "diametro d'ingresso",
    'Di_input': "diametro d'ingresso",
    'Ds': 'diametro dopo il gradino',
    'Ds_step': 'diametro dopo il gradino',
    'Dm': 'diametro del cilindro di fase',
    'Ls': 'lunghezza del gradino',
    'L1': 'lunghezza del 1° cono',
    'Lp': 'lunghezza della sezione di fase',
    'L2': 'lunghezza del 2° cono',
    'L_guide': "lunghezza della guida d'ingresso",
    'input_length': "lunghezza della guida d'ingresso",
    'las': "lunghezza della guida d'ingresso",
    'length': 'lunghezza',
    'diam': 'diametro',
    'flare_length': 'lunghezza del cono',
    'flare_half_deg': 'semi-angolo del cono',
    'cone1_half_deg': 'semi-angolo del 1° cono',
    'cone2_half_deg': 'semi-angolo del 2° cono',
    'horn_diam': 'diametro della tromba',
    'ring_width': "larghezza dell'anello (choke)",
    'ring_depth': "profondità dell'anello (choke)",
    'ring_setback': "arretramento dell'anello (choke)",
    'ring_wall': "spessore della parete dell'anello",
    'aperture_H': 'apertura sul piano H',
    'side': "lato dell'apertura quadrata",
    'side_in': "lato della guida quadrata d'ingresso",
    'aperture_E': 'apertura sul piano E',
    'axial_length': 'lunghezza della tromba',
    'pitch': 'passo radiale delle scanalature',
    'w': 'larghezza delle scanalature',
    'axi': 'passo assiale delle scanalature',
    'delta': 'labbro prima della 1ª scanalatura',
    'd1': 'profondità della scanalatura 1',
    'd2': 'profondità della scanalatura 2',
    'd3': 'profondità della scanalatura 3',
    'd4': 'profondità della scanalatura 4',
    'd5': 'profondità della scanalatura 5',
    'd6': 'profondità della scanalatura 6',
    'd7': 'profondità della scanalatura 7',
    'd8': 'profondità della scanalatura 8',
}


# ---------------------------------------------------------------- sidebar
def _set_lang():
    i18n.set_lang(S.lang)
    try:
        openems_local.save_settings(language=S.lang)
    except Exception:
        pass


@_st.dialog("ℹ️ Credits", width="large")
def _credits_dialog():
    from feedlab import credits as _cr
    _cr.render(st, header=False)


@_st.dialog(i18n.tr("ℹ️ Informazioni sui materiali"), width="large")
def _materials_dialog():
    """Table that helps choosing the feed material: conductivity, roughness, density, losses and pros / cons."""
    import html as _h
    tr = i18n.tr
    _col = {1: "#d64545", 2: "#e8833a", 3: "#e0b416", 4: "#8bc34a", 5: "#2e9e4f"}   # red (poor) … green (excellent)
    dots = lambda n: "".join(f'<i style="background:{_col[n]}"></i>' if i < n else "<i></i>" for i in range(5))
    st.markdown("Voti da 1 pallino 🔴 (scarso) a 5 pallini 🟢 (ottimo); **Prezzo**: 5 pallini = il più economico. "
                "**Perdite**: perdite ohmiche di una parete liscia rispetto al rame (1.0×); la rugosità le aumenta "
                "ancora, soprattutto sopra 24 GHz.")
    st.markdown("💡 **Per iniziare:** alluminio 6061/6082 (economico, leggero) con l'interno lucidato; per le "
                "perdite più basse ottone argentato o rame argentato; all'aperto proteggi il feed (vernice, "
                "radome o coperchio).")
    head = ["Materiale", "σ (10⁷ S/m)", "Rq (µm)", "Densità (g/cm³)", "Perdite × rame", "Lavorabilità", "Prezzo",
            "Reperibilità", "Agenti atmosferici", "Trattamenti (argentatura, doratura…)", "Pro", "Contro"]
    rows = []
    for m in sorted(materials.MATERIALS.values(), key=lambda m_: -m_.sigma):
        g = materials.GUIDE.get(m.name)
        if not g:
            continue
        sel = ' class="sel"' if m.name == S.get("material") else ""
        cells = [f"<b>{_h.escape(tr(m.name))}</b>", f"{m.sigma / 1e7:.2f}", f"{m.rq_um:g}", f"{m.density:.2f}",
                 f"{materials.loss_vs_copper(m):.1f}×"] + [f'<span class="st">{dots(v)}</span>' for v in g[:5]] + \
                [_h.escape(tr(g[5])), _h.escape(tr(g[6]))]
        rows.append(f"<tr{sel}>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    _st.html("""<style>
      .mt {max-height:60vh; overflow-y:scroll; overflow-x:auto; border:1px solid #ccc4; border-radius:6px;
           scrollbar-width:auto; scrollbar-color:#2e5c8a #dde4ec}
      .mt::-webkit-scrollbar {width:14px; height:14px}
      .mt::-webkit-scrollbar-track {background:#dde4ec; border-radius:7px}
      .mt::-webkit-scrollbar-thumb {background:#2e5c8a; border-radius:7px; border:2px solid #dde4ec}
      .mt::-webkit-scrollbar-thumb:hover {background:#1d4166}
      .hint {font-size:13px; margin:2px 0 6px; color:#2e5c8a; font-weight:600}
      .mt table {border-collapse:collapse; font-size:12px; min-width:1100px}
      .mt th {position:sticky; top:0; background:#2e5c8a; color:#fff; padding:5px 6px; text-align:left; z-index:1}
      .mt td {padding:4px 6px; border-top:1px solid #ccc5; vertical-align:top}
      .mt td:first-child {min-width:170px}
      .mt tr:nth-child(even) td {background:#8881}
      .mt tr.sel td {background:#ffe9a8 !important; color:#000}
      .mt .st {white-space:nowrap}
      .mt .st i {display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:3px;
                 background:transparent; border:1px solid #9995; box-sizing:border-box}
      .mt .st i[style] {border-color:#0002}
      .mt td:nth-child(11), .mt td:nth-child(12) {min-width:200px}
    </style><div class="hint">""" + _h.escape(tr("↕ Scorri la tabella con la barra a destra per vedere tutti i {n} materiali").replace("{n}", str(len(rows)))) + """</div><div class="mt"><table><tr>""" + "".join(f"<th>{_h.escape(tr(h))}</th>" for h in head) + "</tr>"
             + "".join(rows) + "</table></div>")
    st.caption("Conducibilità: valori tipici della lega. Rugosità: finitura di serie dei servizi CNC (Ra 1.6–3.2 µm) "
               "o di un interno lucidato; ordinando chiedi Ra ≤ 0.8 µm all'interno del feed.")


@_st.dialog(i18n.tr("🩺 Info diagnostica"), width="large")
def _diag_dialog():
    """Everything a bug report needs, ready to copy (nothing is sent automatically)."""
    _design = {"feed": S.get("feed_kind"), "f_GHz": S.get("f_ghz"), "material": S.get("material"),
               "dish_fD": round(S.dish.fD, 3) if S.get("dish") else None, "dish_D_mm": getattr(S.get("dish"), "D_mm", None)}
    txt = _diag.report(_design)
    st.markdown("Copia questo testo (icona 📋 in alto a destra nel riquadro) e incollalo nella segnalazione su GitHub "
                "o in una e-mail: aiuta a capire subito il problema. FeedLab non invia nulla da solo.")
    _st.code(txt, language=None, height=360)
    c1, c2, c3 = st.columns(3)
    c1.download_button("💾 Salva come file", txt.encode("utf-8"), file_name=f"FeedLab_{feedlab.__version__}_{'diagnostics' if i18n.get_lang() == 'en' else 'diagnostica'}.txt",
                       mime="text/plain", width="stretch")
    if c2.button("📂 Apri la cartella dei log", width="stretch"):
        try:
            openems_local.open_folder(_diag.log_dir())
        except Exception as e:
            st.caption(str(e))
    c3.link_button("🐞 Segnala un problema", _credits_mod.issue_url(S.get("feed_kind", ""), S.get("f_ghz")), width="stretch")
    st.caption(_T("File di log: {p}", p=_diag.log_path()))


# icon of the coaxial input: an SMA panel jack seen from the front (square flange, 4 holes, gold thread, PTFE, pin),
# in place of the 🔌 plug (Ivan 5/12/2026: «cambia l'icona del connettore coassiale, mettici un connettore SMA»)
_SMA_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
            '<rect x="1" y="1" width="22" height="22" rx="2.5" fill="#c9ccd1" stroke="#5f646c" stroke-width="1"/>'
            + "".join(f'<circle cx="{x}" cy="{y}" r="1.5" fill="#fff" stroke="#5f646c" stroke-width=".6"/>'
                      for x in (4.6, 19.4) for y in (4.6, 19.4))
            + '<circle cx="12" cy="12" r="7.3" fill="#e0aa22" stroke="#8a6510" stroke-width=".8"/>'
              '<circle cx="12" cy="12" r="6.1" fill="none" stroke="#b5860f" stroke-width=".7"/>'
              '<circle cx="12" cy="12" r="4.3" fill="#fbfbfb" stroke="#9a9a9a" stroke-width=".5"/>'
              '<circle cx="12" cy="12" r="1.4" fill="#e0aa22" stroke="#8a6510" stroke-width=".5"/></svg>')
SMA_ICON = "data:image/svg+xml;base64," + __import__("base64").b64encode(_SMA_SVG.encode()).decode()


def _coax_icon_css(keys):
    """The SMA icon in front of the label of the Ingresso coassiale tab (only the page's main tab bar)."""
    if "coax" not in keys:
        return
    n = keys.index("coax") + 1
    st.markdown(f"""<style>
.st-key-main_tabs [role="tablist"]:not(.st-key-main_tabs [role="tabpanel"] [role="tablist"]) > [role="tab"]:nth-of-type({n}) p::before {{
  content: ""; display: inline-block; width: 1.15em; height: 1.15em; margin-right: .4em; vertical-align: -0.22em;
  background: url("{SMA_ICON}") no-repeat center / contain;
}}
</style>""", unsafe_allow_html=True)


def _goto_wizard():
    """Shows 🧭 Procedura guidata in the browser at the next run (_goto_wizard_js)."""
    S["_goto_wizard"] = S.get("_goto_wizard_n", 0) + 1


_OTHER_F = "Altra frequenza…"
NAME_LSCX = "Il nome **LSCX** viene dalle bande IEEE: **L** (1–2 GHz: 23 cm), **S** (2–4 GHz: 13 e 9 cm), **C** (4–8 GHz: 6 cm), **X** (8–12 GHz: 3 cm)."   # Ivan 5/12/2026: «scriviamolo nelle info, bande IEEE»


def _freq_label(band, mhz):
    return f"{mhz:.1f} MHz" if band == _OTHER_F and mhz is not None else str(band)


def _freq_changed():
    """Band or free frequency changed in the sidebar. Once the procedure has given a project (a feed is chosen) its
    frequency stays locked (Ivan 5/12/2026): the change is refused, the project keeps its frequency and the sidebar
    says to start again from 🧭 Procedura guidata. Without a project the new frequency is taken and the page goes
    to the procedure."""
    lock = S.get("f_lock")
    if lock and S.get("feed_kind"):
        band, mhz = S.get("band_sel"), S.get("f_other_mhz")
        if band != lock["band"] or (band == _OTHER_F and mhz != lock["mhz"]):
            S["_freq_refused"] = {"band": band, "mhz": mhz}
            S["band_sel"] = lock["band"]
            if lock["mhz"] is not None:
                S["f_other_mhz"] = lock["mhz"]
            return
    S.pop("_freq_refused", None)
    _goto_wizard()


def _restart_wizard():
    """«Ricomincia dalla procedura guidata»: the project is dropped (feed type), the frequency asked for is taken
    and the page goes to 🧭 Procedura guidata."""
    req = S.pop("_freq_refused", None) or {}
    S.feed_kind = None
    S.pop("f_lock", None)
    S.pop("proj_loaded", None)
    if req.get("band") is not None or "band" in req:
        S["band_sel"] = req.get("band")
        if req.get("mhz") is not None:
            S["f_other_mhz"] = req["mhz"]
    _goto_wizard()


def _goto_wizard_js():
    """Selects the first main tab (🧭 Procedura guidata) in the browser after a frequency change. Streamlit keeps the
    selected tab in the page only, so a tiny script clicks it; the counter makes each request a new component."""
    n = S.pop("_goto_wizard", None)
    if not n:
        return
    S["_goto_wizard_n"] = n
    _components.html(r"""<script>
/* %d */
(function () {
  const D = window.parent.document;
  const go = (k) => {
    const t = D.querySelector('[data-testid="stMain"] [role="tab"]');
    if (t) { if (t.getAttribute('aria-selected') !== 'true') t.click(); }
    else if (k < 40) setTimeout(() => go(k + 1), 100);
  };
  go(0);
})();
</script>""" % n, height=0)


with st.sidebar:
    st.title(f"📡 FeedLab LSCX {feedlab.__version__}")
    st.subheader("Progettazione di feed per parabole a 23, 13, 9, 6 e 3 cm")
    st.caption("1,2–10,5 GHz · Software progettato da Ivan IZ0JNY")
    st.caption("LSCX = bande IEEE L, S, C, X", help=NAME_LSCX)
    _bands = list(BANDS) + [_OTHER_F]
    band = st.selectbox("Banda", _bands, index=None, placeholder="Seleziona frequenza", key="band_sel",
                        on_change=_freq_changed)
    if band is None:
        S.f_ghz = None
    elif band == "Altra frequenza…":
        # any frequency 1200-10500 MHz, also a non-standard one (Ivan: «tipo 8400 MHz»)
        S.f_ghz = st.number_input("Frequenza (MHz)", F_MIN_GHZ * 1000, F_MAX_GHZ * 1000,
                                  float(S.get("f_other_mhz") or 1296.0), 1.0, format="%.1f", key="f_other_mhz", on_change=_freq_changed,
                                  help="qualsiasi frequenza da 1200 a 10500 MHz, anche fuori dalle bande "
                                       "(es. 8400 MHz); da 10000 MHz il programma lavora come FeedLab") / 1000.0
    else:
        S.f_ghz = BANDS[band]
    if S.get("_freq_refused"):
        _rq = S["_freq_refused"]
        st.warning(_T("La frequenza del progetto è bloccata: resta {f}. Per passare a {n} riparti dalla Procedura "
                      "guidata (il feed scelto si perde).", f=_freq_label(band, S.get("f_other_mhz")),
                      n=_freq_label(_rq.get("band") or "—", _rq.get("mhz"))))
        st.button("🧭 Ricomincia dalla procedura guidata", on_click=_restart_wizard, width="stretch")
        st.button("Tieni questa frequenza", on_click=lambda: S.pop("_freq_refused", None), width="stretch")
    # the frequency of a project (feed chosen) is locked; without a feed it can change freely
    if S.get("feed_kind") and S.f_ghz:
        S["f_lock"] = {"band": band, "mhz": S.get("f_other_mhz") if band == _OTHER_F else None}
    else:
        S.pop("f_lock", None)
    _X = is_x_band(S.f_ghz)       # 3 cm: FeedLab mode (Ivan 5/12/2026), only for that band
    if S.get("feed_kind") and S.f_ghz and S.feed_kind not in geometry.feed_types(S.f_ghz):
        S.feed_kind = None                           # FeedLab's feeds only on 3 cm, the LSC ones only on 23-6 cm
    if _X:
        if S.get("x_out") not in X_OUTPUTS:
            S["x_out"] = "WR-90"
        st.radio("Uscita del feed", list(X_OUTPUTS), key="x_out", horizontal=True,
                 format_func=lambda k: X_OUTPUTS[k],
                 help="a 10 GHz il programma lavora come FeedLab 1.1.0: il feed esce in guida WR-90 o WR-75, con "
                      "piastrina λ/4 di adattamento, montaggio e file per la CNC")
    _of = S.get("overrides_f")
    if S.f_ghz and _of and abs(S.f_ghz - _of) > 0.005 * _of:
        # another band: the dimensions of the old one (an opened project, the user's edits) never stay with the new
        # frequency — the feed is designed again for it, and the sidebar says so (Ivan: never a mixed state)
        _had = any((S.get("overrides") or {}).values()) or S.get("proj_loaded") or S.get("wall") or S.get("base_t")
        S["overrides"] = {}
        S["wall"], S["base_t"] = None, None
        _pre = tuple(f"{p_}_{k_}_" for p_ in ("in", "lab") for k_ in {**geometry.FEED_TYPES, **geometry.FEED_TYPES_X})   # dimension fields
        for _k in [k_ for k_ in list(S.keys()) if str(k_).startswith(_pre)] + \
                ["wall_in", "base_t_in", "pdf", "step", "stl"]:
            S.pop(_k, None)
        # the λ/4 plate and the mounting follow the feed of the new band: the circular-guide Ø, corner radius and
        # hole sizes of the old band must not survive (two quick band changes left the 76/122 GHz Ø at 24 GHz →
        # "below cutoff", Ivan 2026-12-03)
        for _k in ("plate_rf", "plate_rf_src", "plate_w_dcirc", "plate_w_dcirc_src", "plate_w_rr", "mount_cfg",
                   "plate_pdf", "plate_step"):
            S.pop(_k, None)
        if _had:
            S["band_reset"] = {"from": _of, "to": S.f_ghz, "proj": (S.get("proj_loaded") or {}).get("name")}
        elif S.get("band_reset"):            # a later change: the notice names the band shown now, never an old one
            S["band_reset"] = {**S["band_reset"], "to": S.f_ghz}
            if abs(S["band_reset"]["from"] - S.f_ghz) <= 0.005 * S.f_ghz:   # back where the edits were made
                S.pop("band_reset", None)
        S.pop("proj_loaded", None)
    if S.f_ghz:
        S["overrides_f"] = S.f_ghz
    if S.f_ghz:
        st.metric("λ", f"{wavelength_mm(S.f_ghz) / 10:.0f} cm")
    if S.dish:
        d = S.dish
        st.markdown(f"**Parabola:** {'offset' if d.kind == 'offset' else i18n.tr('primo fuoco')} · D {d.D_mm / 10:.0f} cm · "
                    f"f/D{' eq.' if d.kind == 'offset' else ''} {d.fD:.3f} · apertura {d.opening_deg:.1f}°")
    if S.feed_kind:
        st.markdown(f"**Feed:** {geometry.feed_name(S.feed_kind)}")
    if S.get("proj_loaded"):                         # where the dimensions come from, always visible
        st.info(_T("📂 Quote dal progetto aperto ({name}, {f:g} GHz). Cambiando banda il feed viene riprogettato "
                   "per la nuova frequenza.", name=S["proj_loaded"]["name"], f=S["proj_loaded"]["f"]))
    elif S.get("band_reset"):
        _br = S["band_reset"]
        st.warning(_T("Banda cambiata da {a:g} a {b:g} GHz: progetto scaricato, quote ricalcolate per {b:g} GHz.",
                      a=_br["from"], b=_br["to"]) if _br.get("proj") else
                   _T("Banda cambiata da {a:g} a {b:g} GHz: quote ricalcolate per {b:g} GHz (le modifiche fatte a "
                      "{a:g} GHz non valgono più).", a=_br["from"], b=_br["to"]))
    if st.button("ℹ️ Informazioni sui materiali", key="mat_info_btn", width="stretch",
                 help="tabella per scegliere il materiale: conducibilità, rugosità, peso, lavorabilità, prezzo, "
                      "reperibilità, resistenza agli agenti atmosferici, pro e contro"):
        _materials_dialog()
    mats = sorted(materials.MATERIALS, key=lambda m_: i18n.tr(m_).lower())   # alphabetical in the chosen language
    S.material = st.selectbox("Materiale del feed", mats, index=None, placeholder="Seleziona materiale",
                              key="material_sel", help="conducibilità e rugosità → perdite ohmiche e rumore del feed")
    if S.material:
        m_ = materials.MATERIALS[S.material]
        st.caption(f"σ = {m_.sigma / 1e7:.2f}·10⁷ S/m" +
                   (f" · δ = {materials.skin_depth_um(m_.sigma, S.f_ghz):.3f} µm" if S.f_ghz else "") + f" · {m_.notes}")
    geometry.COLLAR["diam"] = None                   # LNB collar option removed from the interface (0.4.9)
    geometry.MOUNT.clear()                           # nothing of a previous design's drilling may survive
    geometry.MOUNT.update({"wg": None, "system": "metric", "pol": "V", "plate_screw": None, "plate_t": None},
                          **(S.get("mount_cfg") or {}))
    # FeedLab LSCX: coaxial probe input, chosen in the «Ingresso coassiale» tab (connector N/SMA, 1 or 2 probes)
    if S.get("coax_flange") == "custom":
        from feedlab.probe import CUSTOM_KEYS as _ck
        S["coax_custom"] = {k: S[f"coax_cu_{k}"] for k in _ck
                            if S.get(f"coax_cu_{k}") is not None} or S.get("coax_custom")
    else:
        S["coax_custom"] = None
    # feed struts and isolation between the two probes, for the G/T (feedlab.rxchain), set in the same tab
    if all(S.get(f"rxc_{k}") is not None for k in ("struts_n", "strut_w_mm", "strut_mat", "iso_db")):
        S["rx_chain"] = {k: S[f"rxc_{k}"] for k in ("struts_n", "strut_w_mm", "strut_mat", "iso_db")}
    geometry.COAX.update(connector=S.get("coax_con") or "auto", ports=int(S.get("coax_ports") or 1),
                         flange=S.get("coax_flange"), custom=S.get("coax_custom"), fix=S.get("coax_fix") or "tap",
                         seat=S.get("coax_seat") or "shim")
    # base of the feed: round disc or square like the waveguide flange (WR-90, WR-75, WR-42… have square flanges)
    from feedlab import flanges as _fl
    from feedlab.waveguide import suggest_rect_wg as _sug
    # rectangular waveguide the feed is screwed to (through the λ/4 plate): the usual ones for the band
    # (10 GHz WR-90 or WR-75, 24 GHz WR-42, 47 GHz WR-22 or WR-19 …). It drives the matching plate, the flange
    # drilling and the square base.
    # FeedLab LSCX: coaxial output only on 23-6 cm (Ivan), also on the free frequencies up to 9.5 GHz where WR-90/WR-112
    # exist; on 3 cm the WR-90 or WR-75 chosen above (FeedLab 1.1.0 mode)
    _wgs = [S["x_out"]] if _X and S.get("x_out") in X_OUTPUTS else []
    _wr = _wgs[0] if _wgs else None                  # chosen with «Uscita del feed» (3 cm only)
    S["wr_wg"] = _wr
    _mc = S.get("mount_cfg") or {}
    if _wr and _mc.get("wg") and _mc["wg"] != _wr:   # holes drilled for the guide chosen here
        S["mount_cfg"] = {**_mc, "wg": _wr}
        geometry.MOUNT.update(S["mount_cfg"])
    _bwg = None
    _fl_wr = _fl.FLANGES.get(_wr) if _wr else None
    if _fl_wr is not None and S.get("feed_kind") in geometry.RECT_KINDS:
        _shape = "round"                              # unused: the horn's base is the guide's own flange
        st.caption(_T("Tromba rettangolare: la base è la flangia {name} della {wg}", name=_fl_wr.name, wg=_wr)
                   if S.get("feed_kind") == "rect_horn" else
                   _T("Tromba diagonale: la base è la flangia {name} della {wg} ruotata di 45°, con transizione a "
                      "gradino verso la guida quadrata", name=_fl_wr.name, wg=_wr))
    elif _fl_wr is not None and _fl_wr.shape == "square":
        if S.get("base_shape_band") != S.f_ghz:       # new band: square like the flange (10, 24 GHz); round from 47 GHz
            S["base_shape"] = "square"
            S["base_shape_band"] = S.f_ghz
        _shape = st.radio("Base del feed", ["round", "square"], horizontal=True, key="base_shape",
                          format_func=lambda x: {"round": "Circolare", "square": "Quadrata"}[x],
                          help="quadrata: lato uguale alla flangia quadrata della guida rettangolare che si avvita "
                               "(WR-90 41.40 mm, WR-75 38.30 mm, WR-42 22.41 mm)")
        if _shape == "square":
            _bwg = _wr
            st.caption(_T("Base quadrata {a:.2f} × {a:.2f} mm come la flangia {wg}", a=_fl_wr.A, wg=_wr) +
                       (" " + i18n.tr("(più larga se fori e lamature non ci stanno)") if (S.get("mount_cfg") or {}).get("wg") else ""))
    else:
        _shape = "round"
        if _fl_wr is not None:
            st.caption(_T("Flangia {wg} rotonda ({name}): base del feed circolare", wg=_wr, name=_fl_wr.name))
    _bt = S.get("base_t")                            # set in the Feed design tab (spessore della base)
    geometry.BASE.update({"shape": _shape, "wg": _bwg, "thickness": _bt})
    if not _X:                                       # FeedLab LSCX: no CNC outer profile (sheet and tubes) on 23-6 cm
        S["outer_mode"], S["outer_fillet"] = "wall", 0.0
    geometry.OUTER_PROFILE.update(mode=S.get("outer_mode", "wall"),          # 3 cm: options in the Feed design tab
                                  fillet=float(S.get("outer_fillet") or 0.0))
    _outer = (S.get("outer_mode", "wall"), S.get("outer_fillet"))
    if S.get("base_prev") != (_shape, _bwg, _bt, _outer):                      # stale drawings/models
        S["base_prev"] = (_shape, _bwg, _bt, _outer)
        for k in ("pdf", "step", "stl"):
            S.pop(k, None)
    st.divider()
    if os.environ.get("FEEDLAB_DESKTOP") == "browser":
        if st.button("⏻ Chiudi FeedLab", help="ferma il programma (le simulazioni openEMS in corso continuano)"):
            st.write("FeedLab chiuso: puoi chiudere questa scheda del browser.")
            os._exit(0)
    st.caption(f"Versione {feedlab.__version__}{' BETA TEST' if _bst['beta'] else ''} · © Ivan De Cesaris IZ0JNY")
    st.selectbox("Lingua / Language", list(i18n.LANGS), key="lang", format_func=lambda k: i18n.LANGS[k],
                 on_change=_set_lang)       # chosen in the installer; here for the portable version
    if st.button("ℹ️ Credits", key="credits_btn", help="Autore, versione e tutte le fonti"):
        _credits_dialog()
    if st.button("🔄 Controlla aggiornamenti", key="upd_btn", help="chiede a GitHub se c'è una versione più nuova"):
        from feedlab import updates as _updates
        _u = _updates.check(feedlab.__version__, i18n.get_lang())
        if _u:
            st.markdown(_T("**FeedLab {new}** è disponibile (stai usando la {cur}).", new=_u["version"],
                           cur=feedlab.__version__))
            st.link_button("⬇️ Scarica la nuova versione", _u["url"])
        elif _updates.LAST_ERROR:
            st.warning(_T("Impossibile contattare GitHub ({e}). Controlla la connessione o scarica da {url}",
                          e=_updates.LAST_ERROR, url=_updates.RELEASES_URL))
        else:
            st.success("Hai già l'ultima versione.")
    _mdir = Path(feedlab.__file__).resolve().parent.parent / "docs" / "manual"
    _man = _mdir / i18n.MANUALS.get(i18n.get_lang(), i18n.MANUALS["en"])
    if not _man.exists():
        _man = _mdir / i18n.MANUALS["en"]
    if _man.exists():
        st.download_button("📖 Manuale", _man.read_bytes(), file_name=_man.name, mime="application/pdf",
                           help="manuale d'uso in PDF nella lingua scelta")
    st.link_button("🐞 Segnala un problema", _credits_mod.issue_url(S.get("feed_kind", ""), S.get("f_ghz")),
                   help="apre la pagina GitHub delle segnalazioni (issue) con versione e progetto già compilati")
    if st.button("🩺 Info diagnostica", key="diag_btn",
                 help="versione, sistema, pacchetti, openEMS e ultimi errori: da copiare in una segnalazione"):
        _diag_dialog()
    st.caption("openEMS (opzionale): " + ("✅ pronto" if (S.get("oems_env") or {}).get("py") else
                                         "vedi scheda Full-wave openEMS"))

# whoever plays with the settings is invited, every few changes, to validate the design with openEMS
if not _missing():
    _sig = repr((S.feed_kind, S.f_ghz, S.dish, S.material, S.get("overrides", {}).get(S.feed_kind),
                 S.get("ill_taper"), S.get("ill_mode"), S.get("fd_design"), S.get("wall"), S.get("base_t"),
                 S.get("base_shape"), S.get("wr_wg"), S.get("mount_cfg")))
    if S.get("tweak_sig") not in (None, _sig):
        S["tweaks"] = S.get("tweaks", 0) + 1
        if S["tweaks"] % 5 == 0:
            _st.toast(i18n.tr("Hai cambiato parecchie impostazioni: è il momento di una validazione con openEMS. Lancia una simulazione full-wave nella scheda 🖥️ Full-wave openEMS: è più lenta ma più precisa del simulatore veloce, valida i dati e verifica che i due risultati convergano."), icon="🖥️", duration=12)
    S["tweak_sig"] = _sig

# Barra dei tab su più righe: tutti i tab visibili senza scroll orizzontale.
# Niente rettangolo grigio intorno alla pagina: è il contorno di focus del contenitore scorrevole di Streamlit
# (anello disegnato da stMain::before, stMain ha tabindex=0) che compare dopo un clic seguito da un tasto (PagGiù, frecce, spazio).
_st.markdown("""<style>
[data-testid="stTabs"] [role="tablist"] {flex-wrap:wrap !important; overflow:visible !important; row-gap:2px}
[data-testid="stTabs"] [role="tablist"] ~ button {display:none}
div[data-baseweb="tab-highlight"] {display:none}
button[data-baseweb="tab"][aria-selected="true"] {box-shadow:inset 0 -3px 0 currentColor}
[data-testid="stMain"]:focus, [data-testid="stMain"]:focus-visible,
[data-testid="stSidebarContent"]:focus, [data-testid="stSidebarContent"]:focus-visible {outline:none !important}
[data-testid="stMain"]::before, [data-testid="stMain"]::after,
[data-testid="stSidebarContent"]::before, [data-testid="stSidebarContent"]::after {box-shadow:none !important}
[data-testid="stMain"] [data-testid="stExpander"] summary p {font-weight:700; text-decoration:underline;
  text-underline-offset:3px; font-size:1.02rem}
[data-testid="stMain"] [data-testid="stExpander"] details {border:1.5px solid rgba(128,128,128,.75) !important}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    _wheel_js()

# 3 cm with a WR output (FeedLab mode, Ivan 5/12/2026): FeedLab's mounting and λ/4 plate tabs in place of the coaxial one
_X_WR = _X and S.get("x_out") in X_OUTPUTS         # 3 cm: always a WR guide + λ/4 plate (FeedLab 1.1.0)
_TAB_LIST = [("wizard", "🧭 Procedura guidata"), ("design", "📐 Progetto feed"), ("lab", "🎛️ Laboratorio"),
             ("sim", "📈 Simulazione & S11"), ("lobe", "🌐 Lobo 3D"), ("model", "🧊 Modello 3D"),
             *([("mount", "🔩 Montaggio feed + piastrina"), ("plate", "🔲 Piastrina WR")] if _X_WR else
               [("coax", "Ingresso coassiale")]),         # its icon is an SMA connector, drawn by _coax_icon_css
             ("drawing", "📄 Disegno & STEP"), ("openems", "🖥️ Full-wave openEMS"), ("output", "📦 Output di progetto"),
             ("measure", "🧪 Misure vs simulazione"), *([] if _X else [("septum", "🌀 Feed septum")]),
             ("credits", "ℹ️ Credits")]                # 3 cm: the tabs of FeedLab 1.1.0 (no septum there)
TABS = dict(zip([k for k, _ in _TAB_LIST], st.tabs([lab for _, lab in _TAB_LIST], key="main_tabs")))
_goto_wizard_js()
_coax_icon_css([k for k, _ in _TAB_LIST])


def _tab(key):
    """The tab of that key, or a hidden placeholder for a tab the band does not show (its body raises _Skip)."""
    return TABS.get(key) or st.empty()


def _project_snapshot():
    """Plain copy of what the project file needs (the build runs in a background thread)."""
    keys = ["f_ghz", "dish", "feed_kind", "material", "overrides", "wall", "base_t", "base_shape", "wr_wg", "mount_cfg",
            "mount_ui", "plate_rf", "fd_design", "ill_mode", "ill_taper", "ill_goal", "outer_mode", "outer_fillet",
            "lab_scenario", "measurements", "coax_con", "coax_ports", "coax_flange", "coax_custom", "coax_fix", "coax_seat", "rx_chain", "x_out"]
    return {k: S.get(k) for k in keys}


def _autosave_project():
    """Keep the open design as a project file for EMELab (it reads it: 📥 Prendi da FeedLab), without slowing
    the interface: rebuilt in the background only when the inputs change."""
    if _missing():
        return
    snap = _project_snapshot()
    key = repr({k: v for k, v in snap.items()})
    if S.get("_proj_auto_key") == key:
        return
    S["_proj_auto_key"] = key
    import threading
    from feedlab import project as _project
    try:
        geo = current_geometry()
        fdd = _fd_design()
    except Exception:
        return

    def work():
        try:
            _project.save_auto(_project.build(snap, geo, fdd, with_sweep=False))
        except Exception:
            _diag.log_exc("autosave of the project")
    threading.Thread(target=work, daemon=True).start()


_autosave_project()


def _seed_dish_widgets(d: dict, f: float):
    """Put the opened project's dish in the wizard fields of its band (the fields would rebuild the dish otherwise)."""
    if not d or not d.get("D_mm"):
        return
    bt = f"{f:g}"
    for k in [k for k in list(S.keys()) if str(k).startswith("dish_")]:     # nothing of the previous dish survives
        del S[k]
    D, fD = float(d["D_mm"]), float(d.get("fD") or 0.4)
    if d.get("kind") == "offset":
        S["dish_kind"] = "Offset"
        S["dish_off_mode"] = "Diametro + f/D (come nei datasheet)"
        S[f"dish_D_offcm_{bt}"] = round(D / 10.0, 1)
        fmm = d.get("f_mm") or fD * D
        S[f"dish_fD_off_{bt}"] = round(float(fmm) / D, 3)
    else:
        S["dish_kind"], S["dish_known"] = "Primo fuoco", "f/D"
        S[f"dish_Dcm_{bt}"], S[f"dish_fD_{bt}"] = round(D / 10.0, 1), round(fD, 3)
    S["dish_surface"] = d.get("surface") or "solid"
    for name in ("mesh", "wire", "rms"):
        v = d.get(f"{name}_mm")
        if v is not None:
            S[f"dish_{name}_{bt}"] = float(v)
    mk, md = d.get("mesh_kind") or "square", d.get("mesh_dims") or {}
    S["dish_mesh_kind"] = mk
    keys = {"square": {"A": "mesh", "d": "wire"}, "hex": {"A": "mk_hex_A", "d": "mk_hex_d"},
            "expanded": {"A": "mk_exp_A", "B": "mk_exp_B", "d": "mk_exp_d"},
            "perforated": {"A": "mk_perf_A", "B": "mk_perf_B", "t": "mk_perf_t"}}.get(mk, {})
    for letter, name in keys.items():
        if md.get(letter) is not None:
            S[f"dish_{name}_{bt}"] = float(md[letter])
    if d.get("block_mm") is not None:
        S[f"dish_blk_{bt}"] = float(d["block_mm"])


def _apply_project(p: dict):
    """Open a project file: restore dish, band, feed, dimensions, material, illumination and mounting."""
    from feedlab import project as _project
    _project.apply(S, p)             # clean session first; also maps a feed type no longer in the list to its base type
    i = p["inputs"]
    f = float(i["f_ghz"])
    lab = next((k for k, v in BANDS.items() if abs(v - f) < 1e-6), None)
    S["band_sel"] = lab or "Altra frequenza…"
    if lab is None:
        S["f_other_mhz"] = round(f * 1000.0, 3)
    S["overrides_f"] = f                 # the project's dimensions belong to its frequency (see the band change)
    S["proj_loaded"] = {"name": i.get("feed_name") or i["feed_kind"], "f": f}
    S.pop("band_reset", None)
    S["material_sel"] = i.get("material") or DEFAULT_MATERIAL
    if is_x_band(f):                     # 3 cm: its output (WR-90 / WR-75)
        S["x_out"] = i["wr_wg"] if i.get("wr_wg") in X_OUTPUTS else "WR-90"
    if i.get("base_shape"):
        S["base_shape"] = i["base_shape"]
        S["base_shape_band"] = f
    _seed_dish_widgets(i.get("dish") or {}, f)
    from feedlab import app_measure as _am
    _am.restore_widgets(S)
    S["cands"] = None

def _dish_from_points(D, _dd, _bt):
    """Prime-focus dish from depths measured at several radii (least-squares parabola, wizard.fit_parabola)."""
    st.caption("Appoggia un'asta dritta sul bordo, attraverso il centro, e misura la profondità della superficie a "
               "varie distanze dal centro (anche su due o tre diametri diversi). FeedLab trova la parabola che passa "
               "meglio per i punti: focale, f/D e quanto la superficie si scosta.")
    key = f"dish_ptscm_{_bt}"                   # radius and depth in cm (Ivan, 2026-12-05), the fit works in mm
    if key not in S:                             # an example from the typical dish of the band, to overwrite
        f0 = _dd["fD"] * D
        import pandas as _pd
        S[key] = _pd.DataFrame([{"r": round(D / 20 * k, 1), "h": round((D / 2) ** 2 / (4 * f0) * (1 - k * k) / 10, 2)}
                                for k in (0.0, 0.25, 0.5, 0.75, 0.95)])
    rows = st.data_editor(S[key], num_rows="dynamic", key=f"{key}_ed", width="stretch",
                          column_config={"r": st.column_config.NumberColumn(i18n.tr("Dal centro (cm)"), width="small",
                                                                            min_value=0.0, format="%.1f"),
                                         "h": st.column_config.NumberColumn(i18n.tr("Profondità (cm)"), width="small",
                                                                            min_value=0.0, format="%.2f")})
    pts = [(10.0 * r_["r"], 10.0 * r_["h"]) for r_ in rows.to_dict("records")
           if all(isinstance(r_.get(k_), (int, float)) and math.isfinite(r_[k_]) for k_ in ("r", "h"))]
    try:
        fit = wizard.fit_parabola(pts)
    except ValueError as e:
        st.warning(i18n.tr(str(e)))
        return None
    d = wizard.dish_from_prime(D, fit["f_mm"] / D)
    d.note = _T("parabola misurata a punti: {n} punti, f = {f:.1f} cm", n=fit["n"], f=fit["f_mm"] / 10)
    lam = wavelength_mm(S.f_ghz) if S.f_ghz else None
    st.success(_T("Focale {f:.1f} cm · f/D {fd:.3f} · profondità al centro {c:.2f} cm · scarto dei punti dalla "
                  "parabola {r:.1f} mm RMS", f=fit["f_mm"] / 10, fd=fit["f_mm"] / D, c=fit["depth_centre_mm"] / 10, r=fit["rms_mm"])
               + (f" (λ/{lam / fit['rms_mm']:.0f})" if lam and fit["rms_mm"] > 0.05 else ""))
    if fit["n"] >= 5 and fit["rms_mm"] >= 0.05:
        st.caption(_T("Lo scarto dei punti (misura compresa) è una stima per eccesso della precisione della superficie: "
                      "se non conosci l'RMS puoi usarlo qui sotto ({r:.1f} mm).", r=fit["rms_mm"]))
    return d


_MESH_KIND_NAMES = {"square": "Rete quadrata saldata", "hex": "Rete esagonale (a torsione)",
                    "expanded": "Rete stirata (romboidale)", "perforated": "Lamiera forata (fori tondi)"}


def _mesh_inputs(_dn, _dd):
    """Kind of mesh, its dimensions A, B, d (the letters of the 3D sketch) and the square grid Otoshi's formula
    gets (Ivan, 5/12/2026: a small 3D of a few meshes, «così capiscono quali dimensioni devono cambiare»)."""
    kind = st.selectbox("Tipo di rete", list(_MESH_KIND_NAMES), key="dish_mesh_kind",
                        format_func=lambda k: i18n.tr(_MESH_KIND_NAMES[k]))
    m, w = _dd["mesh_mm"], _dd["wire_mm"]
    B = None
    c1, c2, c3 = (st.columns(3) if kind == "expanded" else [*st.columns(2), None])
    if kind == "square":        # the keys of the square mesh are the ones of the fields before 0.2.x (projects)
        with c1:
            A = _dn("A · passo della maglia (mm)", 0.5, 50.0, m, 0.05, name="mesh",
                    help="da centro filo a centro filo: è la misura nominale della rete (1/2\" = 12,7 mm, "
                         "1/4\" = 6,35 mm). Il foro libero è A − d")
        with c2:
            d = _dn("d · Ø filo (mm)", 0.1, 5.0, w, 0.05, name="wire")
    elif kind == "hex":
        with c1:
            A = _dn("A · larghezza dell'esagono tra i lati (mm)", 1.0, 60.0, m, 0.1, name="mk_hex_A")
        with c2:
            d = _dn("d · Ø filo (mm)", 0.1, 5.0, w, 0.05, name="mk_hex_d")
    elif kind == "expanded":
        with c1:
            A = _dn("A · diagonale lunga del rombo (mm)", 1.0, 100.0, round(2 * m, 1), 0.1, name="mk_exp_A")
        with c2:
            B = _dn("B · diagonale corta del rombo (mm)", 0.5, 60.0, m, 0.1, name="mk_exp_B")
        with c3:
            d = _dn("d · larghezza della lamella (mm)", 0.2, 10.0, round(1.5 * w, 2), 0.05, name="mk_exp_d")
    else:
        with c1:
            A = _dn("A · passo dei fori, da centro a centro (mm)", 1.0, 50.0, round(0.6 * m, 1), 0.1, name="mk_perf_A")
        with c2:
            B = _dn("B · Ø foro (mm)", 0.5, 45.0, round(0.42 * m, 1), 0.1, name="mk_perf_B")
        d = None
        if B >= A:
            st.warning(i18n.tr("Il foro B deve essere più piccolo del passo A."))
            B = 0.9 * A
    t = None
    if kind == "perforated":
        t = _dn("t · spessore della lamiera (mm)", 0.1, 10.0, 1.0, 0.1, name="mk_perf_t",
                help="lo spessore conta: ogni foro è una piccola guida d'onda sotto il taglio, che attenua 32 dB "
                     "per ogni diametro di lunghezza (Otoshi 1972)")
    g, wd = reflector.mesh_equivalent(kind, A, B, d, t)
    with st.container(border=True):
        st.plotly_chart(_mesh3d.figure(kind, A, B, d, height=280, t=t), width="stretch",
                        config={"displaylogo": False}, key=f"mesh3d_{kind}")
        if kind == "square":
            st.caption(_T("Le lettere sono quelle dei campi. Foro libero A − d = {o:.2f} mm. Perdita e fuga con la "
                          "formula di Otoshi (rete quadrata).", o=A - d))
        elif kind == "perforated":
            T23 = reflector.perforated_transmission_db(A, B, t, wavelength_mm(S.f_ghz or 1.296))
            st.caption(_T("Le lettere sono quelle dei campi. Perdita e fuga con la formula di Otoshi per la lamiera "
                          "forata (IEEE MTT 1972): qui {T:.1f} dB di attenuazione attraverso la lamiera.", T=T23))
            if T23 < 20:
                st.warning(i18n.tr("Sotto 20 dB di attenuazione la formula della lamiera forata non è più affidabile "
                                   "(Otoshi l'ha verificata oltre 20 dB): fori troppo grandi per questa banda."))
        else:
            st.caption(_T("Le lettere sono quelle dei campi. Per questa rete non c'è una formula pubblicata: si usa la "
                          "formula di Otoshi su una rete quadrata equivalente, passo {g:.2f} mm e filo {w:.2f} mm, "
                          "scelta per eccesso (la fuga vera è uguale o minore).", g=g, w=wd))
    dims = {"A": float(A), **({"B": float(B)} if B is not None else {}), **({"d": float(d)} if d is not None else {}),
            **({"t": float(t)} if t is not None else {})}
    return kind, dims, g, wd


# ---------------------------------------------------------------- 1 wizard
with _tab("wizard"):
    st.header("Scegli il feed migliore per la tua parabola")
    c1, c2, c3 = st.columns(3)
    with c1:
        # FeedLab LSCX (Ivan): no catalogue, the user describes the dish; values not given start from typical ones
        _dd = wizard.dish_defaults(S.f_ghz)
        _bt = f"{S.f_ghz:g}" if S.f_ghz else "0"   # dish fields are per band: a band change starts from that band's typical dish

        def _dn(label, lo, hi, default, step=None, name="", cm=False, **kw):
            """Dish number field with a per-band key; its default goes through the session state, so an opened
            project can put its own dish in the field (see _apply_project). cm=True: the field shows centimetres
            (lo, hi, default in mm), the value returned is in mm (Ivan, 2026-12-05: dishes here are big)."""
            if not cm:
                key = f"dish_{name}_{_bt}"
                if key not in S:
                    S[key] = float(default)
                return st.number_input(label, float(lo), float(hi), step=step, key=key, **kw)
            key = f"dish_{name}cm_{_bt}"
            if key not in S:
                S[key] = round(float(default) / 10.0, 1)
            return 10.0 * st.number_input(label, float(lo) / 10.0, float(hi) / 10.0, step=step or 1.0, format="%.1f",
                                          key=key, **kw)

        dish = None
        dk = st.radio("Tipo di parabola", ["Primo fuoco", "Offset"], horizontal=True, key="dish_kind",
                      help="Su 23, 13 e 9 cm quasi tutte le parabole EME sono a primo fuoco; le offset si usano "
                           "soprattutto a 6 cm")
        if dk == "Offset":
            mode = st.radio("Dati disponibili", ["Diametro + f/D (come nei datasheet)", "Misure del riflettore (assi + profondità)",
                                                 "Diametro + focale", "Diametro + angolo di illuminazione"],
                            key="dish_off_mode")
            if mode.startswith("Diametro + f/D"):
                D = _dn("Diametro / larghezza (cm)", 100.0, 12000.0, _dd["D_offset"], name="D_off", cm=True)
                fdo = _dn("f/D offset (f / larghezza)", 0.3, 2.0, wizard.OFFSET_FD_DEFAULT, 0.01, name="fD_off",
                          help="convenzione dei costruttori di parabole offset (f diviso la larghezza)")
                dish = wizard.dish_from_offset_fD(D, fdo * D, 0.0)
            elif mode.endswith("illuminazione"):
                D = _dn("Diametro proiettato (cm)", 100.0, 12000.0, _dd["D_offset"], name="D_off", cm=True)
                ang = _dn("Angolo di illuminazione richiesto (° totali)", 20.0, 170.0, 70.0, 0.5, name="ang")
                dish = wizard.Dish("offset", D, reflector.fD_from_half_angle(ang / 2), None,
                                   note="parabola custom definita dall'angolo di illuminazione")
            elif mode.startswith("Misure"):
                la = _dn("Asse lungo (cm)", 100.0, 13000.0, round(_dd["D_offset"] * 1.07), name="la", cm=True)
                sa = _dn("Asse corto (cm)", 100.0, 12000.0, _dd["D_offset"], name="sa", cm=True)
                dp = _dn("Profondità massima (cm)", 1.0, 3000.0, round(_dd["D_offset"] * 0.083, 1), 0.1, name="dp_off", cm=True)
                dish = wizard.dish_from_offset_tv(la, sa, dp)
            else:
                D = _dn("Diametro proiettato (cm)", 100.0, 12000.0, _dd["D_offset"], name="D_off", cm=True)
                f = _dn("Focale del paraboloide madre (cm)", 50.0, 24000.0, round(0.65 * _dd["D_offset"]), name="f_off", cm=True)
                h = _dn("Distanza asse → bordo inferiore (cm)", 0.0, 6000.0, 0.0, name="h_off", cm=True)
                dish = wizard.dish_from_offset_fD(D, f, h)
        else:
            D = _dn("Diametro (cm)", 100.0, 20000.0, _dd["D_prime"], name="D", cm=True)
            mode = st.radio("Conosco", ["f/D", "Focale", "Profondità al centro", "Punti misurati"], horizontal=True,
                            key="dish_known")
            if mode == "f/D":
                fD = _dn("f/D", 0.2, 2.0, _dd["fD"], 0.01, name="fD")
                dish = wizard.dish_from_prime(D, fD)
            elif mode == "Focale":
                fl = _dn("Focale (cm)", 20.0, 40000.0, round(_dd["fD"] * D), name="fl", cm=True)
                dish = wizard.dish_from_prime(D, fl / D)
            elif mode == "Punti misurati":
                dish = _dish_from_points(D, _dd, _bt)
            else:
                dp = _dn("Profondità (cm)", 1.0, 5000.0, round(D / (16 * _dd["fD"]), 1), 0.1, name="dp", cm=True)
                dish = wizard.dish_from_prime(D, depth=dp)
        _surf = st.radio("Superficie", ["solid", "mesh"], horizontal=True, key="dish_surface",
                         format_func=lambda k: {"solid": i18n.tr("Piena"), "mesh": i18n.tr("A rete")}[k])
        _mkind, _mdims, _mesh, _wire = "square", None, None, None
        if _surf == "mesh":
            _mkind, _mdims, _mesh, _wire = _mesh_inputs(_dn, _dd)
        _rms = _dn("Precisione superficie RMS (mm)", 0.0, 20.0, _dd["rms_mm"], 0.1, name="rms",
                   help="scarto quadratico medio della superficie dal paraboloide ideale (perdita di Ruze)")
        _blk = st.number_input("Ø ostacolo centrale (mm)", min_value=0.0, max_value=5000.0, value=None, step=1.0,
                               key=f"dish_blk_{_bt}", placeholder=i18n.tr("vuoto = ingombro del feed"),
                               help="feed, supporto o sottoriflettore davanti alla parabola; vuoto = l'ingombro del "
                                    "feed calcolato da FeedLab LSCX")
        if dish is not None:
            dish.surface, dish.rms_mm, dish.block_mm = _surf, float(_rms), _blk
            if _surf == "mesh":
                dish.mesh_mm, dish.wire_mm = float(_mesh), float(_wire)
                dish.mesh_kind, dish.mesh_dims = _mkind, _mdims
    with c2:
        pol = st.radio("Polarizzazione", ["Lineare", "Circolare"], horizontal=True)
        prio = st.radio("Obiettivo", ["Massimo guadagno (TX/terrestre)", "Massimo G/T (RX, EME, sole)",
                                      "Massime prestazioni RX (minimo rumore)"], index=1,
                        help="G/T: equilibrio fra guadagno e rumore. Prestazioni RX: illuminazione più morbida e feed "
                             "con lobi laterali/posteriori più bassi → meno rumore dal terreno, a costo di un po' di guadagno")
        tools = st.radio("Mezzi di costruzione", ["Tornio / CNC", "Solo lamiera e saldatura"], index=0 if _X else 1)
        quick = st.checkbox("Stima con simulazione rapida (mode matching, ~20 s)", True)
        ill_mode = st.radio("Illuminazione della parabola", ["auto", "taper"], horizontal=True, key="ill_mode",
                            format_func=lambda k: {"auto": i18n.tr("Automatica (consigliata)"),
                                                   "taper": i18n.tr("Taper al bordo scelto da me")}[k],
                            help="automatica: il feed è progettato come oggi per l'obiettivo scelto; taper al bordo: "
                                 "quanto è più debole il segnale sul bordo della parabola rispetto al centro (dB). "
                                 "Più taper = meno spillover e meno rumore dal terreno, ma meno superficie sfruttata")
        if "ill_taper" not in S:
            S["ill_taper"] = 10.0
        ill_taper = st.slider("Taper al bordo (dB)", 6.0, 25.0, step=0.5, key="ill_taper",
                              disabled=ill_mode != "taper", on_change=_sync_taper, args=("ill_taper", "lab_ill_taper"),
                              help="10–12 dB: massimo guadagno (classico); 12–16 dB: più G/T (EME, RX); < 10 dB: parabola "
                                   "molto illuminata, più spillover")
    if dish is not None:
        S.dish = dish                            # the dish chosen here drives every other tab
    with c3:
        st.subheader("Parabola")
        if dish is None or not S.f_ghz:
            st.info("Seleziona la frequenza (barra laterale) e la parabola.")
        else:
            st.write(f"f/D {'equivalente vista dal feed' if dish.kind == 'offset' else ''}: **{dish.fD:.3f}**")
            st.write(f"Angolo di apertura (centro→bordo ×2): **{dish.opening_deg:.1f}°**")
            lam = wavelength_mm(S.f_ghz)
            st.write(f"Diametro: **{dish.D_mm / lam:.0f} λ** — HPBW ≈ **{reflector.hpbw_deg(dish.D_mm, lam, 10):.2f}°** "
                     f"(taper al bordo 10 dB; {reflector.hpbw_deg(dish.D_mm, lam, 0):.2f}° con illuminazione uniforme)")
            st.caption("L'HPBW reale dipende dall'illuminazione del feed: dopo la scelta del feed è calcolato dal suo lobo "
                       "nella scheda Simulazione & S11.")
            st.write(f"Guadagno a 60%: **{reflector.gain_dbi(dish.D_mm, lam, 0.6):.1f} dBi**")
            _sl = dish.surface_losses_db(S.f_ghz)
            st.write(f"Perdita Ruze: **{_sl['ruze']:.2f} dB**")
            if dish.surface == "mesh":
                st.write(_T("Perdita della rete: **{l:.2f} dB** (passa il {p:.1f}% della potenza)",
                            l=_sl["mesh"], p=100 * _sl["leak"]))
                if _sl["leak"] > 0.05:
                    st.warning(i18n.tr("Maglia troppo larga per questa banda: oltre il 5% della potenza passa "
                                       "dietro la parabola (e il rumore del terreno entra). Usa una rete più fitta."))
            if dish.block_mm:
                st.write(_T("Ostacolo centrale Ø {b:.0f} mm: bloccaggio **{l:.2f} dB**", b=dish.block_mm,
                            l=10 * np.log10(max(reflector.blocking_efficiency(dish.block_mm, dish.D_mm, 0.8), 1e-6))))
            if dish.note:
                st.info(dish.note)
    _prio_k = "gt" if "G/T" in prio else "rx" if "RX" in prio else "gain"
    if dish is not None:
        from feedlab import illumination as _illum
        _ill = _illum.setting(dish.fD, _prio_k, ill_taper if ill_mode == "taper" else None)
        # the feed follows the illumination at once: every tab builds it for this f/D
        if abs(float(S.get("fd_design") or 0) - _ill["fD_design"]) > 1e-6:
            S["fd_design"] = _ill["fD_design"]
            for _k in ("pdf", "step", "stl", "plate_pdf", "plate_step"):
                S.pop(_k, None)
        S["ill_info"] = (_ill["fD_design"], _ill["edge_db"], dish.fD, ill_mode)
        with st.expander(_T("☀️ Illuminazione della parabola: taper al bordo {t:.1f} dB, efficienza {e:.0f}%",
                            t=_ill["edge_db"], e=100 * _ill["total"]), expanded=True):
            g1, g2 = st.columns(2)
            _rho, _lev = _illum.profile_db(dish.fD, _ill["q"])
            fi = go.Figure()
            fi.add_trace(go.Scatter(x=np.concatenate([-_rho[::-1], _rho]), y=np.concatenate([_lev[::-1], _lev]),
                                    mode="lines", line=dict(color="#d4a017", width=3), fill="tozeroy",
                                    fillcolor="rgba(212,160,23,0.25)", name=i18n.tr("illuminazione")))
            for lv, col in ((-3, "green"), (-10, "red")):
                fi.add_hline(y=lv, line_dash="dot", line_color=col, annotation_text=f"{lv} dB")
            fi.update_layout(height=330, margin=dict(l=10, r=10, t=40, b=10), showlegend=False,
                             title=i18n.tr("Illuminazione lungo il diametro della parabola"),
                             xaxis_title=i18n.tr("posizione sul diametro (bordo = ±1)"), yaxis_title="dB",
                             yaxis_range=[min(-30.0, float(_lev.min()) - 2), 1])
            g1.plotly_chart(fi, width="stretch")
            g1.caption(_T("Spillover {s:.0f}% · illuminazione (taper) {t:.0f}% · totale {e:.0f}% (modello cos^q, senza "
                          "blocking e perdite). Superficie entro −3 dB: {a3:.0f}% · entro −10 dB: {a10:.0f}%. "
                          "Feed progettato per f/D {fd:.2f} (parabola {f0:.2f}).",
                          s=100 * _ill["spillover"], t=100 * _ill["taper"], e=100 * _ill["total"],
                          a3=100 * _ill["area3"], a10=100 * _ill["area10"], fd=_ill["fD_design"], f0=dish.fD))
            # 3D disc of the dish, shaded by the illumination
            _R = dish.D_mm / 2
            _f = dish.fD * dish.D_mm
            rr = np.linspace(0, 1, 40)
            pp = np.linspace(0, 2 * np.pi, 73)
            RR, PP = np.meshgrid(rr, pp)
            X, Y = _R * RR * np.cos(PP), _R * RR * np.sin(PP)
            Z = (X ** 2 + Y ** 2) / (4 * _f)
            C = np.interp(RR, _rho, _lev)
            fd3 = go.Figure(_grid_mesh(X / 1000, Y / 1000, Z / 1000, C, cmin=-20, cmax=0,
                                       colorscale=[[0, "#14143c"], [0.35, "#3b4cc0"], [0.6, "#d4a017"], [1, "#fff6b0"]],
                                       colorbar=dict(title="dB", len=0.7), showscale=True,
                                       lighting=dict(ambient=0.75, diffuse=0.5), hoverinfo="skip"))
            _psi = np.radians(_ill["half_angle"])
            for lv, col, nm in ((-3, "#00a000", "−3 dB"), (-10, "#d00000", "−10 dB")):       # rings on the dish
                below = np.where(_lev <= lv)[0]
                if below.size:
                    r_lv = _rho[below[0]] * _R
                    ph = np.linspace(0, 2 * np.pi, 121)
                    fd3.add_trace(go.Scatter3d(x=r_lv * np.cos(ph) / 1000, y=r_lv * np.sin(ph) / 1000,
                                               z=np.full_like(ph, r_lv ** 2 / (4 * _f) / 1000 + 0.002),
                                               mode="lines", line=dict(color=col, width=6), name=nm))
            # feed at the focus and the illumination cone to the rim
            zr = _R ** 2 / (4 * _f)
            for a_ in np.linspace(0, 2 * np.pi, 9)[:-1]:
                fd3.add_trace(go.Scatter3d(x=[0, _R * np.cos(a_) / 1000], y=[0, _R * np.sin(a_) / 1000],
                                           z=[_f / 1000, zr / 1000], mode="lines", showlegend=False,
                                           line=dict(color="rgba(212,160,23,0.55)", width=2)))
            fd3.add_trace(go.Scatter3d(x=[0], y=[0], z=[_f / 1000], mode="markers+text", text=["feed"],
                                       textposition="middle right", marker=dict(size=6, color="black"), showlegend=False))
            fd3.update_layout(height=430, margin=dict(l=0, r=0, t=40, b=0), legend=dict(x=0, y=0, orientation="h"),
                              title=i18n.tr("Parabola illuminata (chiaro = più segnale)"),
                              scene=dict(aspectmode="data", xaxis_title="m", yaxis_title="m", zaxis_title="m",
                                         camera=dict(eye=dict(x=1.35, y=-1.35, z=0.75))))
            g2.plotly_chart(_far(fd3, width_px=440), width="stretch")
            _zoom_hint(g2)
            if dish.kind == "offset":
                g2.caption(i18n.tr("Parabola offset: mostrata come apertura circolare equivalente (f/D visto dal feed)."))
    if st.button("🔎 Trova il feed migliore", type="primary", disabled=dish is None or not S.f_ghz):
        S.dish = dish
        with st.spinner("Valuto i candidati…"):
            S.cands = wizard.recommend(dish, S.f_ghz, "circular" if pol == "Circolare" else "linear",
                                       _prio_k, "sheet" if "lamiera" in tools else "lathe", quick,
                                       fd_factor=_ill["factor"])
    if S.cands:
        rows = []
        for i, c in enumerate(S.cands):
            rows.append({"#": i + 1, "Feed": c.label, "η stimata %": round(100 * c.eta_est, 1) if c.eta_est else "—",
                         "f/D ottimo del feed": f"{c.best_fD:.2f}" if c.best_fD else "—",
                         "Ingombro Ø mm": round(c.blockage_diam_mm, 1) if c.blockage_diam_mm else "— (offset)",
                         "Perché": "; ".join(c.reasons), "Attenzione": "; ".join(c.warnings)})
        st.dataframe(rows, width="stretch", hide_index=True)
        st.caption("η = illuminazione × spillover × fase × cross-pol × blocking, calcolata (modello d'apertura o "
                   "design guide). Su parabole reali aspettarsi 12–15 punti in meno (W1GHZ, WD5AGO).")
        pick = st.selectbox("Feed da progettare", [c.label for c in S.cands])
        if st.button("➡️ Usa questo feed"):
            S.feed_kind = next(c.kind for c in S.cands if c.label == pick)
            S.overrides = {}
            S["feed_picked"] = True
            st.rerun()                               # the sidebar (drawn before this tab) must show the new feed
        if S.pop("feed_picked", False):
            st.success("Feed selezionato: apri la scheda 'Progetto feed'.")

# ---------------------------------------------------------------- 2 design
with _tab("design"), contextlib.suppress(_Skip):
    st.header("Progetto del feed")
    _ft = geometry.feed_types(S.f_ghz)                 # FeedLab's feeds only on 3 cm (Ivan)
    kinds = sorted(_ft, key=lambda k: i18n.tr(_ft[k]).lower())   # alphabetical
    _kind = st.selectbox("Tipo di feed", kinds, index=kinds.index(S.feed_kind) if S.feed_kind in kinds else None,
                         placeholder="Seleziona tipo di feed", format_func=lambda k: _ft[k])
    if _kind is not None and _kind != S.feed_kind:   # rerun so the sidebar summary shows the new feed at once
        S.feed_kind = _kind
        st.rerun()
    _need()
    if _X:          # 3 cm: CNC-made feeds, FeedLab 1.1.0's outer-profile options (Ivan 5/12/2026)
        if S.feed_kind in geometry.RECT_KINDS:
            st.caption("Opzioni di lavorazione CNC dell'esterno (profilo semplificato, raccordi) non disponibili per questo feed.")
        else:
            with st.expander("🛠️ Lavorazione CNC dell'esterno (facoltativa, l'interno non cambia)", expanded=False):
                # one small section per choice, for the feed shown now, above its radio button. Only the choices that
                # really change the part are offered: on a feed without a cone to fill (coffee-can, VE4MA, Chaparral,
                # and the small feeds at 47 GHz and up whose outside is already one cylinder) the three choices gave the
                # same part (Ivan, 2026-12-04: «3 options all 3 identical»)
                _corr = S.feed_kind in geometry.CORRUGATED_KINDS
                _labels = ({"wall": "Corpo com'è (guida d'ingresso sottile)",
                            "cone1": "Proposta 1: corpo pieno largo quanto la base e la piastrina",
                            "hull": "Proposta 2: raccordo conico dalla base al disco corrugato"} if _corr else
                           {"wall": "Parete costante", "cone1": "Proposta 1: cilindro pieno fino alla fine del 1° cono",
                            "hull": "Proposta 2: esterno conico senza rientranze"})
                _saved = dict(geometry.OUTER_PROFILE)
                _gm = {}
                for _m in ("wall", "cone1", "hull"):
                    with contextlib.suppress(Exception):
                        geometry.OUTER_PROFILE.update(mode=_m, fillet=float(S.get("outer_fillet") or 0.0))
                        try:
                            _gm[_m] = current_geometry()
                        finally:
                            geometry.OUTER_PROFILE.clear(); geometry.OUTER_PROFILE.update(_saved)
                _modes = []
                for _m in ("wall", "cone1", "hull"):
                    if _m in _gm and not any(geometry.same_part(_gm[_m], _gm[_o]) for _o in _modes):
                        _modes.append(_m)
                # a straight tube on a wider base (coffee-can, VE4MA, Chaparral…): body as wide as the base / cone
                _body = not _corr and any(_gm[_m].params.get("outer_body") == "base" for _m in _modes if _m != "wall")
                if _body:
                    _choke = S.feed_kind in ("ve4ma", "chaparral")
                    _labels = dict(_labels)
                    if "cone1" in _gm and _gm["cone1"].params.get("outer_body") == "base":
                        _labels["cone1"] = "Proposta 1: corpo pieno largo quanto la base e la piastrina"
                    if "hull" in _gm and _gm["hull"].params.get("outer_body") == "base":
                        _labels["hull"] = ("Proposta 2: raccordo conico dalla base al choke" if _choke else
                                           "Proposta 2: raccordo conico dalla base alla bocca")
                if S.get("outer_mode", "wall") not in _modes:     # a choice that is no longer offered: constant wall
                    S["outer_mode"] = "wall"
                if len(_modes) < 2:      # nothing that changes the part: no explanation (Ivan, 2026-12-04)
                    st.info("Non ci sono opzioni disponibili.")
                else:
                    # the pictures are buttons too (Ivan, 2026-12-04: «let me click the picture, not only the button»)
                    st.markdown("<style>" + "".join(
                        f".st-key-cnc_pick_{m} {{position:relative}}"
                        f".st-key-cnc_pick_btn_{m} {{position:absolute!important;top:0;left:0;width:100%!important;height:100%!important;z-index:20}}"
                        f".st-key-cnc_pick_btn_{m} * {{width:100%!important;height:100%!important}}"
                        f".st-key-cnc_pick_{m} [data-testid='stButton'] {{position:absolute;inset:0;z-index:20}}"
                        f".st-key-cnc_pick_{m} [data-testid='stFullScreenFrame'], .st-key-cnc_pick_{m} img "
                        f"{{pointer-events:none}}"
                        f".st-key-cnc_pick_{m} [data-testid='stElementToolbar'] {{display:none}}"
                        f".st-key-cnc_pick_{m} [data-testid='stButton'] button {{width:100%!important;height:100%!important;opacity:0;"
                        f"cursor:pointer}}" for m in _modes) + "</style>", unsafe_allow_html=True)
                    _thumbs = st.columns(len(_modes))
                    for _col, _m in zip(_thumbs, _modes):
                        with _col, st.container(key=f"cnc_pick_{_m}"):
                            st.image(_cnc_thumb_png(tuple(tuple(map(tuple, np.round(p_, 3))) for p_ in _gm[_m].polygons),
                                                    materials.color(S.get("material", "")),
                                                    S.get("outer_mode", "wall") == _m),
                                     caption=i18n.tr(_labels[_m]))
                            st.button(" ", key=f"cnc_pick_btn_{_m}", help=i18n.tr(_labels[_m]),
                                      on_click=lambda m=_m: S.__setitem__("outer_mode", m))
                    st.radio("Profilo esterno", _modes, key="outer_mode", horizontal=True,
                             format_func=lambda m: _labels[m],
                             help=("Proposta 1: il tratto sottile di guida tra la base e il disco corrugato diventa un corpo "
                                   "pieno largo quanto la base (e la piastrina). Proposta 2: un cono pieno raccorda il bordo "
                                   "della base con il bordo del disco corrugato. Si aggiunge solo materiale all'esterno, "
                                   "l'interno non cambia. Si sceglie anche cliccando sulla figura.") if _corr else
                             ("Proposta 1: il tubo diventa un corpo pieno largo quanto la base (e la piastrina), dalla base "
                              "fino al choke o alla bocca. Proposta 2: un cono pieno raccorda il bordo della base con il "
                              "bordo del choke o della bocca. Si aggiunge solo materiale all'esterno, l'interno non cambia. "
                              "Si sceglie anche cliccando sulla figura.") if _body else
                             ("Proposta 1: cilindro pieno largo quanto la fine del 1° cono (W2IMU, Skobelev, Pickett-Potter: "
                                  "un unico cilindro per tutta la lunghezza, la base è il fondo del cilindro); le viti "
                                  "piastrina→feed si avvitano da sotto in fori ciechi profondi nel pieno. Proposta 2: esterno "
                                  "che segue i coni, senza scalini né rientranze. In entrambe si aggiunge solo materiale "
                                  "all'esterno, l'interno non cambia. Si sceglie anche cliccando sulla figura."))
                if not _corr:      # Axial Corrugated: the tube is joined to the corrugated head, a fillet would leave a groove
                    st.number_input("Raggio dei raccordi esterni (mm)", min_value=0.0, max_value=10.0, step=0.25,
                                    key="outer_fillet",
                                    help="0 = spigoli vivi. Con R > 0 gli spigoli esterni (bordo dell'apertura, scalini, attacco "
                                         "alla base) diventano raccordi: niente spigoli taglienti, lavorazione con utensile a "
                                         "raggio. L'interno resta a spigolo vivo, quindi le prestazioni RF non cambiano. Dove "
                                         "la parete resterebbe troppo sottile il raggio si riduce da solo.")
                if len(_modes) >= 2 or not _corr:      # nothing to choose on the corrugated: no caption about choices
                    st.caption("Le scelte si applicano al disegno PDF, al modello 3D e ai file STEP/STL.")
    else:           # FeedLab LSCX on 23-6 cm: no CNC outer-profile options (sheet metal and tubes: constant wall)
        S["outer_mode"], S["outer_fillet"] = "wall", 0.0
    geometry.OUTER_PROFILE.update(mode=S.get("outer_mode", "wall"), fillet=float(S.get("outer_fillet") or 0.0))
    geo = current_geometry()
    if getattr(geo, "coax", None) is not None:
        st.caption(i18n.tr("Connettore, sonde e fori dell'ingresso coassiale si scelgono nella scheda Ingresso coassiale."))
    elif _X_WR and not isinstance(geo, geometry.RectHornGeometry):
        st.caption(i18n.tr("I fori della base del feed e della piastrina si scelgono nella scheda 🔩 Montaggio feed + piastrina."))
    c1, c2 = st.columns([1, 2])
    with c1:
        st.subheader("Quote (modificabili)")
        # like every other dimension, wall and base thickness change the feed only when "Applica modifiche" is pressed
        if "wall_in" not in S:
            S["wall_in"] = float(geo.params.get("wall", 1.0))
        if "base_t_in" not in S:
            S["base_t_in"] = S.get("base_t")
        st.number_input("Spessore parete (mm)", 0.2, 10.0, step=0.05, key="wall_in",
                        help="lamiera calandrata o tubo commerciale: si parte da 2,5 mm su tutte le bande "
                             "(lamiere standard 0,5 · 0,8 · 1 · 1,2 · 1,5 · 2 · 2,5 · 3 mm)")
        if not isinstance(geo, geometry.RectHornGeometry):
            st.number_input("Spessore piastra di fondo (mm)", min_value=1.0, max_value=30.0, step=0.5,
                            key="base_t_in", placeholder=i18n.tr("automatico") + f" ({geo.params.get('flange_thickness', 0):.2f})",
                            help="piastra che chiude il fondo della guida d'ingresso (backshort); vuoto = automatico "
                                 "(3 mm su 23 cm, 2 mm su 13 e 9 cm, 1,5 mm su 6 cm). Le sonde si misurano dalla sua "
                                 "faccia interna")
        editable = {k: v for k, v in geo.params.items() if isinstance(v, (int, float)) and k not in ("wall", "rings", "flange_diam", "flange_thickness", "outer_fillet_R", "backshort", "probe_z", "probe_len")}
        newv = {}
        map_keys = {"A_input": "A", "B_aperture": "B", "flare_half_deg": "alpha", "C_phasing": "C",
                    "Di_input": "Di", "Ds_step": "Ds", "D_aperture": "Dap" if S.feed_kind in ("skobelev", "pickett_potter", "iz0jny") else "D",
                    "d_input": "d_in", "diam": "diam", "length": "length", "input_length": "input_length",
                    "flare_length": "flare_length", "horn_diam": "horn_diam", "ring_width": "ring_width",
                    "ring_depth": "ring_depth", "ring_setback": "ring_setback", "ring_wall": "ring_wall",
                    "aperture_H": "aperture_H", "aperture_E": "aperture_E", "axial_length": "axial_length",
                    "Ls": "Ls", "Dm": "Dm", "L1": "L1", "Lp": "Lp", "L2": "L2",
                    "cone1_half_deg": "a1", "cone2_half_deg": "a2"}
        if S.feed_kind in geometry.CORRUGATED_KINDS:           # OE2IGL design-guide dimensions, edited one by one
            map_keys = {k: k for k in ("pitch", "w", "axi", "delta", "Di", "Ds", "L_guide", *[f"d{i}" for i in range(1, 9)])}
        if S.feed_kind == "diagonal_horn":                     # square: one side for the aperture, one for the guide
            map_keys = {k: k for k in ("side", "side_in", "axial_length", "input_length")}
        for k, v in editable.items():
            if k not in map_keys:
                continue
            if S.feed_kind in geometry.W2IMU_KINDS and k == "flare_length":
                st.text(f"{i18n.tr('lunghezza del cono')} · flare_length ({i18n.tr('calcolata')}) {v:.3f}")
                continue
            if S.feed_kind == "conical" and k == "flare_length":
                continue
            # same colours as the dimensions on the section: blue lengths, green diameters, red angles
            _nm = f"{i18n.tr(PARAM_NAMES[k])} · {k}" if k in PARAM_NAMES else k
            if k.endswith("_deg"):
                lab = f":red[{_nm} (°)]"
            elif k.startswith(("D", "d_", "A_", "B_")) or "diam" in k:
                lab = f":green[{_nm} (mm)]"
            else:
                lab = f":blue[{_nm} (mm)]"
            _guide = k in ("input_length", "L_guide") or (k == "length" and S.feed_kind in ("open_circular", *geometry.CHOKE_KINDS))
            if f"in_{S.feed_kind}_{k}" not in S:   # set through the state (not value=): the browser shows the new
                S[f"in_{S.feed_kind}_{k}"] = float(round(v, 4))   # value after a band change or «Ripristina»
            nv = st.number_input(lab, format="%.4f", key=f"in_{S.feed_kind}_{k}",
                                 help="angolo del cono: cambiandolo FeedLab ricalcola la lunghezza del cono "
                                      "(i diametri restano)" if k.endswith("_deg") else
                                 ("lunghezza della guida circolare d'ingresso: allungala se vuoi un feed più lungo; "
                                  "nella guida circolare viaggia solo il TE11, le prestazioni non cambiano"
                                  if _guide else None))
            if abs(nv - round(v, 4)) > 5e-5:          # edited by the user (the field shows 4 decimals)
                newv[map_keys[k]] = nv
        def _fresh_inputs():                      # the fields show the rebuilt geometry at the next run
            for _k in [k_ for k_ in list(S.keys()) if str(k_).startswith(f"in_{S.feed_kind}_")]:
                del S[_k]
        cc1, cc2 = st.columns(2)
        if cc1.button("Applica modifiche"):
            S.pop("band_reset", None)
            S.wall = float(S["wall_in"])
            S["base_t"] = S.get("base_t_in")
            ov = S.overrides.setdefault(S.feed_kind, {})
            # flare: angle and length are the same quantity seen two ways -> the one just edited wins
            if "alpha" in newv and "flare_length" in newv:
                newv.pop("flare_length")
            if "alpha" in newv:
                ov.pop("flare_length", None)
            if "flare_length" in newv:
                ov.pop("alpha", None)
            for ang, ln in (("a1", "L1"), ("a2", "L2")):     # IZ0JNY cones: the value just edited wins
                if ang in newv and ln in newv:
                    newv.pop(ln)
                if ang in newv:
                    ov.pop(ln, None)
                if ln in newv:
                    ov.pop(ang, None)
            ov.update(newv)
            for k_ in ("pdf", "step", "stl"):
                S.pop(k_, None)
            _fresh_inputs()
            st.rerun()
        if cc2.button("Ripristina progetto"):
            S.overrides[S.feed_kind] = {}
            S.wall, S["base_t"] = None, None
            for _k in ("wall_in", "base_t_in"):
                S.pop(_k, None)
            _fresh_inputs()
            st.rerun()
    with c2:
        fig = section_fig(geo)
        if fig:
            # the drawing stays in view while the fields on the left are scrolled (to see what each one changes)
            # with an opaque background: the text below slides under the drawing, never shows through it
            _st.markdown("<style>div:has(> .st-key-fl_axial_section) {position: sticky; top: 3.75rem; z-index: 3; "
                         "background-color: #ffffff; padding-bottom: 0.5rem; "
                         "box-shadow: 0 1px 0 rgba(128, 128, 128, 0.3)} "
                         "@media (prefers-color-scheme: dark) {div:has(> .st-key-fl_axial_section) "
                         "{background-color: #0e1117}}</style>", unsafe_allow_html=True)
            with st.container(key="fl_axial_section"):
                st.plotly_chart(fig, width="stretch")
                st.caption("Passa il mouse su una quota a sinistra o sul disegno: la parte corrispondente si colora "
                           "e compare il nome della quota.")
                _section_hover_js()
        _ii = S.get("ill_info")
        if _ii:
            st.caption(_T("Progettato per f/D {fd:.3f}: taper al bordo {t:.1f} dB sulla parabola (f/D {f0:.3f}) — "
                          "si cambia con l'illuminazione nella Procedura guidata.", fd=_ii[0], t=_ii[1], f0=_ii[2]))
        if S.overrides.get(S.feed_kind):
            _openems_hint(_big_changes(S.overrides[S.feed_kind], _start_values(S.feed_kind)))
        lam = geo.lam
        st.write(f"Lunghezza totale **{geo.length:.2f} mm** ({geo.length / lam:.2f} λ) · "
                 f"Ø ingombro **{geo.blockage_diameter():.2f} mm** ({geo.blockage_diameter() / lam:.2f} λ) · "
                 f"tolleranza consigliata **±{drawing.tolerance_mm(S.f_ghz)} mm**")
        for n in getattr(geo, "notes", []) or []:
            st.caption("• " + n)
        if S.feed_kind in ("w2imu_oe2igl", "axial_corrugated") and S.dish and S.dish.kind == "offset":
            st.caption("• " + i18n.tr("parabola offset: l'angolo di apertura viene dalla geometria offset (f/D equivalente "
                                      "visto dal feed), non dall'F/D del datasheet, che usa un'altra convenzione "
                                      "(OE2IGL, CT1DMK)"))
        if getattr(geo, "design", None) is not None:
            with st.expander("Dati della regola di progetto"):
                st.text(str(geo.design))

# ---------------------------------------------------------------- 3 simulation
with _tab("sim"), contextlib.suppress(_Skip):
    _need()
    st.header("Simulazione rapida: S11, contenuto modale, lobo, efficienza")
    geo = current_geometry()
    is_rect = isinstance(geo, geometry.RectHornGeometry)
    if not is_rect and geo.kind not in geometry.MODEMATCH_OK:
        st.warning("Per i feed con anelli/choke la simulazione rapida non è disponibile (regioni coassiali): "
                   "usa la scheda **Full-wave openEMS**. Sotto: efficienza attesa dalle simulazioni W1GHZ/WD5AGO.")
        st.text(str(geo.design))
    else:
        c1, c2, c3 = st.columns(3, vertical_alignment="bottom")
        bw = c1.slider("Banda di analisi ± %", 1, 20, 6)
        npts = c2.slider("Punti in frequenza", 5, 41, 15)
        nm = c3.select_slider("Modi (precisione)", [8, 12, 16, 24], 16)
        if not is_rect:
            secs = tuple(geo.staircase())
            fl = tuple(np.linspace(S.f_ghz * (1 - bw / 100), S.f_ghz * (1 + bw / 100), npts))
            with st.spinner("Mode matching…"):
                t0 = time.time()
                mm = run_modematch(secs, fl, nm)
            fig = go.Figure(go.Scatter(x=mm.f_ghz, y=mm.s11_db, mode="lines+markers", name="S11"))
            fig.add_vline(x=S.f_ghz, line_dash="dot")
            fig.update_layout(title="S11 ingresso TE11 (stima mode-matching)", xaxis_title="GHz", yaxis_title="dB",
                              height=330, yaxis_range=[min(-40, float(mm.s11_db.min()) - 3), 0])
            st.plotly_chart(fig, width="stretch")
            i0 = int(np.argmin(np.abs(mm.f_ghz - S.f_ghz)))
            st.caption(f"S11 @ {S.f_ghz:g} GHz: **{mm.s11_db[i0]:.1f} dB** (RL {-mm.s11_db[i0]:.1f} dB) · "
                       f"bilancio di potenza {mm.power_balance[i0]:.4f} · {time.time() - t0:.1f} s. "
                       "Apertura modellata come flangia (stima ottimistica per aperture < 1λ); "
                       "transizione dalla guida WR esclusa. Per S11 di riferimento usa openEMS.")
            modes = mm.aperture_modes[i0]
            if "TE11" in modes:
                te = modes["TE11"]
                st.write("Contenuto modale all'apertura (rispetto a TE11): " + ", ".join(
                    f"{k}: {abs(v / te):.3f} ∠{math.degrees(np.angle(v / te)):.0f}°" for k, v in modes.items()))
                q_ = explore.tm11_power_ratio(modes)
                if geo.kind in explore.STEP_HORNS and q_ is not None:
                    st.caption(_T("TM11/TE11 in potenza: {q}% — Jeff WA6KBL indica circa il 15% per un Pickett-Potter ({stato}).",
                                  q=f"{100 * q_:.1f}",
                                  stato=i18n.tr("nella norma" if explore.TM11_TARGET[0] <= q_ <= explore.TM11_TARGET[1]
                                                else "da correggere")))
        pat, _ = quick_pattern(geo.kind, tuple(geo.staircase()) if not is_rect else (), S.f_ghz,
                               (geo.params["a"], geo.params["b"], geo.params["aperture_H"], geo.params["aperture_E"],
                                geo.params["axial_length"]) if is_rect else None)
        if S.fullwave is not None and st.checkbox("Usa il pattern full-wave openEMS caricato", True):
            pat = S.fullwave["pattern"]
        S["last_pattern"] = pat
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(polar_fig(pat, f"Lobo del feed @ {S.f_ghz:g} GHz",
                                      dish_fD=(S.dish or wizard.dish_from_prime(600, 0.6)).fD), width="stretch")
        with c2:
            e, h = pat.db()
            fig = go.Figure([go.Scatter(x=pat.theta_deg, y=e, name="E"), go.Scatter(x=pat.theta_deg, y=h, name="H")])
            ph_e = np.degrees(np.unwrap(np.angle(pat.E)) - np.angle(pat.E[0]))
            fig.add_trace(go.Scatter(x=pat.theta_deg, y=ph_e, name="fase E (°)", yaxis="y2", line=dict(dash="dot")))
            fig.update_layout(height=460, xaxis_title="θ (°)", yaxis_title="dB", yaxis_range=[-40, 1], xaxis_range=[0, 180],
                              yaxis2=dict(overlaying="y", side="right", title="fase °"), title="Pattern cartesiano")
            st.plotly_chart(fig, width="stretch")
        dish = S.dish or wizard.dish_from_prime(600, 0.6)
        blk = geo.blockage_diameter() / dish.D_mm if dish.kind == "prime" else 0.0
        fds = np.arange(0.25, 1.6, 0.01)
        effs = efficiency.efficiency_vs_fD(pat, fds, blk)
        fig = go.Figure()
        for key, name in (("total", "Totale"), ("spillover", "Spillover"), ("illumination", "Illuminazione"),
                          ("phase", "Fase"), ("polarization", "Cross-pol")):
            fig.add_trace(go.Scatter(x=fds, y=[100 * getattr(x, key) for x in effs], name=name,
                                     line=dict(width=3 if key == "total" else 1.5)))
        fig.add_vline(x=dish.fD, line_dash="dot", annotation_text="tua parabola")
        fig.update_layout(height=400, title="Efficienza della parabola vs f/D (prime focus o equivalente offset)",
                          xaxis_title="f/D", yaxis_title="%", yaxis_range=[0, 101], xaxis=dict(dtick=0.1))
        st.plotly_chart(fig, width="stretch")
        here = efficiency.dish_efficiency(pat, dish.fD, blk)
        best = max(effs, key=lambda x: x.total)
        pc, _ = efficiency.phase_center_by_efficiency(pat, dish.fD, span_lambda=1.5, step=0.01, block_diam_ratio=blk)
        lam = wavelength_mm(S.f_ghz)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("η sulla tua parabola", f"{100 * here.total:.1f} %")
        m2.metric("Taper al bordo", f"{here.edge_taper_db:.1f} dB")
        m3.metric("f/D ottimo del feed", f"{best.fD:.2f}", f"η {100 * best.total:.1f} %", **_INFO_DELTA)
        m4.metric("Centro di fase", f"{pc * lam:+.2f} mm", "davanti all'apertura" if pc > 0 else "dentro la tromba",
                  **_INFO_DELTA)
        beam = efficiency.dish_beam(pat.shifted(pc), dish.fD, dish.D_mm, lam, blk)
        b1, b2, b3 = st.columns(3)
        b1.metric("HPBW della parabola", f"{beam.hpbw_deg:.3f}°",
                  help="dal lobo reale del feed (integrazione sull'apertura, feed nel centro di fase)")
        b2.metric("HPBW piano E / H", f"{beam.hpbw_E_deg:.3f}° / {beam.hpbw_H_deg:.3f}°")
        # no «↑ taper al bordo 14.5 dB» under it: the taper is the card above (14.6 dB there, computed on the
        # pattern before the phase-centre shift: two different numbers for the same thing, check 1.0.4)
        b3.metric("Primo lobo laterale", f"{beam.first_sidelobe_db:.1f} dB")
        G = reflector.gain_dbi(dish.D_mm, lam, max(here.total, 1e-3))
        st.write(f"Guadagno teorico con questo feed: **{G:.1f} dBi** (reale ≈ {reflector.gain_dbi(dish.D_mm, lam, max(here.total - 0.13, 0.01)):.1f} dBi, −13 punti)")
        with st.expander("G/T (prime focus, modello W1GHZ 2014)"):
            el = st.slider("Elevazione (°)", 5, 90, 30)
            nf = st.number_input("NF ricevitore (dB)", 0.2, 15.0, 1.0)
            azen = st.number_input("Attenuazione zenitale atmosfera (dB)", 0.0, 5.0, 0.3 if S.f_ghz < 60 else 1.0)
            tsky = noise.sky_temp(el, azen, f_ghz=S.f_ghz)
            ta = noise.antenna_temp_prime_focus(pat, dish.fD, el, tsky)
            st.write(f"T_cielo {tsky:.1f} K · T_antenna {ta:.1f} K · T_rx {noise.receiver_temp(nf):.0f} K → "
                     f"**G/T = {noise.g_over_t_db(G, ta, noise.receiver_temp(nf)):.1f} dB/K**")
            st.caption(_T("Tsys = T antenna {a:.1f} K + preamplificatore {r:.1f} K (NF {nf:.2f} dB) = {s:.1f} K. Con 1 dB di "
                          "NF in più: {s2:.1f} K → G/T {d:+.2f} dB.", a=ta, r=noise.receiver_temp(nf), nf=nf,
                          s=ta + noise.receiver_temp(nf), s2=ta + noise.receiver_temp(nf + 1),
                          d=-10 * math.log10((ta + noise.receiver_temp(nf + 1)) / (ta + noise.receiver_temp(nf)))))

# ---------------------------------------------------------------- 4 lobe 3D
@_fragment
def _lobe3d_view(pat):
    floor = st.slider("Dinamica (dB)", -60, -15, -35)
    st.plotly_chart(lobe3d_fig(pat, floor), width="stretch")
    _zoom_hint()


@_fragment
def _model3d_view(geo):
    cut = st.checkbox("Sezione a quarto (vedi l'interno)", True)
    st.plotly_chart(model3d_fig(geo, cut), width="stretch")
    _zoom_hint()


with _tab("lobe"), contextlib.suppress(_Skip):
    _need()
    st.header("Lobo di irradiazione 3D")
    pat = S.get("last_pattern")
    if pat is None:
        st.info("Esegui prima la simulazione nella scheda 'Simulazione & S11'.")
    else:
        _lobe3d_view(pat)

# ---------------------------------------------------------------- 5 model 3D
with _tab("model"), contextlib.suppress(_Skip):
    _need()
    st.header("Modello 3D del feed")
    _model3d_view(current_geometry())

# ---------------------------------------------------------------- 6 export
@_fragment
def _sim_export_section(geo, fname):
    """Scripts for other full-wave programs: openEMS (Python) and CST Studio Suite (VBA macro), with the dish in front.
    In the «⑥ Simulazione feed + parabola» sub-tab of Full-wave openEMS (Ivan, 2026-12-05; it was under Drawing)."""
    st.subheader("🧪 Script per simulatori full-wave (openEMS, CST)")
    if not _sim_export.supported(geo):
        st.info("Gli script per i simulatori coprono i feed a simmetria di rotazione (non le trombe rettangolari e diagonali).")
        return
    st.caption("Per chi ha openEMS o CST Studio Suite: il feed progettato, con contorni aperti e monitor del campo "
               "lontano, pronto da simulare: ingresso coassiale (sonda, piastra di fondo e porta da 50 Ω per sonda), "
               "anche con la parabola davanti. Ogni ZIP contiene le istruzioni (LEGGIMI).")
    c = st.columns(3, vertical_alignment="bottom")
    bw = c[0].slider("Banda ± %", 2, 25, 10, key="simx_bw")
    cells = c[1].select_slider("Celle per λ", openems_sim.CELL_PRESETS, openems_sim.suggested_cells(S.f_ghz),
                               key=f"simx_cells_{S.f_ghz:g}", help=app_openems._cells_help(S.f_ghz))
    nff = c[2].select_slider("Frequenze del lobo", [1, 3, 5, 7], 3, key="simx_nff")
    pl_cfg = {}       # FeedLab LSCX: coaxial output only, no λ/4 plate nor WR guide (Ivan, 2026-12-05)
    dish_pay = app_openems.dish_option(S, geo, S.dish, key="simx_dish", default=True)[0] if getattr(geo, "coax", None) is not None else {}
    _est = openems_sim.mesh_estimate(geo, openems_sim.DeepConfig(f_lo=S.f_ghz * (1 - bw / 100), f_hi=S.f_ghz * (1 + bw / 100),
                                                              cells_per_lambda=int(cells), plate=dict(pl_cfg),
                                                              dish=dict(dish_pay)))
    st.caption(_T("Stima openEMS: {m:.1f} M celle, RAM ≈ {r:.1f} GB, durata ≈ {t} su un PC desktop tipico "
                  "(feed a {c} celle/λ, aria graduata a 20 celle/λ).", m=_est["cells"] / 1e6, r=_est["ram_mb"] / 1024,
                  t=app_openems._fmt_time(_est["time_min"] * 60), c=int(cells)))
    _antc, _sfx = {}, ""
    if dish_pay:          # FeedLab LSCX: the scripts give T antenna and G/T at the working elevation (ANTC, Bill KB2SA)
        from feedlab import elevation as _elev
        _sc = app_openems.elevation_scenario(S, S.dish)
        _antc = openems_sim.antc_payload(_elev.get(S), _sc["nf_db"], _sc["line_loss_db"], _sc["rms_mm"])
        _sfx = f"_el{_elev.get(S):g}"
        st.caption(_T("Gli script calcolano anche T antenna e G/T a {el:g}° di elevazione col metodo ANTC di Bill KB2SA "
                      "(campo lontano intero inclinato a quell'elevazione, cielo e terreno dalla tabella ANTC; NF "
                      "{nf:g} dB, perdita linea {l:g} dB) e la curva da 0 a 90°. L'elevazione si cambia col cursore "
                      "del 3D.", el=_elev.get(S), nf=_sc["nf_db"], l=_sc["line_loss_db"]))
    c = st.columns(2)
    c[0].download_button(_T("⬇️ Script openEMS a {el} (.zip)", el=f"{_antc['elev_deg']:g}°") if _antc else "⬇️ Script openEMS (.zip)",
                         _sim_export.openems_zip(geo, bw, cells, nff, plate=pl_cfg, dish=dish_pay, antc=_antc),
                         file_name=f"{fname}_openems{_sfx}.zip", mime="application/zip", key="simx_oems",
                         help="script Python autonomo (non serve FeedLab): python -u sim_<feed>.py, poi carica "
                              "results.json nella scheda 🖥️ Full-wave openEMS")
    c[1].download_button(_T("⬇️ Macro CST a {el} (.zip)", el=f"{_antc['elev_deg']:g}°") if _antc else "⬇️ Macro CST (.zip)",
                         _sim_export.cst_zip(geo, bw, cells, nff, name=fname, dish=dish_pay, antc=_antc),
                         file_name=f"{fname}_cst{_sfx}.zip", mime="application/zip", key="simx_cst",
                         help="macro VBA: in un progetto vuoto CST, Home > Macros > Run Macro. Costruisce il modello "
                              "nella History List; il solutore lo avvii tu. Con la parabola c'è anche antc_feedlab.py: "
                              "T antenna e G/T all'elevazione scelta dal campo lontano esportato da CST")


with _tab("drawing"), contextlib.suppress(_Skip):
    _need()
    st.header("Disegno meccanico (PDF) e file per la produzione")
    geo = current_geometry()
    _plate_rf_sync(geo)
    mat = st.text_input("Materiale", f"{S.material}, interno lucidato Ra ≤ {materials.MATERIALS[S.material].rq_um} µm")
    name = st.text_input("Titolo", geometry.short_title(geometry.feed_name(geo.kind), S.f_ghz))
    _tol_rec = drawing.tolerance_mm(S.f_ghz)
    _tol = st.number_input(_T("Tolleranza generale di lavorazione ± (mm, consigliata {t:g} per {f:g} GHz)", t=_tol_rec, f=S.f_ghz),
                           min_value=0.005, max_value=1.0, value=float(_tol_rec), step=0.005, format="%.3f",
                           key=f"tol_general_{_tol_rec}",
                           help="scritta nel cartiglio del PDF del feed e della piastrina; i fori hanno le loro "
                                "tolleranze (filetti 6H, spine H7, passanti +0.1/0). Consigliata OE2IGL: ±0.1 mm sotto "
                                "30 GHz, ±0.05 sotto 55 GHz, ±0.02 sotto 80 GHz, ±0.01 oltre")
    if drawing.TOLERANCE.get("general") != _tol:
        drawing.TOLERANCE["general"] = _tol
        for _k in ("pdf", "plate_pdf"):
            S.pop(_k, None)
    base = WORK / f"{geo.kind}_{S.f_ghz:g}GHz".replace(".", "p")
    if getattr(geo, "mount", None) is not None:
        _m = geo.mount
        st.success(_T("Foratura della base attiva per la flangia {wg} {name}: {n} fori nel PDF (foglio della flangia), "
                      "nello STEP e nell'STL.", wg=_m.flange.wg, name=_m.flange.name, n=len(_m.feed_holes)))
    elif _X_WR and not isinstance(geo, geometry.RectHornGeometry):
        st.info(i18n.tr("Base del feed senza fori: scegli lo schema di montaggio nella scheda 🔩 Montaggio feed + "
                        "piastrina, poi rigenera STEP/STL."))
    elif getattr(geo, "coax_holes", None):
        _c = geo.coax
        st.success(_T("Fori del connettore {c} nella guida d'ingresso ({n} × foro centrale + 4 di fissaggio): nel PDF "
                      "(foglio dei fori), nello STEP e nell'STL. Si scelgono nella scheda Ingresso coassiale.",
                      c=_c.connector, n=len(geo.coax_holes)))
    fname = _filenames.pick(st, base.name, "feed")
    c1, c2, c3, c4 = st.columns(4, vertical_alignment="bottom")
    if c1.button("📄 Genera PDF"):
        tt = S.get("tol_table")
        pth = drawing.drawing_pdf(geo, base.with_suffix(".pdf"), mat, name,
                                  tolerances=tt[1] if tt and tt[0] == geo.kind else None)
        S["pdf"] = pth.read_bytes()
    if S.get("pdf"):
        c1.download_button("Scarica disegno PDF", S["pdf"], file_name=fname + ".pdf", mime="application/pdf")
    if c2.button("🧊 Genera STEP"):
        with st.spinner("OpenCascade…"):
            S["step"] = cad.export_step(geo, base.with_suffix(".step")).read_bytes()
    if S.get("step"):
        c2.download_button("Scarica .stp", S["step"], file_name=fname + ".stp", mime="model/step")
    if c3.button("🖨️ Genera STL"):
        S["stl"] = cad.export_stl(geo, base.with_suffix(".stl")).read_bytes()
    if S.get("stl"):
        c3.download_button("Scarica .stl", S["stl"], file_name=fname + ".stl", mime="model/stl")
    rep = {"feed": geo.kind, "f_ghz": S.f_ghz, "params_mm": geo.params,
           "dish": None if S.dish is None else S.dish.__dict__}
    c4.download_button("🧾 Parametri JSON", json.dumps(rep, indent=2, default=float), file_name=fname + ".json", mime="application/json")
    if S.get("pdf"):
        import base64
        b64 = base64.b64encode(S["pdf"]).decode()
        st.markdown(f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="620"></iframe>',
                    unsafe_allow_html=True)

# ---------------------------------------------------------------- 7 openEMS (optional deep analysis)
with _tab("openems"), contextlib.suppress(_Skip):
    _need()
    _g9 = current_geometry()
    _plate_rf_sync(_g9)
    _base9 = f"{_g9.kind}_{S.f_ghz:g}GHz".replace(".", "p")      # same file name as the Drawing tab
    _fname9 = _filenames.clean(S.get(f"fname_feed_{_base9}") or _base9, _base9)
    app_openems.render(S, _g9, polar_fig, feed_dish=lambda: _sim_export_section(_g9, _fname9))


# ---------------------------------------------------------------- 3 laboratory
@st.cache_data(show_spinner=False, max_entries=500)
def lab_eval(kind, f, sc_tuple, over_tuple, wall, fd_design=None):
    sc = explore.Scenario(*sc_tuple)
    return explore.evaluate(kind, f, sc, dict(over_tuple), wall, fd_design)


def _apply_lab_overrides(kind, over, base_vals):
    """on_click of «Applica l'ottimo / il progetto robusto»: runs before the widgets are drawn, the only moment
    Streamlit lets us move the lab sliders (assigning their keys afterwards raises and the optimum was lost)."""
    over = {k: float(v) for k, v in over.items() if k in base_vals}
    S.overrides[kind] = dict(over)
    for k, _, _ in explore.TUNABLE.get(kind, []):
        S[f"lab_{kind}_{k}"] = float(over.get(k, base_vals[k]))
    for k in [k for k in list(S.keys()) if str(k).startswith(f"in_{kind}_")]:   # Progetto feed shows the new values
        del S[k]
    for k in ("pdf", "step", "stl"):
        S.pop(k, None)
    S["_full_rerun"] = True               # called from a fragment: the other tabs must follow the new dimensions


@_fragment
def _lab_tools(kind, sc, lab_over, objective, _fdd, base, base_vals):
    """Sensitivity, automatic optimisation, tolerances and robust optimisation of the Laboratory. A fragment: their
    buttons and sliders rerun only this part of the page; applying an optimum reruns the whole page."""
    if S.pop("_full_rerun", False):
        _st.rerun()
    st.divider()
    st.subheader("🔬 Sensibilità: cosa succede variando ogni quota")
    if st.button("Calcola sensibilità (≈ 7 punti per quota)"):
        with st.spinner("Scansione…"):
            S["sens"] = (objective, explore.sensitivity(kind, S.f_ghz, sc, lab_over, objective, 7, S.wall, _fdd))
    if S.get("sens") and S["sens"][0] == objective:
        sens = S["sens"][1]
        cols = st.columns(len(sens))
        for col, (key, d) in zip(cols, sens.items()):
            R = d["rows"]
            fig = go.Figure()
            ylab = {"tx": "G (dBi)", "rx": "G/T (dB/K)", "eme": "G + G/T"}[objective]
            fig.add_trace(go.Scatter(x=R[:, 0], y=R[:, 1] - np.nanmax(R[:, 1]), name=ylab, mode="lines+markers"))
            if not np.all(np.isnan(R[:, 5])):
                fig.add_trace(go.Scatter(x=R[:, 0], y=R[:, 5], name="S11 dB", yaxis="y2", line=dict(dash="dot")))
            fig.add_vline(x=d["x0"], line_dash="dot")
            fig.update_layout(height=300, title=d["label"], xaxis_title="mm" if key != "alpha" else "°",
                              yaxis_title="dB dal max", yaxis2=dict(overlaying="y", side="right", title="S11"),
                              showlegend=False, margin=dict(t=40, b=30))
            col.plotly_chart(fig, width="stretch")
            ib = int(np.nanargmax(R[:, 1]))
            gain = R[ib, 1] - R[len(R) // 2, 1]
            col.caption(f"Migliore a {R[ib, 0]:.3f} ({100 * (R[ib, 0] / d['x0'] - 1):+.0f}%): {gain:+.2f} dB. "
                        f"Pendenza ≈ {np.nanmax(np.abs(np.diff(R[:, 1]) / np.diff(R[:, 0]))):.2f} dB/{'mm' if key != 'alpha' else '°'} "
                        f"→ tolleranza utile.")
    st.divider()
    st.subheader("🤖 Ottimizzazione automatica")
    keys = st.multiselect("Quote da ottimizzare", [k for k, _, _ in explore.TUNABLE[kind]],
                          default=[k for k, _, _ in explore.TUNABLE[kind]][:2],
                          format_func=lambda k: dict((a, b) for a, b, _ in explore.TUNABLE[kind])[k])
    c1, c2 = st.columns(2, vertical_alignment="bottom")
    nev = c1.slider("Valutazioni massime", 10, 120, 40)
    s11lim = c2.slider("S11 massimo accettato (dB)", -30, -10, -18)
    if st.button(f"Ottimizza per: {explore.OBJECTIVES[objective]}") and keys:
        bar = st.progress(0.0, "ottimizzazione…")
        over, res = explore.optimize(kind, S.f_ghz, sc, lab_over, objective, keys, nev, S.wall, _fdd,
                                     s11_limit_db=s11lim,
                                     progress=lambda i, n, v: bar.progress(min(i / n, 1.0), f"valutazione {i}/{n}"))
        S["opt"] = (over, res)
    if S.get("opt"):
        over, res = S["opt"]
        st.success(f"Ottimo trovato: Δ S/N {res.snr_delta(base, objective):+.2f} dB · η {100 * res.eta:.1f}% · "
                   f"G {res.gain_dbi:.2f} dBi · G/T {res.g_over_t:.2f} dB/K · S11 {res.s11_db if res.s11_db is None else round(res.s11_db, 1)} dB")
        st.write({k: f"{v:.3f} ({100 * (v / base_vals[k] - 1) if base_vals[k] else 0:+.1f}%)" for k, v in over.items()})
        st.button("Applica l'ottimo al progetto", on_click=_apply_lab_overrides, args=(kind, over, base_vals))

    # ------------------------------------------------ fabrication tolerances
    st.divider()
    st.subheader("🎯 Tolleranze di lavorazione e resa")
    if kind not in tolerance.TOL_KEYS:
        st.info("L'analisi di tolleranza usa il simulatore rapido a guida circolare: non disponibile per le trombe rettangolari e diagonali.")
    else:
        st.caption("Ogni quota lavorata varia dentro la sua tolleranza: FeedLab stima come si distribuiscono efficienza, "
                   "guadagno, G/T e S11 dei pezzi prodotti (Monte Carlo), quali quote sono critiche e quale tolleranza "
                   "serve davvero a ciascuna. Si analizza il progetto con le quote attuali del laboratorio.")
        c = st.columns(4, vertical_alignment="bottom")
        tol_in = c[0].number_input("Tolleranza di lavorazione ± (mm)", 0.001, 0.5, float(drawing.tolerance_mm(S.f_ghz)),
                                   0.005, format="%.3f", key="tol_mm")
        dist = c[1].selectbox("Distribuzione delle quote", ["uniform", "normal"], key="tol_dist",
                              format_func=lambda d: {"uniform": "Uniforme in ±t (prudente)",
                                                     "normal": "Normale, ±t = 3σ (CNC capace)"}[d])
        budget = c[2].number_input("Perdita ammessa (dB)", 0.01, 1.0, 0.1, 0.01, key="tol_budget",
                                   help="un pezzo è 'buono' se perde al massimo questo rispetto al nominale")
        s11t = c[3].slider("S11 massimo (dB)", -30, -10, -18, key="tol_s11")
        if st.button("🎲 Analizza tolleranze (≈ 20 simulazioni rapide)", key="tol_go"):
            bar = st.progress(0.0, "modello delle tolleranze…")
            rep = tolerance.analyse(kind, S.f_ghz, sc, lab_over, objective, tol_in, dist, 5000, 6, budget, s11t, S.wall, _fdd,
                                    progress=lambda i, n: bar.progress(min(i / n, 1.0), f"simulazione {i}/{n}"))
            bar.empty()
            S["tol"] = (kind, objective, rep)
        if S.get("tol") and S["tol"][0] == kind:
            rep = S["tol"][2]
            ylab = {"tx": "G", "rx": "G/T", "eme": "G + G/T"}[S["tol"][1]]
            so, se, ss = rep.stats["objective"], rep.stats["eta"], rep.stats["s11_db"]
            m = st.columns(4)
            m[0].metric("Resa", f"{100 * rep.yield_frac:.1f} %",
                        help=_T("pezzi con perdita ≤ {a} dB e S11 ≤ {b} dB", a=rep.spec['loss_budget_db'],
                                b=rep.spec['s11_limit_db']))
            m[1].metric(_T("Perdita media di {y}", y=ylab), f"{rep.nominal['objective'] - so['mean']:.3f} dB",
                        help=_T("dispersione σ = {s} dB", s=f"{so['std']:.3f}"))
            m[2].metric("Efficienza (5–95%)", f"{100 * se['p05']:.1f}–{100 * se['p95']:.1f} %")
            if not math.isnan(ss["p95"]):
                m[3].metric("S11 peggiore (95%)", f"{ss['p95']:.1f} dB")
            fig = go.Figure()
            fig.add_trace(go.Histogram(x=rep.samples["objective"] - rep.nominal["objective"], nbinsx=60,
                                       name=f"Δ {ylab} (dB)"))
            fig.add_vline(x=-rep.spec["loss_budget_db"], line_dash="dot")
            fig.update_layout(height=260, xaxis_title=_T("Δ {y} rispetto al nominale (dB)", y=ylab), yaxis_title=i18n.tr("pezzi"),
                              margin=dict(t=20, b=30), showlegend=False)
            st.plotly_chart(fig, width="stretch")
            st.markdown("**Quote critiche** (in ordine di importanza)")
            st.dataframe([{"Quota": cr["label"], "Nominale": f"{cr['nominal']:.3f} {cr['unit']}",
                           "Tolleranza analizzata": f"±{cr['tol_now']:.3f} {cr['unit']}",
                           "Quota di varianza": f"{100 * cr['share']:.0f} %",
                           f"Perdita a ±t (dB)": f"{cr['d_obj']:.3f}",
                           "ΔS11 a ±t (dB)": "" if math.isnan(cr["d_s11"]) else f"{cr['d_s11']:+.2f}",
                           "Tolleranza consigliata": f"±{cr['tol_ok']:g} {cr['unit']}"} for cr in rep.critical],
                         hide_index=True, width="stretch")
            ver = ", ".join(f"{m_} {v:.3g}" for m_, v in rep.verify)
            st.caption(f"{rep.n_runs} simulazioni rapide (modello quadratico + verifica diretta: scarto massimo {ver}). "
                       "Tolleranza consigliata: la più larga classe d'officina che mantiene la perdita di quella quota "
                       f"entro la sua parte del budget di {rep.spec['loss_budget_db']} dB. Il modello rapido non vede "
                       "parete esterna e bordo: per le quote critiche verifica con openEMS.")
            if st.button("📄 Usa queste tolleranze nel disegno PDF", key="tol_pdf"):
                S["tol_table"] = (kind, rep.critical)
                st.success("Le trovi nella tabella delle tolleranze del disegno (scheda Disegno & STEP).")
        st.markdown("**Ottimizzazione robusta**: cerca le quote che danno il miglior risultato *medio meno k·σ* dentro "
                    "le tolleranze, invece del picco nominale più stretto.")
        c = st.columns(3, vertical_alignment="bottom")
        rkeys = c[0].multiselect("Quote da ottimizzare", [k for k, _, _ in explore.TUNABLE[kind]],
                                 default=[k for k, _, _ in explore.TUNABLE[kind]][:2], key="rob_keys",
                                 format_func=lambda k: dict((a, b) for a, b, _ in explore.TUNABLE[kind])[k])
        ks = c[1].slider("k (σ)", 0.0, 3.0, 2.0, 0.5, key="rob_k", help="2 ≈ il 97% dei pezzi fa almeno così")
        rnev = c[2].slider("Valutazioni robuste", 6, 40, 16, key="rob_nev",
                           help="ognuna costa 2N+1 simulazioni rapide (≈ 0.5 s l'una)")
        if st.button("🛡️ Ottimizzazione robusta", key="rob_go") and rkeys:
            bar = st.progress(0.0, "ottimo nominale, poi ricerca robusta…")
            over_r, info = tolerance.robust_optimize(kind, S.f_ghz, sc, lab_over, objective, rkeys, tol_in, ks, rnev,
                                                     s11t, S.wall, _fdd,
                                                     progress=lambda i, n, v: bar.progress(min(i / n, 1.0), f"valutazione {i}/{n}"))
            bar.empty()
            S["ropt"] = (kind, over_r, info)
        if S.get("ropt") and S["ropt"][0] == kind:
            _, over_r, info = S["ropt"]
            ylab_r = {"tx": "G", "rx": "G/T", "eme": "G + G/T"}[objective]
            st.success(f"Progetto robusto: {ylab_r} nominale {info['objective']:.2f} · medio {info['mean']:.2f} ± {info['sd']:.3f} dB · "
                       f"garantito (media − k·σ) {info['score']:.2f} · η {100 * info['eta']:.1f}% · S11 {info['s11_db']:.1f} dB")
            st.write({k: f"{v:.3f} ({100 * (v / base_vals[k] - 1) if base_vals[k] else 0:+.1f}%)" for k, v in over_r.items() if k in base_vals})
            st.button("Applica il progetto robusto", key="rob_apply", on_click=_apply_lab_overrides,
                      args=(kind, over_r, base_vals))


with _tab("lab"), contextlib.suppress(_Skip):
    _need()
    st.header("Laboratorio: varia le quote e guarda cosa cambia")
    if "lab_ill_taper" not in S:
        S["lab_ill_taper"] = float(S.get("ill_taper", 10.0))
    _lt1, _lt2 = st.columns([2, 3])
    _lt1.slider("Taper al bordo (dB) — come nella Procedura guidata", 6.0, 25.0, step=0.5, key="lab_ill_taper",
                on_change=_sync_taper, args=("lab_ill_taper", "ill_taper"),
                help="lo stesso cursore della Procedura guidata: spostandolo il feed viene riprogettato per il nuovo "
                     "taper e tutte le simulazioni si aggiornano (l'illuminazione passa a 'Taper al bordo scelto da me')")
    _ii = S.get("ill_info")
    if _ii:
        _lt2.caption(_T("Illuminazione: {m} · taper al bordo {t:.1f} dB · feed progettato per f/D {fd:.3f} (parabola {f0:.3f})",
                        m=i18n.tr("taper scelto" if _ii[3] == "taper" else "automatica"), t=_ii[1], fd=_ii[0], f0=_ii[2]))
    kind = S.feed_kind
    if kind not in explore.TUNABLE:
        st.warning("Il laboratorio interattivo usa il simulatore rapido, che non sa calcolare i choke: qui funziona per "
                   "il W2IMU. Per VE4MA, Chaparral e KB2SA cambia le quote in 📐 Progetto feed e verificale con openEMS: "
                   "lo «sweep di un parametro» prova da solo più valori di arretramento, profondità e larghezza del "
                   "choke e Ø della tromba.")
    else:
        dish = S.dish or wizard.dish_from_prime(600, 0.6)
        lam = wavelength_mm(S.f_ghz)
        with st.expander("Scenario d'uso (parabola, ricevitore, cielo)", expanded=True):
            c = st.columns([1.7, 1, 1, 1, 1, 1], vertical_alignment="bottom")   # «Obiettivo» readable
            objective = c[0].selectbox("Obiettivo", list(explore.OBJECTIVES), format_func=lambda k: explore.OBJECTIVES[k],
                                       index=1)
            # keyed widgets: opening a project puts its scenario back here (project.apply)
            from feedlab import elevation as _elev
            _elev.prime(S, "lab_sc_elev")          # one working elevation: also the 3D dish + feed and the scripts
            elev = c[1].number_input("Elevazione (°)", 0, 90, step=1, key="lab_sc_elev", on_change=_elev.changed,
                                     args=(S, "lab_sc_elev"))
            nf = c[2].number_input("NF LNA (dB)", 0.1, 20.0, 1.0 if S.f_ghz < 30 else 3.0 if S.f_ghz < 80 else 8.0, 0.1,
                                   key="lab_sc_nf")
            line = c[3].number_input("Perdita linea (dB)", 0.0, 10.0, 0.1, 0.05, key="lab_sc_line",
                                     help="perdita della linea feed → LNA (RX) o PA → feed (TX)")
            rms = c[4].number_input("RMS superficie (mm)", 0.0, 3.0, float(min(dish.rms_mm or 0.1, 3.0)), 0.01,
                                    key="lab_sc_rms", help="dalla scheda Parabola; qui si può cambiare per il calcolo")
            azen = c[5].number_input("Att. zenitale (dB)", 0.0, 10.0, 0.1 if S.f_ghz < 20 else 0.3 if S.f_ghz < 60 else 1.0, 0.05,
                                     key="lab_sc_azen")
        from feedlab import rxchain as _rxc
        sc = explore.Scenario(dish.kind, dish.D_mm, dish.fD, max(elev, 1), noise.receiver_temp(nf), azen, 290.0, rms, line,
                              material=S.material, **_rxc.extras(dish, S.get("rx_chain"), S.get("coax_ports") or 1))
        S["lab_scenario"] = {"elev_deg": float(elev), "nf_db": float(nf), "line_loss_db": float(line),
                             "rms_mm": float(rms), "zenith_db": float(azen)}
        sc_t = tuple(sc.__dict__.values())
        _fdd = _fd_design()
        base_vals = explore.base_values(kind, S.f_ghz, _fdd, S.wall)
        cur_over = dict(S.overrides.get(kind, {}))
        start = {**base_vals, **cur_over}
        st.subheader("Quote del feed")
        cols = st.columns(len(explore.TUNABLE[kind]), vertical_alignment="bottom")
        lab_over = {}
        for col, (key, label, span) in zip(cols, explore.TUNABLE[kind]):
            x0 = base_vals[key]
            unit = "°" if key in ("alpha", "a1", "a2") else "mm"
            # a dimension that is 0 in the design (e.g. IZ0JNY second cone angle a2 = 0°): range 0…5 instead of 0…0
            lo, hi = (float(x0 * (1 - span)), float(x0 * (1 + span))) if abs(x0) > 1e-9 else (0.0, 5.0)
            v = col.slider(f"{label} ({unit})", lo, hi, float(np.clip(start[key], lo, hi)), (hi - lo) / 100,
                           format="%.3f", key=f"lab_{kind}_{key}",
                           help=f"progetto: {x0:.3f} {unit} = {x0 / lam:.3f} λ" if unit == "mm" else f"progetto: {x0:.2f}°")
            _pct = f"{100 * (v / x0 - 1):+.1f}%" if abs(x0) > 1e-9 else f"{v - x0:+.3f} {unit}"
            col.caption(f"{v / lam:.3f} λ · {_pct}" if unit == "mm" else _pct)
            if abs(v - x0) > 1e-9:
                lab_over[key] = v
        if kind == "iz0jny":
            g_lab = geometry.build(kind, S.f_ghz, fD=_fdd, wall=S.wall, **lab_over)
            p_lab = g_lab.params
            st.caption(_T("Coni: semiangolo 1 {a1:.2f}° → L1 {l1:.3f} mm · semiangolo 2 {a2:.2f}° → L2 {l2:.3f} mm "
                          "· lunghezza totale {L:.2f} mm (se cambi l'angolo, la lunghezza del cono segue; "
                          "l'angolo prevale sulla lunghezza)", a1=p_lab["cone1_half_deg"], l1=p_lab["L1"],
                          a2=p_lab["cone2_half_deg"], l2=p_lab["L2"], L=g_lab.z_aperture))
        elif any(k == "alpha" for k, _, _ in explore.TUNABLE[kind]):
            g_lab = geometry.build(kind, S.f_ghz, fD=_fdd, wall=S.wall, **lab_over)
            p_lab = g_lab.params
            st.caption(f"Flare: semiangolo {p_lab['flare_half_deg']:.2f}° → lunghezza flare {p_lab['flare_length']:.3f} mm "
                       f"({p_lab['flare_length'] / lam:.3f} λ), lunghezza totale {g_lab.z_aperture:.2f} mm")
        with st.spinner("Calcolo…"):
            base = lab_eval(kind, S.f_ghz, sc_t, tuple(sorted({}.items())), S.wall, _fdd)
            cur = lab_eval(kind, S.f_ghz, sc_t, tuple(sorted(lab_over.items())), S.wall, _fdd)
        st.subheader("Risultato rispetto al progetto di partenza")
        m = st.columns(4) + st.columns(4)   # two rows: with seven in a row the values were cut ("59.84 …")
        def met(col, lab, v, b, fmt, unit, better_up=True):
            d = v - b
            col.metric(lab, f"{fmt.format(v)} {unit}", None if abs(d) < 1e-9 else f"{d:+.2f}",
                       delta_color="normal" if better_up else "inverse")
        snr = cur.snr_delta(base, objective)
        st.caption(f"Perdita ohmica del feed ({S.material}): {cur.ohmic_db:.3f} dB → +{materials.noise_from_loss(cur.ohmic_db):.1f} K di rumore")
        if cur.tsys:
            _ts = cur.tsys
            st.caption(_T("**Tsys {s:.1f} K** = antenna {a0:.1f} K attenuata dalle perdite ({l:.2f} dB) → {a:.1f} K + rumore "
                          "delle perdite (feed + linea) {ln:.1f} K + preamplificatore {r:.1f} K (NF {nf:.2f} dB). "
                          "G/T = G − 10·log10(Tsys).", s=_ts["sys"], a0=_ts["t_ant"], l=_ts["loss_db"], a=_ts["ant"],
                          ln=_ts["line"], r=_ts["rx"], nf=nf))
            _extra = []
            if _ts.get("struts"):
                _extra.append(_T("supporti del feed: +{k:.1f} K in antenna, efficienza ×{e:.3f}", k=_ts["struts"],
                                 e=_ts["struts_eff"]))
            if _ts.get("leak"):
                _extra.append(_T("rete della parabola: passa {p:.2f}% della potenza (vede il terreno)", p=100 * _ts["leak"]))
            if _ts.get("iso"):
                _extra.append(_T("rumore della seconda sonda attraverso l'isolamento: +{k:.1f} K", k=_ts["iso"]))
            if _extra:
                st.caption(" · ".join(_extra) + " · " + i18n.tr("(si impostano nelle schede Parabola e Ingresso coassiale)"))
        m[0].metric("Δ S/N", f"{snr:+.2f} dB", help="TX: ΔG · RX: Δ(G/T) · EME: ΔG+Δ(G/T)")
        met(m[1], "Efficienza", 100 * cur.eta, 100 * base.eta, "{:.1f}", "%")
        met(m[2], "Guadagno", cur.gain_dbi, base.gain_dbi, "{:.2f}", "dBi")
        met(m[3], "G/T", cur.g_over_t, base.g_over_t, "{:.2f}", "dB/K")
        met(m[4], "T antenna", cur.t_ant, base.t_ant, "{:.1f}", "K", better_up=False)
        if cur.s11_db is not None:
            met(m[5], "S11", cur.s11_db, base.s11_db, "{:.1f}", "dB", better_up=False)
        met(m[6], "Taper bordo", cur.edge_taper_db, base.edge_taper_db, "{:.1f}", "dB")
        st.caption(f"Spillover {100 * cur.spill:.1f}% · illuminazione {100 * cur.illum:.1f}% · fase {100 * cur.phase:.1f}% · "
                   f"pol {100 * cur.pol:.1f}% · blocking {100 * cur.block:.1f}% · centro di fase {cur.pc_mm:+.2f} mm "
                   f"({'davanti' if cur.pc_mm > 0 else 'dentro'} all'apertura). Valori calcolati: sulla parabola reale "
                   "aspettarsi 12–15 punti di efficienza in meno, ma le DIFFERENZE tra varianti sono significative.")
        c1, c2 = st.columns(2)
        with c1:
            fig = polar_fig(cur.pattern, "Lobo: variante (pieno) vs progetto (tratteggio)", dish_fD=dish.fD)
            eb, hb = base.pattern.db()
            for v, col in ((eb, "#d62728"), (hb, "#1f77b4")):
                th = np.concatenate([-base.pattern.theta_deg[::-1], base.pattern.theta_deg])
                fig.add_trace(go.Scatterpolar(theta=th, r=np.clip(np.concatenate([v[::-1], v]), -40, 0) + 40,
                                              mode="lines", line=dict(color=col, dash="dash", width=1), showlegend=False))
            st.plotly_chart(fig, width="stretch")
        with c2:
            fds = np.arange(0.3, 1.4, 0.02)
            blk = 0.0
            fig = go.Figure()
            for res, name, dash in ((base, "progetto", "dash"), (cur, "variante", "solid")):
                ef = efficiency.efficiency_vs_fD(res.pattern, fds, blk)
                fig.add_trace(go.Scatter(x=fds, y=[100 * e.total for e in ef], name=f"η {name}", line=dict(dash=dash, width=3)))
                fig.add_trace(go.Scatter(x=fds, y=[100 * e.spillover for e in ef], name=f"spillover {name}",
                                         line=dict(dash=dash, width=1)))
            fig.add_vline(x=dish.fD, line_dash="dot", annotation_text="tua parabola")
            fig.update_layout(height=460, title="Efficienza vs f/D", xaxis_title="f/D", yaxis_title="%", yaxis_range=[30, 101],
                              xaxis=dict(dtick=0.1))
            st.plotly_chart(fig, width="stretch")
        st.subheader("💡 Consigli")
        for t in explore.advice(cur, base, sc, objective, kind, S.f_ghz):
            st.markdown("- " + t)
        _openems_hint(_big_changes(lab_over, base_vals))
        b1, b2, b3 = st.columns(3)
        if b1.button("✅ Applica queste quote al progetto", type="primary"):
            S.overrides[kind] = {**lab_over}
            st.success("Quote applicate: disegno, STEP e openEMS useranno la variante.")
        _lab_tools(kind, sc, lab_over, objective, _fdd, base, base_vals)


# ---------------------------------------------------------------- assembly: feed + matching plate → waveguide
# plotly's own wheel zoom off (see _wheel_js: the wheel scrolls the page, Ctrl + wheel zooms)
_NO_WHEEL = {"scrollZoom": False}


def _mesh_fig(v, f, title, height=430, eye=(1.4, -1.4, 0.9), far=True, holes=None, flip=False):
    """holes: optional holes3d.annotate(...) result: hole faces with a hover label (diameter, thread pitch),
    the tapped bores replaced by their coloured threads (plate and feed views of the mounting tab).
    flip: turned over (180° about x) after the holes are found in the part's own frame."""
    v, f = np.asarray(v), np.asarray(f)
    used = np.unique(f)                        # drop vertices no face uses: they would widen the axes and the fit
    if len(used) < len(v):
        remap = np.full(len(v), -1)
        remap[used] = np.arange(len(used))
        v, f = v[used], remap[f]
    from feedlab import view3d
    col = materials.color(S.get("material", ""))
    # smooth metal (fine mesh, smooth normals, light from the upper left) and the sharp edges as thin dark lines:
    # flat shading drew the facets of the horn as stripes and the holes were hard to see (Ivan, 2026-12-04)
    mk = lambda vv, ff, c=col, **kw: go.Mesh3d(x=vv[:, 0], y=vv[:, 1], z=vv[:, 2], i=ff[:, 0], j=ff[:, 1], k=ff[:, 2],
                                               **view3d.surface(vv, ff, c, eye, **kw))
    if holes is None:
        if flip:
            v = v * np.array([1.0, -1.0, -1.0])
        tr = [mk(v, f, hoverinfo="skip")]
    else:
        h = holes(v, f)
        if flip:
            v = v * np.array([1.0, -1.0, -1.0])
            h["threads"] = [(tv * np.array([1.0, -1.0, -1.0]), tf, c, tt) for tv, tf, c, tt in h["threads"]]
        lab = dict(hovertemplate="%{hovertext}<extra></extra>", hoverlabel=dict(bgcolor="white", font=dict(size=13)))
        tr = [mk(v, f[h["plain"]], hoverinfo="skip"), mk(v, f[h["hole"]], hovertext=h["text"], **lab)]
        tr += [mk(tv, tf, c, hovertext=[tt] * len(tv), **lab) for tv, tf, c, tt in h["threads"]]
    e = view3d.edge_trace(v, f)
    fig = go.Figure(tr + ([e] if e is not None else []))
    fig.update_layout(showlegend=False)
    if far:
        fig.update_layout(height=height, margin=dict(l=0, r=0, t=40, b=0), title=title,
                          scene=dict(aspectmode="data", xaxis_title="x mm", yaxis_title="y mm", zaxis_title="z mm",
                                     camera=dict(eye=dict(x=eye[0], y=eye[1], z=eye[2]))))
        return _far(fig)
    # camera fitted to the part: 90 % of the frame, whole (frame ≈ 0.9 : 1, half a 1500 px window: on wider
    # screens the frame is wider and the part stays whole, a little narrower than 90 %)
    from feedlab import view3d
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=40, b=0), title=title,
                      # no axes: their titles and ticks lie outside the part and were cut at the frame edge
                      scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False))
    view3d.fit(fig, eye, ratio=0.9)
    return fig


def _section_card(mounting, scheme, screw=""):
    """Cross-section sketch of the mounting scheme in a small framed card: centred, at most 600 px wide whatever
    the screen (stretched to the column it was huge on wide monitors), with its note as a small caption."""
    import base64
    import io as _io

    fig = mounting.section_fig(scheme, i18n.tr, screw, notes=False)
    buf = _io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, facecolor="white")
    b64 = base64.b64encode(buf.getvalue()).decode()
    note = html.escape(" · ".join(mounting.section_notes(scheme, i18n.tr)))
    title = html.escape(i18n.tr("Sezione dello schema (non in scala)"))
    with st.container(border=True):
        st.markdown(f'<div style="text-align:center">'
                    f'<div style="font-size:0.8rem;color:#6b7785;margin-bottom:4px">{title}</div>'
                    f'<img src="data:image/png;base64,{b64}" style="width:100%;max-width:600px;height:auto"/>'
                    f'<div style="font-size:0.8rem;color:#6b7785;max-width:600px;margin:6px auto 0">{note}</div></div>',
                    unsafe_allow_html=True)


def _assembly_detail(plv, gfeed, system=None):
    """3D detail of the mating faces: waveguide flange | plate | feed base cut through the holes, with screws,
    threads and hole axes, and the hole-by-hole check that the three parts match."""
    from feedlab import assembly3d
    st.subheader("🔍 Dettaglio 3D dell'accoppiamento piastrina – feed")
    st.caption("Flangia della guida, piastrina e base del feed montate e tagliate a metà attraverso i fori. Filettature "
               "dei fori e viti sono disegnate col passo vero: in arancione (viti grigie) quelle che fissano feed e "
               "piastrina alla guida d'onda esterna, in magenta (viti viola) quelle che tengono la piastrina sul feed. "
               "Gli assi tratteggiati attraversano tutti i pezzi, così si vede subito se un foro non coincide. "
               "Trascina per ruotare; Ctrl + rotella (⌘ + rotella su Mac) per ingrandire.")
    cuts = assembly3d.cut_angles(plv)
    # two rows: with five controls in one row the toggle labels were cut («Screws and …», «See-through p…»)
    c1, c4 = st.columns([1.9, 1.6], vertical_alignment="bottom")
    c2, c5, c3 = st.columns(3, vertical_alignment="bottom")
    cut_lab = c1.selectbox("Sezione", list(cuts) + ["Nessuna sezione (pezzi interi)"], key="asm_cut")
    screws = c2.toggle("Viti e pin", True, key="asm_screws",
                       help="spegnile per vedere le filettature interne dei fori")
    transp = c5.toggle("Pezzi trasparenti", True, key="asm_transp",
                       help="viti, teste e lamature si vedono dentro flangia, piastrina e base del feed")
    guide = c3.toggle("Flangia della guida", True, key="asm_guide")
    explode = c4.slider("Pezzi separati (esploso, mm)", 0.0, 20.0, 0.0, 1.0, key="asm_explode")
    below = st.radio("Punto di vista", [False, True], horizontal=True, key="asm_below",
                     format_func=lambda b: "Da sotto (lato guida: lamature della piastrina)" if b else "Dall'alto",
                     help="la vista si può sempre ruotare col mouse (trascina) e ingrandire con Ctrl + rotella (⌘ + rotella su Mac)")
    try:
        # cut-away detail and, beside it, the same assembly whole (not cut, light mesh: smooth to rotate), same scale
        kw = dict(screws=screws, guide=guide, explode=explode, feed_color=materials.color(S.get("material", "")),
                  below=below, frame_w=520)
        fig, fig_w = assembly3d.assembly_pair(plv, gfeed, cut=cuts.get(cut_lab), transparent=transp, **kw)
        d1, d2 = st.columns(2, gap="medium")
        d1.caption("Spaccato")
        d1.plotly_chart(fig, width="stretch", config=_NO_WHEEL)
        d2.caption("Feed + piastrina montati, interi")
        d2.plotly_chart(fig_w, width="stretch", config=_NO_WHEEL)
    except Exception as ex_:
        _diag.log_exc("assembly 3D view")
        st.caption(_T("Vista 3D non disponibile: {e}", e=ex_))
        return
    rows, worst, problems = assembly3d.hole_check(plv, gfeed, system)
    if not rows:
        st.caption("Nessun foro da confrontare: scegli uno schema di montaggio con i fori.")
        return
    if problems:
        st.error(_T("Fori da controllare: {p}.", p="; ".join(i18n.tr(p_) for p_ in dict.fromkeys(problems))))
    else:
        st.success(_T("I {n} fori coincidono in flangia della guida, piastrina e base del feed "
                      "(scarto massimo {d:.3f} mm) e ogni vite passa nei fori passanti.", n=len(rows), d=worst))
    st.dataframe(rows, hide_index=True, width="stretch")


def _hole_caption(dia, screw, system, wg=None):
    """Which screw a through hole is for; with UNC screws the standard inch drill it becomes (Ivan: the app is in mm,
    holes get both units only with UNC screws, and must be drillable with a standard inch drill)."""
    if not dia:
        return
    if system == "imperial":
        n, i, mm = flanges.clear_drill_in(dia, wg)
        st.caption(_T('Ø{d:.2f} mm → punta {n} ({i:.3f}" / {m:.2f} mm) · foro passante per viti {s}',
                      d=dia, n=n, i=i, m=mm, s=screw))
    else:
        st.caption(_T("Ø{d:.2f} mm · foro passante per viti {s}", d=dia, s=screw))


def _production_check(plv, gfeed, system):
    """«Ready for production»: one verdict and, for every point, what was checked or the problem and its fix."""
    from feedlab import production
    items = production.check(plv, gfeed, i18n.tr, inch=system == "imperial")
    if not items:
        S.pop("production_check", None)
        return
    v = production.verdict(items)
    S["production_check"] = {"cfg": S.get("mount_cfg"), "verdict": v,
                             "items": [{"title": i.title, "status": i.status, "checked": i.checked,
                                        "problems": i.problems} for i in items]}
    # behind a button (Ivan, 2026-12-04): the result stays in the session (and in the assembly PDF) even when hidden;
    # once opened it follows every change until «Hide» is pressed
    if not S.get("mfg_check_open"):
        if st.button("🛠️ Verifica la fattibilità meccanica", key="mfg_check_btn", type="primary",
                     help="controlla fori, viti, filetti, teste, pareti, lamature e interno RF prima di produrre"):
            S["mfg_check_open"] = True
            st.rerun()
        return
    with st.container(border=True):
        h1, h2 = st.columns([5, 1], vertical_alignment="center")
        h1.subheader("🛠️ Fattibilità meccanica: pronto per la produzione?")
        if h2.button("Nascondi", key="mfg_check_hide"):
            S["mfg_check_open"] = False
            st.rerun()
        n_bad = sum(lv == "fail" for i in items for lv, _, _ in i.problems)
        n_warn = sum(lv == "warn" for i in items for lv, _, _ in i.problems)
        if v == "ok":
            st.success(_T("Pronto per la produzione: {n} controlli superati (fori, viti, filetti, teste, pareti, lamature, "
                          "interno RF).", n=len(items)))
        elif v == "warn":
            st.warning(_T("Si può produrre, ma guarda l'avviso qui sotto.") if n_warn == 1 else
                       _T("Si può produrre, ma guarda {n} avvisi qui sotto.", n=n_warn))
        else:                                       # red box drawn by hand: st.error is kept for real app errors
            st.markdown('<div style="background:#fdecec;color:#a61e1e;border-radius:0.5rem;padding:0.8rem 1rem;'
                        'margin-bottom:0.6rem">' + html.escape(_T("Non ancora pronto per la produzione: {p}, con la correzione suggerita.",
                                                                    p=(_T("1 problema da correggere") if n_bad == 1 else
                                                                       _T("{n} problemi da correggere", n=n_bad)) +
                                                                    ("" if not n_warn else " " + (_T("e 1 avviso") if n_warn == 1
                                                                     else _T("e {n} avvisi", n=n_warn))))) +
                        "</div>", unsafe_allow_html=True)
        icon = {"ok": "✅", "warn": "⚠️", "fail": "❌"}
        for it_ in items:
            with st.expander(f"{icon[it_.status]} {i18n.tr(it_.title)}", expanded=it_.status != "ok"):
                for lv, prob, fix in it_.problems:
                    st.markdown(f"{'❌' if lv == 'fail' else '⚠️'} **{prob}**  \n➜ *{i18n.tr('Correzione')}:* {fix}")
                if it_.checked:
                    st.markdown("\n".join(f"- {c}" for c in it_.checked))
        st.caption("Soglie: fori coassiali entro 0.01 mm · gioco nei fori passanti ≥ 0.05 mm · filetto ≥ 1 × d "
                   "(sotto 0.6 × d si spana) · metallo ≥ 0.8 mm verso il bordo, ≥ 0.6 mm tra due fori, ≥ 0.8 mm verso la "
                   "guida circolare e sotto i fori ciechi · lamatura < 70 % dello spessore della piastrina (a 24 GHz almeno 1 mm sotto la testa).")


def _quote_section(geo):
    """FeedLab LSCX: indicative cost of the feed (tube + laser-cut sheet + rolling + joints, from the geometry), the
    package for a real quote (STEP, DXF of the sheet blanks, parts list) and the online workshops to send it to.
    Nothing is uploaded by FeedLab (Ivan, 2026-12-05: «una lista di officine come su FeedLab e stima dei prezzi»;
    «molte sono lamiere tagliate come i setti»)."""
    from feedlab import cnc_services, costing
    from feedlab import report as _rep
    with st.container(border=True):
        st.subheader("💶 Quanto costa farlo? STIMA del prezzo e preventivo")
        st.caption("Stima calcolata da FeedLab sulle quote del feed: tubo tagliato e sfacciato al tornio, lamiera "
                   "tagliata al laser (fondo, anelli, cono), lamiera calandrata dove il tubo commerciale non basta, "
                   "giunzioni e fori del connettore. Per il prezzo vero carica il pacchetto qui sotto sul sito di "
                   "un'officina: FeedLab non invia nessun file.")
        try:
            est = {q: costing.estimate(geo, q, S.material) for q in (1, 10)}
        except Exception as ex_:
            _diag.log_exc("cost estimate")
            est = None
            st.caption(_T("Stima non disponibile: {e}", e=ex_))
        if est is not None:
            def eur(x):
                return f"{costing.round_eur(x)} €"

            def lab(r):
                name, _proc, _vals, extra = r
                if _proc == "joint":
                    return _T(name, j=i18n.tr(costing.joining(S.material)), m=extra)
                if _proc == "print":
                    return _T(name, n=extra)
                return i18n.tr(name)
            lv_ = (("asia", "Asia"), ("europe", "Europa"), ("usa", "USA"))
            th = 'style="padding:6px 14px;text-align:center;border-bottom:1px solid rgba(128,128,128,.35)"'
            td = 'style="padding:6px 14px;text-align:center"'
            tl = 'style="padding:6px 14px;text-align:left"'
            head1 = f"<th {th}></th>" + "".join(f'<th colspan="2" {th}>{i18n.tr(n)}</th>' for _, n in lv_)
            head2 = f"<th {th}></th>" + "".join(f"<th {th}>{i18n.tr('1 feed')}</th><th {th}>{i18n.tr('10 feed (cad.)')}</th>"
                                               for _ in lv_)
            body = ""
            for i, r in enumerate(est[1].rows):
                body += f"<tr><td {tl}>{html.escape(lab(r))}</td>" + "".join(
                    f"<td {td}>{eur(est[q].rows[i][2][lv])}</td>" for lv, _ in lv_ for q in (1, 10)) + "</tr>"
            body += (f'<tr style="font-weight:600;border-top:1px solid rgba(128,128,128,.35)"><td {tl}>'
                     f"{html.escape(i18n.tr('Totale per un feed'))}</td>" + "".join(
                         f"<td {td}>{eur(est[q].total[lv][1])}</td>" for lv, _ in lv_ for q in (1, 10)) + "</tr>")
            if est[1].diy:              # only the cut parts: the user rolls, rivets or solders (Ivan: «prezzo alto?»)
                body += (f"<tr><td {tl}>{html.escape(i18n.tr('Fai da te: tubo e lamiere già tagliati, calandri e rivetti o stagni tu'))}"
                         "</td>" + "".join(f"<td {td}>{eur(est[q].diy[lv])}</td>" for lv, _ in lv_ for q in (1, 10)) +
                         "</tr>")
            _st.markdown(f'<table style="border-collapse:collapse;margin:0.4rem 0 0.2rem 0"><thead><tr>{head1}</tr>'
                         f"<tr>{head2}</tr></thead><tbody>{body}</tbody></table>", unsafe_allow_html=True)
            st.warning("⚠️ **È solo una STIMA** (circa ±40 %), non un preventivo: il prezzo vero lo dà l'officina "
                       "quando carichi il pacchetto. IVA e spedizione escluse.")
            if costing.material_class(S.material) is None:
                st.caption("Feed stampato in 3D: prezzo della sola stampa, a pezzi se il feed supera il piano della "
                           "stampante. La metallizzazione (vernice al rame o elettrodeposizione) è a parte.")
            else:
                st.caption("Calandratura e saldatura dei cilindri larghi e del cono: pochi siti le prezzano subito, "
                           "spesso serve una richiesta o un'officina vicina. Al posto della saldatura vanno bene anche "
                           "rivetti o viti, purché il contatto elettrico sia continuo lungo tutta la giunzione.")
            if costing.plated(S.material):
                st.caption("Argentatura stimata in base alla superficie: chiedila esplicitamente.")
        _st.markdown("**📦 " + i18n.tr("Pacchetto per il preventivo") + "** — " +
                     i18n.tr("lo STEP del feed, il DXF delle lamiere da tagliare al laser e la distinta dei pezzi (CSV)."))
        k1, k2, _k3 = st.columns([3, 2, 2], vertical_alignment="bottom")
        _sig = (S.feed_kind, S.f_ghz, S.material, repr(geo.params))
        if k1.button("📦 Prepara il pacchetto (STEP + DXF + CSV)", key="quote_pack"):
            with st.spinner("OpenCascade…"):
                wdir = WORK / "outputs"
                wdir.mkdir(exist_ok=True)
                base = f"FeedLab_{S.feed_kind}_{S.f_ghz:.3f}GHz"
                _en = i18n.get_lang() == "en"
                files = {f"{base}.stp": cad.export_step(geo, wdir / "feed_quote.step").read_bytes(),
                         f"{base}_{'sheet_blanks' if _en else 'lamiere'}.dxf": costing.blanks_dxf(geo, i18n.tr),
                         f"{base}_{'parts' if _en else 'distinta'}.csv": costing.cut_list_csv(geo, S.material, i18n.tr)}
                S["quote_zip"] = (_sig, _rep.zip_all(files))
        if S.get("quote_zip") and S["quote_zip"][0] == _sig:
            k2.download_button("⬇️ Scarica il pacchetto (ZIP)", S["quote_zip"][1],
                               file_name=f"FeedLab_{'quote' if i18n.get_lang() == 'en' else 'preventivo'}_{S.f_ghz:g}GHz.zip",
                               mime="application/zip", key="quote_zip_dl")
        with st.expander("🌍 Officine online: carica il pacchetto e ricevi il preventivo", expanded=False):
            lang = i18n.get_lang()
            st.caption("Solo servizi online, controllati il 5/12/2026. Per le lamiere carica il DXF, per i tubi e la "
                       "tornitura lo STEP. Nessun accordo commerciale con FeedLab.")
            for proc, p_it, p_en in cnc_services.PROCESSES:
                _st.markdown(f"#### {p_en if lang == 'en' else p_it}")
                cols = st.columns(len(cnc_services.REGIONS))
                for col, (reg, it_, en_) in zip(cols, cnc_services.REGIONS):
                    items = cnc_services.by_region(reg, lang, proc)
                    if items:
                        col.markdown(f"**{en_ if lang == 'en' else it_}**  \n" +
                                     "  \n".join("• " + cnc_services.line(s_, lang) for s_ in items))


def _adv_tabs_css():
    """Sub-menu tabs of the advanced mounting options: big bold titles on a tinted tab, well visible (Ivan)."""
    _st.markdown("""<style>
.st-key-adv_mount_box [data-testid="stTab"] {background:#eef2f7;border:1px solid #c9d3df;border-bottom:none;
  border-radius:8px 8px 0 0;padding:8px 16px !important;margin-right:6px}
.st-key-adv_mount_box [data-testid="stTab"] p {font-size:1.02rem !important;font-weight:700}
.st-key-adv_mount_box [data-testid="stTab"][aria-selected="true"] {background:#fff1e0;border-color:#f08c2e;
  box-shadow:inset 0 -3px 0 #f08c2e}
@media (prefers-color-scheme: dark) {
  .st-key-adv_mount_box [data-testid="stTab"] {background:#1d2430;border-color:#3a4555}
  .st-key-adv_mount_box [data-testid="stTab"][aria-selected="true"] {background:#3a2a18;border-color:#f08c2e}}
</style>""", unsafe_allow_html=True)

def _choice_cols():
    """Choice on the left, its small sketches on the right: the menu stays short (Ivan, 2026-12-04)."""
    return st.columns([1.15, 1], vertical_alignment="center")

def _mini(mm, options, selected, note="", where=None):
    """Row of small sketches beside a choice (mount_minis.cards), labels translated."""
    (where or _st).markdown(mm.cards([(k, i18n.tr(lab), svg) for k, lab, svg in options], selected,
                          i18n.tr(note) if note else ""), unsafe_allow_html=True)

def _quote_files(plv, gfeed) -> dict[str, bytes]:
    """The files a workshop needs for the quote: STEP of feed and plate (the whole production) and the two PDF
    drawings (the tapped holes). Generated now when the other tabs have not made them yet."""
    f_ = S.f_ghz
    fbase = WORK / f"{gfeed.kind}_{f_:g}GHz".replace(".", "p")
    pbase = WORK / f"plate_{plv.wg}_{f_:g}GHz_{plv.polarization}".replace(".", "p")
    fname = _filenames.clean(S.get(f"fname_feed_{fbase.name}"), fbase.name)
    pname = _filenames.clean(S.get(f"fname_plate_{pbase.name}"), pbase.name)
    if not S.get("step"):
        S["step"] = cad.export_step(gfeed, fbase.with_suffix(".step")).read_bytes()
    if not S.get("pdf"):
        mat = i18n.tr(f"{S.material}, interno lucidato Ra ≤ {materials.MATERIALS[S.material].rq_um} µm")
        tt = S.get("tol_table")
        S["pdf"] = drawing.drawing_pdf(gfeed, fbase.with_suffix(".pdf"), mat,
                                       geometry.short_title(geometry.FEED_TYPES[gfeed.kind], f_),
                                       tolerances=tt[1] if tt and tt[0] == gfeed.kind else None).read_bytes()
    if not S.get("plate_step"):
        S["plate_step"] = Path(plate.export_step(plv, pbase.with_suffix(".step"))).read_bytes()
    if not S.get("plate_pdf"):
        S["plate_pdf"] = Path(plate.drawing_pdf(plv, pbase.with_suffix(".pdf"), S.material)).read_bytes()
    return {f"{fname}.stp": S["step"], f"{pname}.stp": S["plate_step"],
            f"{fname}.pdf": S["pdf"], f"{pname}.pdf": S["plate_pdf"]}

_QUOTE_PARTS: list = []        # [plate, feed, screw system] of the Assembly tab (3 cm, WR output), for Project outputs

def _quote_section_cnc(plv, gfeed):
    """Indicative CNC cost of feed + plate (offline, from the 3D model), the package for a real quote and the
    online workshops to send it to. Nothing is uploaded by FeedLab (Ivan, 2026-12-04: no service names in the
    estimate, only suggested sites with their location)."""
    from feedlab import cnc_services, costing_cnc as costing
    from feedlab import report as _rep
    with st.container(border=True):
        st.subheader("💶 Quanto costa farlo? STIMA del prezzo e preventivo")
        st.caption("Stima calcolata da FeedLab sul modello 3D. Per il prezzo vero carica il pacchetto qui sotto sul sito "
                   "di un'officina: FeedLab non invia nessun file.")
        tol = drawing.general_tolerance(S.f_ghz)
        try:
            v, f = cad.mesh(gfeed)
            pv, pf = plate.mesh(plv)
            parts = [costing.part_from_mesh("Feed", v, f, True, gfeed.mount.feed_holes if gfeed.mount else None),
                     costing.part_from_mesh("Piastrina λ/4", pv, pf, plv.shape == "round",
                                            plv.mount.plate_holes if plv.mount else None)]
            # one piece and ten pieces side by side (Ivan, 2026-12-04: «una fascia di prezzo per 10 pezzi»)
            est = {q: costing.estimate(parts, q, tol, S.material) for q in (1, 10)}
            if est[1] is None:
                est = None
        except Exception as ex_:
            _diag.log_exc("cost estimate")
            est, parts = None, []
            st.caption(_T("Stima non disponibile: {e}", e=ex_))
        if est is None and parts:
            st.info("Stima non disponibile per i pezzi stampati in 3D: scegli un metallo nella barra laterale.")
        elif est is not None:
            # one table, grouped headers: Asia | Europe, each with 1 piece and 10 pieces (price each); one indicative
            # figure per cell (Ivan, 2026-12-04: «dai solo 1 cifra», «è confuso», «metti meglio tabella»)
            def eur(x):
                return f"{costing.round_eur(x)} €"
            lv_ = (("asia", "Asia"), ("europe", "Europa"), ("usa", "USA"))
            th = 'style="padding:6px 14px;text-align:center;border-bottom:1px solid rgba(128,128,128,.35)"'
            td = 'style="padding:6px 14px;text-align:center"'
            tl = 'style="padding:6px 14px;text-align:left"'
            head1 = f"<th {th}></th>" + "".join(f'<th colspan="2" {th}>{i18n.tr(n)}</th>' for _, n in lv_)
            head2 = f"<th {th}></th>" + "".join(f"<th {th}>{i18n.tr('1 pezzo')}</th><th {th}>{i18n.tr('10 pezzi (cad.)')}</th>"
                                               for _ in lv_)
            body = ""
            for i, p in enumerate(parts):
                body += f"<tr><td {tl}>{html.escape(i18n.tr(p.name))}</td>" + "".join(
                    f"<td {td}>{eur(est[q].parts[i][1][lv][1])}</td>" for lv, _ in lv_ for q in (1, 10)) + "</tr>"
            body += (f'<tr style="font-weight:600;border-top:1px solid rgba(128,128,128,.35)"><td {tl}>'
                     f"{html.escape(i18n.tr('Totale feed + piastrina'))}</td>" + "".join(
                         f"<td {td}>{eur(est[q].total[lv][1] / q)}</td>" for lv, _ in lv_ for q in (1, 10)) + "</tr>")
            _st.markdown(f'<table style="border-collapse:collapse;margin:0.4rem 0 0.2rem 0"><thead><tr>{head1}</tr>'
                         f"<tr>{head2}</tr></thead><tbody>{body}</tbody></table>", unsafe_allow_html=True)
            st.warning("⚠️ **È solo una STIMA**, non un preventivo: il prezzo vero lo dà l'officina quando carichi "
                       "il pacchetto. IVA e spedizione escluse.")
            if tol <= 0.02:
                # already translated by _T: through the wrapper «quote» would become «dimensions»
                _st.warning(_T("Tolleranza ±{t:g} mm: non tutte le officine online la garantiscono; scrivila nella "
                              "richiesta e controlla che sia confermata nel preventivo.", t=tol))
            if costing.plated(S.material):
                st.caption("Argentatura/doratura stimata a parte per ogni pezzo: chiedila esplicitamente.")
        _st.markdown("**📦 " + i18n.tr("Pacchetto per il preventivo") + "** — " +   # translated here: the wrapper turned «quote» into «dimensions»
                    i18n.tr("gli STEP di feed e piastrina per tutta la lavorazione e i due PDF per i fori filettati."))
        def _sig():                  # the package follows the drawings: any change to the design drops them
            return tuple(id(S.get(k_)) for k_ in ("step", "pdf", "plate_step", "plate_pdf"))
        k1, k2, _k3 = st.columns([1, 1, 2], vertical_alignment="bottom")
        if k1.button("📦 Prepara il pacchetto (STEP + PDF)", key="quote_pack"):
            with st.spinner("OpenCascade…"):
                _z = _rep.zip_all(_quote_files(plv, gfeed))
                S["quote_zip"] = (_sig(), _z)
        if S.get("quote_zip") and S["quote_zip"][0] == _sig():
            k2.download_button("⬇️ Scarica il pacchetto (ZIP)", S["quote_zip"][1],
                               file_name=f"FeedLab_{'quote' if i18n.get_lang() == 'en' else 'preventivo'}_{S.f_ghz:g}GHz.zip",
                               mime="application/zip", key="quote_zip_dl")
        with st.expander("🌍 Officine CNC online: carica il pacchetto e ricevi il preventivo", expanded=False):
            lang = i18n.get_lang()
            st.caption("Solo servizi online: carichi i file e il prezzo compare sul sito. Tutti accettano i file STEP; "
                       "allega anche i PDF per i fori filettati. Nessun accordo commerciale con FeedLab.")
            for reg, it_, en_ in cnc_services.REGIONS:
                _st.markdown(f"**{en_ if lang == 'en' else it_}**  \n" +   # already in the right language (see above)
                            "  \n".join("• " + cnc_services.line(s_, lang) for s_ in cnc_services.by_region(reg, lang, "cnc")))


def _screw_advice(plv, gfeed, d, system):
    """Recommended screws with their commercial length (the same ones drawn in the 3D detail), for every scheme."""
    from feedlab import assembly3d
    if plv.mount is None or getattr(gfeed, "mount", None) is None:
        return
    stk = assembly3d.stack(plv, gfeed)
    fm = stk["fm"]
    std = "ASME B18.3" if system == "imperial" else "ISO 4762"
    G = stk["guide"]["G"] if stk["guide"] else 0.0
    lines = []
    fl = next((sc for sc in stk["screws"] if sc.role == "flange"), None)
    if fl is not None:
        std = "ASME B18.3" if "UNC" in fl.name else "ISO 4762"     # a UNC screw can be chosen with metric too
        n = sum(sc.role == "flange" for sc in stk["screws"])
        gl = stk.get("guide_screw")
        where = {"feed": "viti dal lato del feed → flangia della guida: {n} × {s} a brugola ({std}), filetto nella flangia della guida {e:.1f} mm",
                 "guide": ("guida → base del feed: {n} × {s} a brugola ({std}), filetto nella base {e:.1f} mm"
                           if fm.base_holes == "tap" else
                           "guida → piastrina: {n} × {s} a brugola ({std}), filetto nella piastrina {e:.1f} mm")}[fl.shift]
        if gl is None:
            st.warning(_T("Viti {s}: nessuna lunghezza commerciale va bene con questi spessori (flangia della guida {g:.1f} mm): "
                          "cambia lo spessore della base o della flangia, o scegli i fori passanti di sfogo.", s=fl.name, g=G))
        else:
            # nominal length in mm (the 3D screw is drawn shorter by the washer: 5/16" showed as «7.1 mm»)
            _sdes = f"{fl.designation} ({gl[0]:.1f} mm)" if '"' in (fl.length or "") else fl.designation
            lines.append(_T(where, n=n, s=_sdes, std=std, e=gl[2]) +
                         (_T(", con una rondella piana di {w} sotto la testa" if gl[3] <= flanges_mod.WASHER_T.get(fl.name, 0.5) + 1e-6
                             else ", con rondelle piane per {w} sotto la testa", w=f"{gl[3]:.2f} mm")
                          if len(gl) > 3 and gl[3] else ""))
    ps = next((sc for sc in stk["screws"] if sc.role == "plate"), None)
    if ps is not None and fm.screw_len_label:
        lines.append(_T("piastrina → feed: 4 × {s} ({std}), nella base del feed {e:.1f} mm", s=ps.designation_both,
                        std=("ASME B18.6.3" if system == "imperial" else "ISO 7046") if fm.plate_head == "flat" else
                        ("ASME B18.6.3" if system == "imperial" else "ISO 7045") if fm.plate_head == "pan" else std,
                        e=fm.screw_in))
    if lines:
        st.info(i18n.tr("Viti consigliate (lunghezze commerciali, spessore della flangia della guida {g:.1f} mm):").format(g=G)
                + "\n\n" + "\n".join("- " + x for x in lines))


def _rx_chain_section(geo, lau):
    """Feed struts, isolation between the two probes and the cable from the probe to the LNA: what they cost in
    G/T (feedlab.rxchain; KB2SA, «High performance 1.9m station for 23cm EME», 2024)."""
    from feedlab import rxchain as _rxc
    dish = S.dish or wizard.dish_from_prime(600, 0.6)
    lam = wavelength_mm(S.f_ghz)
    st.divider()
    st.subheader("Supporti del feed e isolamento delle sonde (per il G/T)")
    st.caption("I supporti del feed fanno ombra sulla parabola e riflettono un po' di rumore del terreno; con due "
               "sonde, il carico (o la linea TX) dell'altra porta entra in ricezione attenuato dall'isolamento. "
               "FeedLab li mette nel G/T del Laboratorio, dell'analisi openEMS e del file di progetto.")
    _d = {**_rxc.default_chain(dish.kind), **(S.get("rx_chain") or {})}
    for k_ in ("struts_n", "strut_w_mm", "strut_mat", "iso_db"):
        S.setdefault(f"rxc_{k_}", _d[k_])
    q = st.columns(4, vertical_alignment="bottom")
    n_ = q[0].number_input("Supporti (n.)", 0, 8, step=1, key="rxc_struts_n",
                           help="0 = nessuno (feed sostenuto dal centro, o braccio dell'offset fuori dal fascio)")
    w_ = q[1].number_input("Larghezza dei supporti (mm)", 0.0, 200.0, step=1.0, key="rxc_strut_w_mm",
                           help="Ø del tubo, o il lato visto dalla parabola")
    _mats = {"metal": i18n.tr("metallo"), "fiberglass": i18n.tr("vetroresina"), "none": i18n.tr("nessuno")}
    m_ = q[2].selectbox("Materiale", list(_mats), format_func=lambda k: _mats[k], key="rxc_strut_mat")
    iso_ = q[3].number_input("Isolamento tra le sonde (dB)", 5.0, 60.0, step=1.0, key="rxc_iso_db",
                             disabled=lau.ports != 2, help="si usa solo con 2 sonde; si misura con un VNA tra le due porte")
    stx = _rxc.Struts(int(n_), float(w_), m_)
    eff_db = 10 * math.log10(max(stx.efficiency(dish.D_mm), 1e-9))
    rows = [(i18n.tr("Ombra dei supporti sulla parabola"), f"{100 * stx.area_ratio(dish.D_mm):.2f} %"),
            (i18n.tr("Guadagno perso per l'ombra"), f"{eff_db:.2f} dB"),
            (i18n.tr("Rumore del terreno riflesso dai supporti"), f"+{stx.noise_K(dish.D_mm):.1f} K")]
    if lau.ports == 2:
        rows.append((i18n.tr("Rumore dell'altra porta (290 K) attraverso l'isolamento"),
                     f"+{_rxc.isolation_noise_K(float(iso_)):.1f} K"))
    st.table({"Dato": [a for a, _ in rows], "Valore": [b for _, b in rows]})
    if m_ == "metal" and n_:
        st.caption("Supporti in vetroresina fanno molta meno ombra e meno rumore (KB2SA, §6.4: circa 3 K in meno "
                   "su 1,9 m a 23 cm). Il metallo va bene se sottile e lontano dal fascio.")
    if lau.ports == 2 and float(iso_) < 20:
        st.warning(_T("Con {i:.0f} dB di isolamento l'altra porta aggiunge {k:.0f} K: su un sistema EME silenzioso "
                      "è più di 1 dB di sensibilità persa (KB2SA, §8.6: 14 dB → 12 K). Punta ad almeno 20-25 dB.",
                      i=float(iso_), k=_rxc.isolation_noise_K(float(iso_))))

    st.subheader("Cavo tra la sonda e il preamplificatore")
    sc_d = {"elev_deg": 30.0, "nf_db": 1.0 if S.f_ghz < 30 else 3.0, "zenith_db": 0.1, "line_loss_db": 0.0,
            **(S.get("lab_scenario") or {})}
    t_rx = noise.receiver_temp(sc_d["nf_db"])
    t_ant = None
    try:
        sc = explore.Scenario(dish.kind, dish.D_mm, dish.fD, max(sc_d["elev_deg"], 1), t_rx, sc_d["zenith_db"], 290.0,
                              float(dish.rms_mm or 0.1), 0.0, material=S.material,
                              **_rxc.extras(dish, S.get("rx_chain"), lau.ports))
        t_ant = lab_eval(S.feed_kind, S.f_ghz, tuple(sc.__dict__.values()), (), S.wall, _fd_design()).t_ant
    except Exception:
        _diag.log_exc("antenna temperature for the probe cable table")
    src = i18n.tr("antenna di questo feed") if t_ant else i18n.tr("valore tipico, il feed non ha il modello rapido")
    t_ant = float(t_ant or 40.0)
    steps = (0.05, 0.1, 0.2, 0.3, 0.5)
    st.table({i18n.tr("Perdita sonda → LNA (dB)"): [f"{x:.2f}" for x in steps],
              i18n.tr("Rumore aggiunto (K)"): [f"+{_rxc.loss_noise_K(x):.1f}" for x in steps],
              i18n.tr("G/T perso (dB)"): [f"−{_rxc.gt_cost_of_loss_db(x, t_ant, t_rx):.2f}" for x in steps]})
    st.info(_T("**Ogni 0,1 dB tra la sonda e il preamplificatore costa {c:.2f} dB di G/T** (T antenna {ta:.0f} K, "
               "{src}; preamplificatore {tr:.0f} K, NF {nf:.2f} dB). Metti l'LNA direttamente sul connettore del feed, "
               "con il relè coassiale migliore che hai e niente adattatori o cavi in mezzo: KB2SA ha misurato "
               "≈ 1 dB di sensibilità per 0,1 dB di relè e connettori.",
               c=_rxc.gt_cost_of_loss_db(0.1, t_ant, t_rx), ta=t_ant, src=src, tr=t_rx, nf=sc_d["nf_db"]))


_DS_TYPES = ["pdf", "png", "jpg", "jpeg", "bmp", "tif", "tiff", "webp"]
_CU_LIMITS = {"flange": (5.0, 60.0), "spacing": (3.0, 55.0), "fix_hole": (1.0, 8.0), "tap_drill": (0.8, 7.0),
              "ptfe_diam": (1.0, 14.0), "pin_diam": (0.3, 6.0)}
_CU_NAMES = {"flange": "A · Lato flangia", "spacing": "B · Interasse fori", "fix_hole": "C · Ø fori di fissaggio",
             "ptfe_diam": "D · Ø foro centrale (PTFE)", "pin_diam": "E · Ø pin", "screw": "F · Vite"}


def _cu_screw_changed():
    """A new screw: its usual tap drill (and clearance hole) in the fields, still editable."""
    from feedlab import probe as _probe
    d = _probe.SCREW_DRILLS.get(S.get("coax_cu_screw"))
    if d:
        S["coax_cu_tap_drill"] = d[1]


def _cu_apply_datasheet():
    """«Usa questi valori»: the dimensions read from the datasheet go into the fields (the user can still change them)."""
    from feedlab import probe as _probe
    for k, f in (S.get("coax_ds_found") or {}).items():
        if k == "screw":
            if f["value"] in _probe.SCREWS:
                S["coax_cu_screw"] = f["value"]
                S["coax_cu_tap_drill"] = _probe.SCREW_DRILLS[f["value"]][1]
        else:
            lo, hi = _CU_LIMITS[k]
            S[f"coax_cu_{k}"] = round(min(max(float(f["value"]), lo), hi), 2)
    S["coax_ds_applied"] = S.get("coax_ds_sig")


def _coax_custom_section(lau):
    """«Altra»: the dimensions of the user's connector, typed or read from its datasheet, with the sketch A-F."""
    from feedlab import coax_drawing as _cd
    from feedlab import datasheet as _ds
    from feedlab import probe as _probe
    if S.get("coax_cu_for") != lau.connector:          # N ↔ SMA: start from the typical values of that connector
        _c, _f = _probe.CONNECTORS[lau.connector], _probe.flange_of(lau.connector)
        for k_, v_ in (("flange", _f.flange), ("spacing", _f.spacing), ("fix_hole", _f.fix_hole),
                       ("tap_drill", _f.tap_drill), ("screw", _f.screw), ("ptfe_diam", _c.ptfe_diam),
                       ("pin_diam", _c.pin_diam)):
            S[f"coax_cu_{k_}"] = v_ if S.get("coax_cu_for") or S.get(f"coax_cu_{k_}") is None else S[f"coax_cu_{k_}"]
        S["coax_cu_for"] = lau.connector
    st.markdown("**" + i18n.tr("Quote del tuo connettore") + "**")
    up = st.file_uploader("Carica il datasheet o il disegno meccanico del connettore (PDF o immagine)", type=_DS_TYPES,
                          key="coax_ds", help="FeedLab legge le quote dal testo del PDF; per un disegno scansionato o una "
                                               "foto usa il riconoscimento del testo (OCR), senza internet. Controlla "
                                               "sempre i valori ricavati: i campi restano modificabili.")
    if up is not None:
        sig = (up.name, up.size, lau.connector)
        if S.get("coax_ds_sig") != sig:
            with st.spinner(i18n.tr("Lettura del datasheet…")):
                try:
                    found, method, _txt = _ds.read(up.getvalue(), up.name, lau.connector)
                except Exception:
                    _diag.log_exc("connector datasheet")
                    found, method = {}, "none"
            S["coax_ds_found"] = {k: {"value": f.value, "how": f.how, "sure": f.sure} for k, f in found.items()}
            S["coax_ds_method"], S["coax_ds_sig"] = method, sig
        found = S.get("coax_ds_found") or {}
        method = S.get("coax_ds_method")
        if method == "none" or not found:
            st.warning(i18n.tr("Dal file non ho ricavato nessuna quota.") + " " + (i18n.tr(
                "È un disegno senza testo: installa il riconoscimento del testo (OCR) o inserisci le quote a mano, "
                "guardando il disegno qui sotto.") if not _ds.ocr_available() else i18n.tr(
                "Inserisci le quote a mano, guardando il disegno qui sotto.")))
        else:
            st.caption(i18n.tr("Quote lette dal testo del PDF.") if method == "pdf" else
                       i18n.tr("Quote lette con il riconoscimento del testo (OCR): controllale con cura."))
            rows = []
            for k in _ds.KEYS:
                f = found.get(k)
                v = "—" if f is None else (f["value"] if k == "screw" else f"{float(f['value']):.2f} mm")
                how = i18n.tr("non trovata: inseriscila a mano") if f is None else \
                    ("✅ " if f["sure"] else "⚠️ ") + i18n.tr(f["how"])
                rows.append((i18n.tr(_CU_NAMES[k]), v, how))
            st.table({i18n.tr("Quota"): [a for a, _, _ in rows], i18n.tr("Valore ricavato"): [b for _, b, _ in rows],
                      i18n.tr("Come l'ho trovata"): [c for _, _, c in rows]})
            for w_ in _ds.check({k: _ds.Found(f["value"], f["how"], f["sure"]) for k, f in found.items()}):
                st.warning(i18n.tr(w_))
            done = S.get("coax_ds_applied") == S.get("coax_ds_sig")
            st.button("✔️ Usa questi valori nei campi" if not done else "✔️ Valori inseriti: rimetti quelli del datasheet",
                      key="coax_ds_use", on_click=_cu_apply_datasheet, type="primary" if not done else "secondary")
            st.caption("✅ quota scritta accanto alla sua parola sul disegno · ⚠️ ricavata dalla forma della flangia "
                       "o dal campo tipico: verificala. Le quote non trovate restano quelle dei campi.")
    q = st.columns(4)
    q[0].number_input("A · Lato flangia (mm)", *_CU_LIMITS["flange"], step=0.1, key="coax_cu_flange")
    q[1].number_input("B · Interasse fori (mm)", *_CU_LIMITS["spacing"], step=0.01, key="coax_cu_spacing")
    q[2].number_input("C · Ø fori della flangia (mm)", *_CU_LIMITS["fix_hole"], step=0.05, key="coax_cu_fix_hole")
    q[3].number_input("D · Ø foro centrale (PTFE) (mm)", *_CU_LIMITS["ptfe_diam"], step=0.1, key="coax_cu_ptfe_diam")
    q = st.columns(4)
    q[0].number_input("E · Ø pin (mm)", *_CU_LIMITS["pin_diam"], step=0.01, key="coax_cu_pin_diam")
    q[1].selectbox("F · Vite", list(_probe.SCREWS), key="coax_cu_screw", on_change=_cu_screw_changed)
    q[2].number_input("Ø preforo per filettare (mm)", *_CU_LIMITS["tap_drill"], step=0.05, key="coax_cu_tap_drill")
    _con = lau.con
    st.image(_cd.png(lau.connector, _con, i18n.tr, probe_len=lau.probe_len, probe_diam=lau.probe_diam),
             caption=i18n.tr("Le lettere sono quelle dei campi. Disegno in scala con le quote inserite; il corpo "
                             "filettato serve solo a capire il montaggio."))


def _coax_seat_section(geo, lau):
    """The flat flange on the round tube (Ivan, 5/12/2026): shim/file by hand, saddle adapter (STEP/STL), or the
    wall milled flat under the flange (wall left checked)."""
    from feedlab import cad
    from feedlab import coax3d as _c3s
    from feedlab import probe as _probe
    si = _probe.seat_info(lau)
    st.subheader("Appoggio della flangia sul tubo")
    st.radio("Appoggio della flangia sul tubo", list(_probe.SEATS), key="coax_seat", horizontal=True,
             label_visibility="collapsed",
             format_func=lambda k: {"shim": i18n.tr("a mano (lima o spessore)"), "saddle": i18n.tr("adattatore a sella"),
                                    "flat": i18n.tr("zona spianata sul feed")}[k],
             help="la flangia del connettore è piana, il tubo è tondo: agli angoli resta una luce. Vale per il modello "
                  "3D, lo STEP/STL e il disegno PDF")
    d_out = 2 * si["R_out"]
    if lau.seat == "shim":
        (st.caption if si["gap"] <= 0.3 else st.info)(_T(
            "La flangia piana appoggia su un tubo Ø {d:.0f} mm: agli angoli resta una luce di {g:.2f} mm. "
            "Spiana una piccola sede, oppure metti sotto la flangia una piastrina sagomata o un po' di stagno, "
            "così il connettore non si storce stringendo le viti.", d=d_out, g=si["gap"]))
    elif lau.seat == "saddle":
        left, right = st.columns([1, 1], gap="large")
        with left:
            try:
                st.plotly_chart(_c3s.saddle_figure(geo, i18n.tr), width="stretch", key="coax_saddle_3d")
                st.caption(i18n.tr("L'adattatore da solo (lo stesso pezzo dello STEP/STL): spessore al centro e ai "
                                   "bordi, raggio della parte curva, foro centrale e fori delle viti. Ruotalo con il mouse."))
            except Exception:
                _diag.log_exc("3D of the saddle adapter")
        right.info(_T("**Adattatore a sella**: piastrina {a:.1f} × {a:.1f} mm, piana sopra e curva sotto sul tubo Ø {d:.1f} mm; "
                   "spessore {c:.1f} mm al centro e {e:.2f} mm ai bordi, foro centrale Ø {p:.1f} mm e 4 fori Ø {h:.1f} mm "
                   "per le viti. In alluminio (CNC): fa da conduttore esterno attorno al PTFE. "
                   "Il pin arriva alla guida {x:.1f} mm più in basso: il tondino si salda come prima, dentro la guida.",
                   a=lau.con.flange, d=d_out, c=si["saddle_centre"], e=si["saddle_edge"], p=lau.con.ptfe_diam,
                   h=_probe.clear_hole(lau.con.screw), x=si["probe_extra"]))
        right.caption(i18n.tr("**Da fare in alluminio con la CNC** (6082 o 6061), dallo STEP: fa da conduttore esterno "
                           "attorno al PTFE e porta la massa dal connettore al feed."))
        sig = repr((lau.con, si["R_out"], lau.seat))
        if S.get("coax_saddle_sig") != sig:
            S.pop("coax_saddle_step", None), S.pop("coax_saddle_stl", None)
        c1, c2 = right.columns(2, vertical_alignment="bottom")
        if c1.button("🧊 Genera STEP e STL dell'adattatore", key="coax_saddle_gen"):
            import tempfile
            with st.spinner("OpenCascade…"):
                try:
                    tmp = Path(tempfile.mkdtemp())
                    S["coax_saddle_step"] = cad.export_saddle(geo, tmp / "sella.step").read_bytes()
                    S["coax_saddle_stl"] = cad.export_saddle(geo, tmp / "sella.stl", "stl").read_bytes()
                    S["coax_saddle_sig"] = sig
                except Exception:
                    _diag.log_exc("saddle adapter STEP/STL")
                    st.warning(i18n.tr("STEP/STL dell'adattatore non disponibili."))
        if S.get("coax_saddle_step"):
            nm = f"adattatore_sella_{lau.connector}_{d_out:.0f}mm"
            c2.download_button("Scarica .stp", S["coax_saddle_step"], file_name=nm + ".stp", mime="model/step",
                               key="coax_saddle_dl_step")
            c2.download_button("Scarica .stl", S["coax_saddle_stl"], file_name=nm + ".stl", mime="model/stl",
                               key="coax_saddle_dl_stl")
    else:
        bad = si["wall_left"] < _probe.FLAT_MIN_WALL
        (st.warning if bad else st.info)(_T(
            "**Zona spianata**: fresa o lima piana la parete sotto la flangia ({a:.1f} × {a:.1f} mm), {g:.2f} mm di "
            "profondità al centro; sotto restano {w:.2f} mm di parete (minimo {m:g} mm).", a=lau.con.flange,
            g=si["gap"], w=si["wall_left"], m=_probe.FLAT_MIN_WALL) + ("" if not bad else " " + i18n.tr(
            "Parete troppo sottile: usa l'adattatore a sella o una lamiera più spessa.")))


def _coax_3d_section(geo, lau):
    """The connector(s) mounted on the input guide in 3D, with the dimensions of the tab (Ivan, 5/12/2026)."""
    from feedlab import coax3d as _c3
    st.subheader("Il connettore montato sul feed (3D)")
    ex = st.toggle("Vista esplosa", key="coax_3d_ex", help="connettore e viti fuori dal tubo, lungo il loro asse")
    nuts = lau.fix == "nut"                               # as chosen for the holes (3D, STEP/STL, PDF)
    try:
        fig = _c3.figure(lau, geo.coax_holes, 0.0, None, lau.con.flange * 1.2 if ex else 0.0, nuts, i18n.tr)
        st.plotly_chart(fig, width="stretch", key="coax_3d_fig")
    except Exception:
        _diag.log_exc("3D view of the coaxial connector")
        st.info(i18n.tr("Vista 3D del connettore non disponibile."))
    st.caption({"shim": "Il tubo è sezionato per far vedere la sonda dentro la guida. La flangia tocca il tubo sulla "
                        "generatrice centrale; il PTFE passa nel foro centrale fino alla parete interna; il tondino "
                        "saldato al pin entra nella guida della lunghezza calcolata. Ruota la vista con il mouse.",
                "saddle": "Il tubo è sezionato per far vedere la sonda dentro la guida. La flangia appoggia "
                          "sull'adattatore a sella (in blu), che segue il tubo; viti più lunghe. Ruota la vista con il "
                          "mouse.",
                "flat": "Il tubo è sezionato per far vedere la sonda dentro la guida. La flangia appoggia sulla zona "
                        "spianata della parete (in arancio). Ruota la vista con il mouse."}[lau.seat])


# ---------------------------------------------------------------- 3 cm with a WR output: FeedLab's mounting + λ/4 plate
with _tab("mount"), contextlib.suppress(_Skip):
    if not _X_WR:
        raise _Skip
    _need()
    st.header("Montaggio sulla guida d'onda")
    from feedlab import flanges, holes3d, mounting
    geo = current_geometry()
    wg = S.get("wr_wg")
    if isinstance(geo, geometry.RectHornGeometry):
        st.info(_rect_input_info(geo))
    elif wg not in flanges.FLANGES:
        st.info("Scegli la guida d'onda rettangolare nella barra laterale.")
    else:
        fl = flanges.FLANGES[wg]
        st.caption(_T("Come si fissano il feed e la piastrina λ/4 al tronchetto di guida d'onda esterno {wg} (flangia {name}). "
                      "Scegli lo schema: FeedLab imposta da solo i fori della base del feed e della piastrina (stesso "
                      "pattern della flangia); nel menu avanzato puoi cambiare ogni dettaglio.", wg=wg, name=fl.name))
        a1, a2 = st.columns([1, 1], gap="large")
        with a1:
            # default screws: metric with the square flanges (10, 24 GHz…, Ivan 1.0.4), UNC with the round MIL flanges
            # from 47 GHz (4-40, as the flanges). The default follows the band until the user picks one himself.
            _sys_def = "imperial" if fl.shape == "round" else "metric"
            if "mount_sys" not in S or (S.get("_mount_sys_auto", True) and S["mount_sys"] != _sys_def):
                S["mount_sys"] = _sys_def
                S["_mount_sys_auto"] = True
            system = st.radio("Viti", ["imperial", "metric"], horizontal=True, key="mount_sys",
                              format_func=lambda x: {"metric": "Metriche (M)", "imperial": "Pollici (UNC)"}[x],
                              on_change=lambda: S.__setitem__("_mount_sys_auto", False))
            _sch = mounting.schemes_for(wg)
            _prev = (S.get("mount_ui") or {}).get("scheme")
            _rec = mounting.recommend(wg, S.f_ghz, (S.get("plate_rf") or (None, 2 * geo.r_input))[1])
            # the radio's value lives only in the session state (no index that changes from run to run): with an
            # index depending on the previous run, quick clicks/band changes left the radio showing «No holes» while
            # the page drew another scheme (Ivan, 2026-12-03)
            _sk = f"mount_scheme_{fl.shape}"
            if S.get(_sk) not in _sch:
                S[_sk] = _prev if _prev in _sch else _sch[-1]
            scheme = st.radio("Schema di montaggio", _sch, key=_sk,
                              format_func=lambda k: i18n.tr(mounting.SCHEMES[k][0]) +
                              (" — " + i18n.tr("consigliato") if k == _rec else ""))
            st.caption(i18n.tr(mounting.SCHEMES[scheme][1]))
            if _rec:
                st.success(_T("Consigliato: {s}. Perché: {w}", s=i18n.tr(mounting.SCHEMES[_rec][0]),
                              w=i18n.tr(mounting.RECOMMEND_WHY[_rec])))
        d = mounting.defaults(scheme, wg, S.f_ghz, system)
        # waveguide screw: the flange's own (M3 for WR-42 metric…) or one chosen in «Guida → piastrina», metric or
        # inch whatever the system above (Ivan, 2026-12-04: «and if I wanted to choose one myself? both inch and metric»)
        _scr_std = flanges.screw_for(wg, system)
        _gk = f"adv_gscr_{wg}_{system}"
        if S.get(_gk) not in flanges.SCREWS:
            S[_gk] = _scr_std
        _scr = S[_gk] if d["base_holes"] != "tap" and scheme != "none" else _scr_std
        d["guide_screw"] = _scr if _scr != _scr_std else None
        _dfl = flanges.flange_hole(wg)
        pol0, dcirc0, rr0, opt0 = _plate_rf_now(geo, wg)
        dcirc_ = dcirc0
        _dmax = flanges.max_hole_dia(wg, dcirc_)
        _dmin = round(flanges.SCREWS[_scr][0] + 0.1, 1)
        k_ = f"{scheme}_{wg}_{system}"                       # every scheme keeps its own advanced settings
        with a2:
            _section_card(mounting, scheme, _scr if scheme != "none" else "")
        with st.expander("⚙️ Avanzate: fori, filetti, lamature, viti, piastrina", expanded=False), \
                st.container(key="adv_mount_box"):
            # one long list split in sub-menus (Ivan, 2026-12-04): feed-base holes | waveguide → plate screws |
            # plate → feed screws (or alignment pins) | plate size. Small sketches beside each choice show what
            # changes from one option to another (mount_minis).
            from feedlab import mount_minis as _mm
            _adv_tabs_css()
            if d["holes"]:
                st.caption("Le opzioni sono divise in schede: clicca su un titolo per aprirla.")
                t_base, t_guide, t_pf, t_plate = st.tabs([
                    "🕳️ Fori della base del feed", "🔩 Viti guida → piastrina",
                    "🟣 Viti piastrina → feed" if fl.shape == "square" else "📍 Pin di allineamento",
                    "⬛ Piastrina: misure"])
            else:
                t_plate = st.container()
            if d["holes"]:
                # waveguide screwed into the plate (checkbox below, current value): the feed base needs no hole at the
                # flange positions; through holes only as a relief for the screw tips, if wanted
                _ptap_now = fl.shape == "square" and bool(S.get(f"adv_ptap_{k_}", d["plate_tap"]))
                if d["base_holes"] == "none" and not _ptap_now:
                    d["base_holes"] = "flange"
                with t_base:
                    if d["base_holes"] == "tap":
                        _th = flanges.base_thread_options(wg, S.f_ghz, system)
                        d["thread"] = st.selectbox("Filettatura dei fori nella base", _th, key=f"adv_thread_{k_}")
                    if _ptap_now and d["base_holes"] != "tap":
                        _bh = ["none", "flange"]
                        _cl, _cr = _choice_cols()
                        d["base_holes"] = _cl.radio(
                            "Fori della base del feed ai punti della flangia", _bh, key=f"adv_bh_{k_}",
                            index=_bh.index(d["base_holes"]) if d["base_holes"] in _bh else 0,
                            format_func=lambda k: {"none": i18n.tr("Nessun foro (le viti della guida finiscono nella piastrina)"),
                                                   "flange": i18n.tr("Fori passanti (solo sfogo per la punta delle viti della guida)")}[k])
                        _mini(_mm, [("none", "Nessun foro: base piena", _mm.base_holes("none")),
                                    ("flange", "Fori passanti di sfogo", _mm.base_holes("flange"))], d["base_holes"], where=_cr)
                    if d["base_holes"] not in ("tap", "none"):
                        d["hole_dia"] = st.number_input(_T("Ø fori nella base del feed (mm, da {a:g} a {b:g})", a=_dmin, b=_dmax),
                                                        min_value=float(_dmin), max_value=float(_dmax), value=float(min(_dfl, _dmax)),
                                                        step=0.1, key=f"adv_bdia_{k_}",
                                                        help="il massimo lascia almeno 1 mm di metallo verso il bordo più vicino")
                        _hole_caption(d["hole_dia"], _scr, system, wg)
                        if not _ptap_now:                   # no screw from the feed side: no head to sink
                            _cl, _cr = _choice_cols()
                            d["cbore"] = _cl.checkbox("Lamatura per la testa della vite (lato tromba della base)",
                                                     value=d["cbore"], key=f"adv_cb_{k_}")
                            _mini(_mm, [(True, "Con lamatura: testa a filo", _mm.base_cbore(True)),
                                        (False, "Senza lamatura: testa sporgente", _mm.base_cbore(False))], bool(d["cbore"]), where=_cr)
                        else:
                            d["cbore"] = False
                        if d["cbore"] and _scr in flanges.CBORE:
                            _cd, _ck = flanges.CBORE[_scr]
                            d["cb_dia"] = st.number_input(_T("Diametro della lamatura (mm, standard {d:g} per la testa {s})", d=_cd, s=_scr),
                                                          1.0, 30.0, float(_cd), 0.1, key=f"adv_cbd_{k_}")
                            d["cb_depth"] = st.number_input(_T("Profondità della lamatura (mm, standard {d:g} per la testa {s})", d=_ck, s=_scr),
                                                            0.5, 20.0, float(_ck), 0.5, key=f"adv_cbk_{k_}")
                with t_guide:
                    if d["base_holes"] == "tap":      # the waveguide screw is the thread of the base
                        st.caption(_T("Vite della guida = filetto della base del feed ({th}): si sceglie nella scheda "
                                      "dei fori della base.", th=d.get("thread") or _scr))
                    else:
                        _sopts = sorted(flanges.SCREWS, key=lambda x_: (flanges.SCREWS[x_][0], "UNC" in x_))
                        st.selectbox("Vite della guida (metrica o in pollici)", _sopts, key=_gk,
                                     format_func=lambda x_: x_ + (f" — {i18n.tr('standard della flangia')} {wg}"
                                                                  if x_ == _scr_std else ""),
                                     help=_T("Proposta: la vite della flangia {wg} ({name}). Puoi sceglierne un'altra, "
                                             "metrica o UNC: fori, filetti, viti consigliate, 3D, PDF e controllo di "
                                             "fattibilità si aggiornano; un avviso giallo dice se non passa nei fori "
                                             "della flangia.", wg=wg, name=fl.name))
                    if fl.shape == "square":
                        _cl, _cr = _choice_cols()
                        d["plate_tap"] = _cl.checkbox(_T("Fori della flangia filettati {s} nella piastrina (la guida si avvita alla piastrina)", s=_scr),
                                                     value=d["plate_tap"], key=f"adv_ptap_{k_}")
                        _mini(_mm, [(True, "Filettati nella piastrina", _mm.plate_tap(True)),
                                    (False, "Passanti nella piastrina", _mm.plate_tap(False))], bool(d["plate_tap"]), where=_cr)
                    from feedlab.assembly3d import guide_thickness as _gth   # every scheme: screw lengths depend on it
                    d["guide_t"] = st.number_input(
                        "Spessore della flangia della guida esterna (mm, misura la tua)", 1.0, 30.0,
                        float(_gth(_scr)), 0.1, key=f"adv_gt_{wg}",
                        help="serve per la lunghezza consigliata delle viti")
                    if not d["plate_tap"]:
                        _pdef = d["hole_dia"] or _dfl
                        d["plate_hole_dia"] = st.number_input(_T("Ø fori della flangia nella piastrina (mm, da {a:g} a {b:g})", a=_dmin, b=_dmax),
                                                              min_value=float(_dmin), max_value=float(_dmax),
                                                              value=float(min(_pdef, _dmax)), step=0.1, key=f"adv_pdia_{k_}")
                        _hole_caption(d["plate_hole_dia"], _scr, system, wg)
                with t_pf:
                    if fl.shape == "square":
                        _opts = flanges.plate_screw_options(S.f_ghz)
                        if st.checkbox("4 viti piastrina → feed (nei 4 punti liberi)", value=bool(d["plate_screw"]), key=f"adv_ps_{k_}"):
                            d["plate_screw"] = st.selectbox("Viti piastrina → feed", _opts, key=f"adv_psz_{k_}",
                                                            format_func=lambda m_: m_ if system == "metric" else f"{flanges.UNC_FOR_METRIC[m_]} (≈ {m_})")
                            _cl, _cr = _choice_cols()
                            d["plate_head"] = _cl.radio("Testa delle viti", ["auto", "allen", "pan", "flat"], key=f"adv_ph_{k_}",
                                                       format_func=lambda k: {"auto": i18n.tr("Automatica: a brugola; su piastrine sottili M2 a testa cilindrica Phillips"),
                                                                              "allen": i18n.tr("A brugola con lamatura (ISO 4762)"),
                                                                              "pan": i18n.tr("Testa cilindrica Phillips con lamatura (ISO 7045)"),
                                                                              "flat": i18n.tr("Testa piana Phillips svasata (ISO 7046)")}[k])
                            _mini(_mm, [("allen", "A brugola, in lamatura", _mm.plate_head("allen")),
                                        ("pan", "Cilindrica Phillips, in lamatura", _mm.plate_head("pan")),
                                        ("flat", "Piana svasata, a filo", _mm.plate_head("flat"))], d["plate_head"],
                                  note="Automatica: a brugola; su piastrine sottili M2 a testa cilindrica Phillips"
                                  if d["plate_head"] == "auto" else "", where=_cr)
                            if d["plate_head"] in ("allen", "pan"):
                                _psn = flanges.plate_screw_name(d["plate_screw"], system)
                                _pcd, _pck = flanges.pan_cbore(_psn) if d["plate_head"] == "pan" else flanges.CBORE[_psn]
                                d["plate_cb_dia"] = st.number_input(_T("Lamatura delle viti nella piastrina: diametro (mm, standard {d:g})", d=_pcd),
                                                                    1.0, 20.0, float(_pcd), 0.1, key=f"adv_pcbd_{k_}_{_psn}_{d['plate_head']}")
                                d["plate_cb_depth"] = st.number_input(_T("Lamatura delle viti nella piastrina: profondità (mm, standard {d:g})", d=_pck),
                                                                      0.5, 10.0, float(_pck), 0.1, key=f"adv_pcbk_{k_}_{_psn}_{d['plate_head']}")
                        else:
                            d["plate_screw"] = None
                    else:
                        d["pins"] = st.checkbox("Fori per i pin di allineamento (piastrina e base del feed)", True, key=f"adv_pins_{k_}")
            with t_plate:
                d["outer_mm"] = st.number_input("Misura esterna della piastrina (mm, vuoto = automatica)", min_value=5.0,
                                                max_value=200.0, value=None, step=0.1, key=f"adv_outer_{wg}",
                                                placeholder=i18n.tr("automatica"))
                if d["outer_mm"] is None and fl.shape == "square" and S.get("outer_mode") == "cone1":
                    # CNC option 1: the feed is one solid cylinder and its base is the bottom of it; the plate is as
                    # wide as the cylinder (IZ0JNY's 24 GHz W2IMU: Ø27.86 cylinder, 27.86 mm square plate)
                    with contextlib.suppress(Exception):
                        _gc = current_geometry()
                        _cyl = geometry.solid_cylinder(_gc.profile, float(_gc.params.get("wall") or S.wall),
                                                       float(_gc.params.get("flange_thickness") or 0.0))
                        if _cyl is not None and 2 * _cyl[0] > fl.A + 1e-6:
                            d["outer_mm"] = round(2 * _cyl[0], 2)
                            st.caption(_T("Piastrina {a:.2f} × {a:.2f} mm, larga quanto il cilindro pieno del feed "
                                          "(Proposta 1 della lavorazione CNC)", a=d["outer_mm"]))
                d["outer_r"] = st.number_input("Raggio angoli esterni (mm)", min_value=0.0, max_value=10.0,
                                               value=2.0 if fl.shape == "square" else 0.0, step=0.5, key=f"adv_outr_{wg}",
                                               disabled=fl.shape != "square")
                d["plate_t"] = st.number_input("Spessore della piastrina (mm, vuoto = λ/4 calcolato)", min_value=0.5,
                                               max_value=30.0, value=None, step=0.1, key=f"adv_pt_{wg}",
                                               placeholder=i18n.tr("automatico (λ/4)"))
        d.update(scheme=scheme, scheme_title=mounting.SCHEMES[scheme][0], system=system)
        S["mount_ui"] = d
        # drilling applied at once (feed and plate), so the 3D views below follow every change
        try:
            plv = plate.design_plate(S.f_ghz, wg, dcirc0, pol0, rr0, opt0, holes=system if d["holes"] else None,
                                     plate_screw=d["plate_screw"], base_holes=d["base_holes"], hole_dia=d["hole_dia"],
                                     thread=d["thread"], cbore=d["cbore"], cb_depth=d["cb_depth"], cb_dia=d["cb_dia"],
                                     pins=d["pins"], plate_t=d["plate_t"], plate_head=d["plate_head"], plate_tap=d["plate_tap"],
                                     outer_mm=d["outer_mm"], outer_r=d["outer_r"], plate_hole_dia=d["plate_hole_dia"],
                                     plate_cb_dia=d.get("plate_cb_dia"), plate_cb_depth=d.get("plate_cb_depth"),
                                     guide_screw=d.get("guide_screw"))
            cfg = {"wg": wg if d["holes"] else None, "system": system, "pol": pol0, "plate_screw": d["plate_screw"],
                   "plate_t": plv.body_t if d["holes"] else None, "base_holes": d["base_holes"], "hole_dia": d["hole_dia"],
                   "thread": d["thread"], "cbore": d["cbore"], "cb_depth": d["cb_depth"], "cb_dia": d["cb_dia"],
                   "pins": d["pins"], "plate_head": d["plate_head"], "plate_tap": d["plate_tap"],
                   "plate_hole_dia": d["plate_hole_dia"], "plate_cb_dia": d.get("plate_cb_dia"),
                   "plate_cb_depth": d.get("plate_cb_depth"), "guide_t": d.get("guide_t"),
                   "guide_screw": d.get("guide_screw")}
            if cfg != (S.get("mount_cfg") or {"wg": None}):
                if cfg.get("wg") or (S.get("mount_cfg") or {}).get("wg"):      # the drilling changed
                    S["_mount_changed"] = True
                S["mount_cfg"] = cfg
                geometry.MOUNT.clear()
                geometry.MOUNT.update(cfg)
                for _k in ("pdf", "step", "stl", "plate_pdf", "plate_step"):
                    S.pop(_k, None)
            gfeed = current_geometry()
            if plv.mount is not None:
                for w_ in plv.mount.warnings:
                    st.warning(w_)
                for _n in getattr(gfeed, "notes", []) or []:
                    if "teste delle viti" in _n or "troppo sottile per la lamatura" in _n or "sovrasta" in _n:
                        st.warning(_n)
                    elif "allargata" in _n:
                        st.info(_n)
            if gfeed.params.get("base_merged"):     # CNC option 1 down to the bottom: no base, blind holes in the solid
                st.markdown(_T("Piastrina **{o:.2f} mm**, spessore **{t:.2f} mm** · nessuna base: fori ciechi nel "
                               "fondo del cilindro pieno", o=plv.outer, t=plv.body_t))
            else:
                st.markdown(_T("Piastrina **{o:.2f} mm**, spessore **{t:.2f} mm** · base del feed spessa **{b:.2f} mm**",
                               o=plv.outer, t=plv.body_t, b=gfeed.params.get("flange_thickness", 0.0)))
            _screw_advice(plv, gfeed, d, system)
            # the feasibility check and the price estimate are in the Project outputs tab, in this order: feasibility,
            # generate the files, estimate (Ivan, 2026-12-04): same plate and feed as drawn here
            _QUOTE_PARTS[:] = [plv, gfeed, system]
            v1, v2 = st.columns(2)
            try:
                pv, pf = plate.mesh(plv)
                v1.plotly_chart(_mesh_fig(pv, pf, i18n.tr("Piastrina (3D, si aggiorna a ogni modifica)"), 600,
                                          (1.3, -1.45, 1.2), far=False,
                                          holes=holes3d.annotate("plate", plv, gfeed, system, i18n.tr)),
                                width="stretch", config=_NO_WHEEL)
            except Exception as ex_:
                _diag.log_exc("3D view")
                v1.caption(_T("Vista 3D non disponibile: {e}", e=ex_))
            try:
                # the whole feed turned over (base up, lit from above): seen from above a corrugated horn hid its
                # base, seen from below the base was all one dark grey
                bv, bf = cad.mesh(gfeed)
                v2.plotly_chart(_mesh_fig(bv, bf, i18n.tr("Feed con la base forata (3D, si aggiorna a ogni modifica)"), 600,
                                          (1.3, -1.45, 1.2), far=False, flip=True,
                                          holes=holes3d.annotate("feed", plv, gfeed, system, i18n.tr)),
                                width="stretch", config=_NO_WHEEL)
            except Exception as ex_:
                _diag.log_exc("3D view")
                v2.caption(_T("Vista 3D non disponibile: {e}", e=ex_))
            _zoom_hint()
            _assembly_detail(plv, gfeed, system)
        except plate.CutoffError as ex:          # which guide, its cutoff and the size it needs (mm and inch)
            _st.error("⚠️ " + ex.text(imperial=S.get("mount_sys") == "imperial"))
        except ValueError as ex:
            st.error(str(ex))


# ---------------------------------------------------------------- matching plate
with _tab("plate"), contextlib.suppress(_Skip):
    if not _X_WR:
        raise _Skip
    _need()
    _wr_round = bool(S.get("wr_wg")) and getattr(flanges_mod.FLANGES.get(S["wr_wg"]), "shape", "") == "round"
    st.header("Piastrina λ/4 di adattamento: guida circolare del feed → guida WR, flangia rotonda" if _wr_round else
              "Piastrina λ/4 di adattamento: guida circolare del feed → guida rettangolare WR")
    st.caption("Il feed a simmetria circolare irradia la polarizzazione lineare imposta dall'orientamento della guida WR: "
               "il campo E è parallelo al lato corto 'b'. Metodo: design guide OE2IGL (openEMS), ottimizzazione HB9PZK.")
    geo = current_geometry()
    from feedlab.waveguide import RECT_WG, suggest_rect_wg
    if isinstance(geo, geometry.RectHornGeometry):
        st.info(_rect_input_info(geo))
    else:
        c1, c2, c3, c4 = st.columns(4, vertical_alignment="bottom")
        if S.get("wr_wg"):                       # chosen once, in the sidebar (plate, drilling, square base)
            wg = S["wr_wg"]
            c1.markdown(_T("**Guida d'onda:** {wg}, flangia rotonda {name}", wg=wg, name=flanges_mod.FLANGES[wg].name)
                        if _wr_round else _T("**Guida rettangolare:** {wg}", wg=wg))
            c1.caption("si cambia nella barra laterale")
        else:
            wg = c1.selectbox("Guida rettangolare", list(RECT_WG))
        # keyed widgets: opening a project puts its plate back here (project.apply), never the previous one
        pol_ = c2.radio("Polarizzazione", ["Verticale", "Orizzontale"], horizontal=True, key="plate_w_pol")
        _plate_rf_now(geo, wg)                   # another band/feed/guide: Ø and radius follow it, never the old ones
        dcirc = c3.number_input("Ø guida circolare del feed (mm)", 0.5, 100.0, step=0.001,
                                format="%.3f", key="plate_w_dcirc")
        rr = c4.number_input("Raggio angoli apertura (mm)", 0.0, 5.0, step=0.05,
                             key="plate_w_rr", help="raggio della fresa: angoli arrotondati compensati sulla larghezza (HB9PZK)")
        opt = st.checkbox("Versione ottimizzata (b e spessore corretti con openEMS)", True, key="plate_w_opt")
        from feedlab import flanges
        S["plate_rf"] = ("V" if pol_ == "Verticale" else "H", float(dcirc), float(rr), bool(opt))
        _mu = S.get("mount_ui") or {}
        holes_on, system = bool(_mu.get("holes")), _mu.get("system", "metric")
        base_holes, hole_dia, thread = _mu.get("base_holes", "flange"), _mu.get("hole_dia"), _mu.get("thread")
        _cbore, cb_dia, cb_depth = bool(_mu.get("cbore")), _mu.get("cb_dia"), _mu.get("cb_depth")
        pscrew, pins, plate_head, plate_tap = _mu.get("plate_screw"), bool(_mu.get("pins", True)), \
            _mu.get("plate_head", "auto"), bool(_mu.get("plate_tap"))
        _outer, _outer_r, _pt = _mu.get("outer_mm"), _mu.get("outer_r", 0.0), _mu.get("plate_t")
        _round_fl = wg in flanges.FLANGES and flanges.FLANGES[wg].shape == "round"
        _scr = flanges.screw_for(wg, system) if wg in flanges.FLANGES else None
        if holes_on:
            st.info(_T("Fori di montaggio: schema \"{s}\" (si sceglie nella scheda 🔩 Montaggio).",
                       s=i18n.tr(_mu.get("scheme_title", ""))))
        else:
            st.caption(i18n.tr("Nessun foro di montaggio: si scelgono nella scheda 🔩 Montaggio."))
        pol_c = "V" if pol_ == "Verticale" else "H"
        try:
            pl = plate.design_plate(S.f_ghz, wg, dcirc, pol_c, rr, opt, holes=system if holes_on else None,
                                    plate_screw=pscrew, base_holes=base_holes, hole_dia=hole_dia, thread=thread,
                                    cbore=_cbore, cb_depth=cb_depth, cb_dia=cb_dia, pins=pins, plate_t=_pt,
                                    plate_head=plate_head, plate_tap=plate_tap, outer_mm=_outer, outer_r=_outer_r,
                                    plate_hole_dia=_mu.get("plate_hole_dia"), plate_cb_dia=_mu.get("plate_cb_dia"),
                                    plate_cb_depth=_mu.get("plate_cb_depth"), guide_screw=_mu.get("guide_screw"))
            new_cfg = {"wg": wg if holes_on else None, "system": system, "pol": pol_c, "plate_screw": pscrew,
                       "plate_t": pl.body_t if holes_on else None, "base_holes": base_holes, "hole_dia": hole_dia,
                       "thread": thread, "cbore": _cbore, "cb_depth": cb_depth, "cb_dia": cb_dia, "pins": pins,
                       "plate_head": plate_head, "plate_tap": plate_tap, "plate_hole_dia": _mu.get("plate_hole_dia"),
                       "plate_cb_dia": _mu.get("plate_cb_dia"), "plate_cb_depth": _mu.get("plate_cb_depth"),
                       # same keys as the mounting tab: without guide_t the two tabs replaced mount_cfg in turn at
                       # every run, so the drawings/STEP just generated vanished at the next click and the assembly
                       # PDF never had its production page (check 1.0.4)
                       "guide_t": _mu.get("guide_t"), "guide_screw": _mu.get("guide_screw")}
            if new_cfg != (S.get("mount_cfg") or {"wg": None}) and (holes_on or (S.get("mount_cfg") or {}).get("wg")):
                S["mount_cfg"] = new_cfg
                geometry.MOUNT.update(new_cfg)
                S["_mount_changed"] = True
                for k in ("pdf", "step", "stl", "plate_pdf", "plate_step"):
                    S.pop(k, None)
            _gf = current_geometry()                 # screws follow the feed base thickness (sidebar)
            if pl.mount is not None and getattr(_gf, "mount", None) is not None and \
                    _gf.mount.flange.wg == pl.mount.flange.wg:
                pl.mount.screw_len, pl.mount.screw_len_label = _gf.mount.screw_len, _gf.mount.screw_len_label
                pl.mount.screw_in, pl.mount.guide_in = _gf.mount.screw_in, _gf.mount.guide_in
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Apertura a", f"{pl.a:.3f} mm"); m2.metric("Apertura b", f"{pl.b:.3f} mm")
            m3.metric("Spessore", f"{pl.thickness:.3f} mm", f"± {pl.tolerance:.3f} mm", **_INFO_DELTA)
            m4.metric("Z0 intermedia", f"{pl.z0:.0f} Ω")
            w = RECT_WG[wg]
            st.write(f"{wg}: {w.a_mm} × {w.b_mm} mm (fc TE10 {w.fc_te10_ghz:.2f} GHz) · guida circolare Ø{dcirc:.3f} mm "
                     f"(fc TE11 {299.792458 / (1.706 * dcirc):.2f} GHz)")
            if pl.mount is not None:
                mm_ = pl.mount
                # the feed as it is built (a thin base shortens the screws and taps the holes through): the same
                # numbers as the production check, not the plate's first guess («hole 10 mm deep» in a 3 mm base)
                _gf = current_geometry()
                _fm = getattr(_gf, "mount", None) or mm_
                _tb = float(_gf.params.get("flange_thickness", 0.0))
                _deep = max(((h.depth or 0.0) for h in _fm.feed_holes
                             if h.kind == 'tap' and flanges_mod.hole_role(h) == 'plate' and h.depth), default=0.0)
                if mm_.base_holes == "tap":
                    _txt = [_T("Flangia {wg} {name}: fori filettati {th} passanti nella base; le viti della guida "
                               "attraversano flangia e piastrina e si avvitano nella base.",
                               wg=mm_.flange.wg, name=mm_.flange.name, th=mm_.thread)]
                elif any(h.kind == "tap" for h in mm_.plate_holes):
                    _rel = [h.dia for h in mm_.feed_holes if flanges.hole_role(h) == "flange"]
                    _txt = [_T("Flangia {wg} {name}: le viti della guida ({screw}) si avvitano nella piastrina (6H); "
                               "nella base del feed fori passanti Ø{d:g}.", wg=mm_.flange.wg, name=mm_.flange.name,
                               screw=mm_.screw, d=max(_rel)) if _rel else
                            _T("Flangia {wg} {name}: le viti della guida ({screw}) si avvitano nella piastrina (6H); "
                               "nessun foro della flangia nella base del feed.", wg=mm_.flange.wg, name=mm_.flange.name,
                               screw=mm_.screw)]
                elif any(h.cb_dia for h in mm_.feed_holes):
                    _txt = [_T("Flangia {wg} {name}: viti {screw} dal lato del feed, con la testa nella lamatura della base; "
                               "attraversano base e piastrina e si avvitano nella flangia della guida.",
                               wg=mm_.flange.wg, name=mm_.flange.name, screw=mm_.screw)]
                else:
                    _txt = [_T("Flangia {wg} {name}: fori passanti nella base e nella piastrina; viti {screw} dal lato del "
                               "feed con la testa appoggiata sulla base, avvitate nella flangia della guida.",
                               wg=mm_.flange.wg, name=mm_.flange.name, screw=mm_.screw)]
                if mm_.plate_screw:
                    _txt += [_T("4 viti piastra→feed {ps} × {ln} a testa piana Phillips, a filo nella svasatura (lato guida).",
                                ps=mm_.plate_screw, ln=mm_.screw_len_label) if mm_.plate_head == "flat" else
                             _T("4 viti piastra→feed {ps} × {ln} a testa cilindrica Phillips, con la testa nella lamatura (lato guida).",
                                ps=mm_.plate_screw, ln=mm_.screw_len_label) if mm_.plate_head == "pan" else
                             _T("4 viti piastra→feed {ps} × {ln} a brugola, con la testa nella lamatura (lato guida).",
                                ps=mm_.plate_screw, ln=mm_.screw_len_label),
                             _T("Nel feed la vite entra {a} mm; foro profondo {b} mm, filettato per {c} mm.",
                                a=f"{_fm.screw_in:.1f}", b=f"{_deep:.0f}", c=f"{_fm.tap_depth:.1f}") if _deep else
                             _T("Nel feed la vite entra {a} mm; fori filettati passanti nella base di {b} mm.",
                                a=f"{_fm.screw_in:.1f}", b=f"{_tb:.2f}")]
                if any(h.kind == "dowel" for h in mm_.plate_holes):
                    _txt.append(i18n.tr("4 fori per i pin di allineamento della flangia."))
                if any(h.kind == "pin" for h in mm_.plate_holes):
                    _txt.append(i18n.tr("2 spine di centraggio piastra–feed."))
                if pl.pocket_depth > 0.005:
                    _txt.append(_T("Corpo piastrina {t} mm con tasca Ø{d} × {p} mm sul lato feed (prolunga la guida "
                                   "circolare; la parte λ/4 resta invariata).",
                                   t=f"{pl.body_t:.2f}", d=f"{pl.circ_diam:.3f}", p=f"{pl.pocket_depth:.2f}"))
                _txt.append(i18n.tr("La foratura è applicata anche al feed (PDF foglio 2 e STEP nella scheda Disegno & STEP)."))
                st.info(" ".join(_txt))
                for w_ in mm_.warnings:
                    st.warning(w_)
            base = WORK / f"plate_{wg}_{S.f_ghz:g}GHz_{pl.polarization}".replace(".", "p")
            pname = _filenames.pick(st, base.name, "plate")
            b1, b2 = st.columns(2)
            if b1.button("📄 Disegno PDF piastrina"):
                S["plate_pdf"] = Path(plate.drawing_pdf(pl, base.with_suffix(".pdf"), S.material)).read_bytes()
            if S.get("plate_pdf"):
                b1.download_button("Scarica PDF", S["plate_pdf"], file_name=pname + ".pdf", mime="application/pdf")
            if b2.button("🧊 STEP piastrina"):
                S["plate_step"] = Path(plate.export_step(pl, base.with_suffix(".step"))).read_bytes()
            if S.get("plate_step"):
                b2.download_button("Scarica .stp", S["plate_step"], file_name=pname + ".stp", mime="model/step")
            # front view preview
            fig = go.Figure()
            h = pl.outer / 2
            if pl.shape != "round" and pl.outer_r > 0.01:        # square with rounded corners
                rc = pl.outer_r
                fig.add_shape(type="path", line=dict(color="black"), fillcolor="rgba(201,162,39,0.5)",
                              path=(f"M {-h + rc},{-h} L {h - rc},{-h} Q {h},{-h} {h},{-h + rc} L {h},{h - rc} "
                                    f"Q {h},{h} {h - rc},{h} L {-h + rc},{h} Q {-h},{h} {-h},{h - rc} "
                                    f"L {-h},{-h + rc} Q {-h},{-h} {-h + rc},{-h} Z"))
            else:
                fig.add_shape(type="circle" if pl.shape == "round" else "rect", x0=-h, y0=-h, x1=h, y1=h,
                              line=dict(color="black"), fillcolor="rgba(201,162,39,0.5)")
            aa, bb = (pl.a, pl.b) if pl.polarization == "V" else (pl.b, pl.a)
            fig.add_shape(type="rect", x0=-aa / 2, y0=-bb / 2, x1=aa / 2, y1=bb / 2, line=dict(color="black"), fillcolor="white")
            fig.add_shape(type="circle", x0=-dcirc / 2, y0=-dcirc / 2, x1=dcirc / 2, y1=dcirc / 2, line=dict(dash="dash", color="gray"))
            wa, wb = (w.a_mm, w.b_mm) if pl.polarization == "V" else (w.b_mm, w.a_mm)
            fig.add_shape(type="rect", x0=-wa / 2, y0=-wb / 2, x1=wa / 2, y1=wb / 2, line=dict(dash="dot", color="blue"))
            if pl.mount is not None:
                for hl in pl.mount.plate_holes:
                    col_ = {"flange": "black", "plate": "magenta", "pin": "#8a9099"}[flanges.hole_role(hl)]   # pins: silver, never green
                    fig.add_shape(type="circle", x0=hl.x - hl.dia / 2, y0=hl.y - hl.dia / 2, x1=hl.x + hl.dia / 2,
                                  y1=hl.y + hl.dia / 2, line=dict(color=col_))
                    if hl.kind in ("cbore", "csk"):
                        fig.add_shape(type="circle", x0=hl.x - hl.cb_dia / 2, y0=hl.y - hl.cb_dia / 2, x1=hl.x + hl.cb_dia / 2,
                                      y1=hl.y + hl.cb_dia / 2, line=dict(color="magenta"))
            fig.add_annotation(x=0, y=0, ax=0 if pl.polarization == "V" else -40, ay=40 if pl.polarization == "V" else 0,
                               text="E", showarrow=True, arrowcolor="red", arrowhead=2, arrowwidth=2)
            _hv = h / FILL_3D                         # the plate fills 90 % of the square view, not a wide strip
            fig.update_layout(height=460, margin=dict(l=40, r=10, t=40, b=40),
                              xaxis=dict(range=[-_hv, _hv], title="mm", constrain="domain"),
                              yaxis=dict(range=[-_hv, _hv], scaleanchor="x", constrain="domain"), title="Vista frontale (lato feed)")
            v1, v2 = st.columns(2)
            v1.plotly_chart(fig, width="stretch")
            try:                                      # 3D model of the plate (same solid as the STEP file)
                pv, pf = plate.mesh(pl)
                from feedlab import holes3d as _h3
                _sys = S.get("mount_sys") or "metric"
                # same look and behaviour as the mounting tab: smooth metal, edges, holes with their tooltip, 90 %
                v2.plotly_chart(_mesh_fig(pv, pf, i18n.tr("Vista 3D della piastrina"), 460, (1.2, -1.4, 1.1), far=False,
                                          holes=_h3.annotate("plate", pl, current_geometry(), _sys, i18n.tr)
                                          if pl.mount is not None else None),
                                width="stretch", config=_NO_WHEEL)
                _zoom_hint(v2)
            except Exception as ex_:
                _diag.log_exc("3D view")
                v2.caption(_T("Vista 3D non disponibile: {e}", e=ex_))
            _gb = current_geometry()                  # the feed base, drilled like the plate: check the counterbores
            if holes_on and getattr(_gb, "mount", None) is not None:
                st.subheader("Feed con la base forata (3D, ruotabile)")
                _cbs = [hh for hh in _gb.mount.feed_holes if hh.kind == "cbore_back"]
                if _cbs and not _cbs[0].cb_depth:
                    st.info(_T("Fori passanti Ø{d:g} mm senza lamatura: la testa della vite si appoggia sulla base "
                               "(lato tromba); base spessa {t:.2f} mm.", d=_cbs[0].dia, t=_gb.params["flange_thickness"]))
                elif _cbs:
                    st.info(_T("Lamature sul lato tromba della base (dove escono le teste delle viti): Ø{d:g} mm, profonde "
                               "{k:g} mm; base spessa {t:.2f} mm, sotto la testa restano {r:.2f} mm.",
                               d=_cbs[0].cb_dia, k=_cbs[0].cb_depth, t=_gb.params["flange_thickness"],
                               r=_gb.params["flange_thickness"] - _cbs[0].cb_depth))
                if _cbs:
                    for _n in getattr(_gb, "notes", []) or []:          # heads under the horn, counterbore past the edge
                        if "teste delle viti" in _n or "troppo sottile per la lamatura" in _n or "sovrasta" in _n:
                            st.warning(_n)
                        elif "allargata" in _n:
                            st.info(_n)
                try:
                    bv, bf = cad.mesh(_gb)                 # whole feed, base drilled like the plate
                    from feedlab import holes3d as _h3
                    # the whole feed, base down, like the mounting tab: smooth metal, edges, holes with their tooltip,
                    # 90 % of the frame; wheel scrolls the page, Ctrl + wheel zooms (Ivan, 2026-12-04)
                    st.plotly_chart(_mesh_fig(bv, bf, i18n.tr("Feed: in basso la base (faccia verso la piastrina, z = 0) "
                                                              "con fori e lamature, in alto l'apertura"), 720,
                                              (1.6, -1.6, 0.6), far=False,
                                              holes=_h3.annotate("feed", pl, _gb, S.get("mount_sys") or "metric", i18n.tr)),
                                    width="stretch", config=_NO_WHEEL)
                    _zoom_hint()
                    st.caption("Passa col mouse su un foro per vederne diametro, filetto e lamatura. "
                               "STEP/STL e disegno PDF (foglio della flangia) riportano gli stessi fori.")
                except Exception as ex_:
                    _diag.log_exc("3D view")
                    st.caption(_T("Vista 3D non disponibile: {e}", e=ex_))
        except plate.CutoffError as ex:          # which guide, its cutoff and the size it needs (mm and inch)
            _st.error("⚠️ " + ex.text(imperial=S.get("mount_sys") == "imperial"))
        except ValueError as ex:
            st.error(str(ex))


# ---------------------------------------------------------------- coaxial input (23-6 cm, and 3 cm with SMA)
with _tab("coax"), contextlib.suppress(_Skip):
    if _X_WR:
        raise _Skip
    _need()
    st.markdown(f'<h2 class="fl-coax-h"><img src="{SMA_ICON}" alt="" '
                f'style="height:1em;vertical-align:-0.12em;margin-right:.35em">{i18n.tr("Ingresso coassiale")}</h2>',
                unsafe_allow_html=True)
    from feedlab import probe as _probe
    geo = current_geometry()
    st.caption("Il feed si alimenta con una sonda coassiale: un connettore N o SMA avvitato sulla parete della guida "
               "d'ingresso, con il pin (o un tondino saldato al pin) che entra nella guida. Il fondo della guida è "
               "chiuso da una piastra piana (backshort). FeedLab LSCX calcola dove fare i fori e li mette nel modello "
               "3D, nello STEP/STL e nel disegno PDF.")
    k1, k2 = st.columns(2)
    _cons = list(_probe.CONNECTORS)
    if S.get("coax_con") not in _cons:
        S["coax_con"] = _probe.default_connector(S.f_ghz)
    k1.radio("Connettore", _cons, horizontal=True, key="coax_con",
             help="N su 23, 13 e 9 cm (potenza, robustezza); SMA comune su 6 cm e per i soli ricevitori")
    k2.radio("Sonde", [1, 2], horizontal=True, key="coax_ports",
             format_func=lambda n: {1: i18n.tr("1 sonda (polarizzazione lineare)"),
                                    2: i18n.tr("2 sonde a 90° (doppia lineare, o circolare con ibrido 90°)")}[n])
    lau = getattr(geo, "coax", None)
    if lau is not None:
        # flange variants differ between makers (Ivan): the listed ones, or the measures of the user's connector
        _fls = list(_probe.FLANGES[lau.connector]) + [_probe.CUSTOM]
        if S.get("coax_flange") not in _fls:
            S["coax_flange"] = _fls[0]
        _fmt = {k: f"{v.flange:g} mm · {v.makers}" for k, v in _probe.FLANGES[lau.connector].items()}
        _fmt[_probe.CUSTOM] = i18n.tr("Altra: inserisco le quote del mio connettore")
        st.radio("Flangia del connettore", _fls, key="coax_flange", format_func=lambda k: _fmt[k],
                 help="i connettori da pannello a 4 fori non hanno tutti la stessa flangia: scegli quella del "
                      "modello che compri, o inserisci le quote del suo datasheet")
        if S.get("coax_flange") == _probe.CUSTOM:
            _coax_custom_section(lau)
    if lau is None:
        st.info(i18n.tr("Questo feed non ha l'ingresso coassiale."))
    else:
        con = lau.con
        z0 = float(geo.params.get("flange_thickness", 0.0))
        c1, c2 = st.columns([1, 1], gap="large")
        with c1:
            st.subheader("Posizione della sonda")
            rows = [("Ø interno guida d'ingresso", f"{lau.guide_diam:.1f} mm"),
                    ("λ in aria / λg nella guida", f"{lau.lam0:.1f} / {lau.lam_g:.1f} mm")]
            for k_, (z_, h_) in enumerate(zip(lau.probe_z, geo.coax_holes), 1):
                rows.append((_T("Sonda {n}: dal fondo interno (backshort)", n=k_),
                             f"{z_:.1f} mm ({'λg/4' if k_ == 1 else '3λg/4'})"))
                rows.append((_T("Sonda {n}: dalla base esterna del feed", n=k_), f"{h_['z']:.1f} mm, {h_['angle_deg']:.0f}°"))
            rows += [("Lunghezza della sonda (dalla parete interna)", _T("{l:.1f} mm (≈ 0,23 λ, da rifinire)", l=lau.probe_len)),
                     ("Ø della sonda", f"{lau.probe_diam:.1f} mm"),
                     ("Guida d'ingresso minima (fondo → tromba)", f"{lau.min_guide_len:.1f} mm"),
                     ("Spessore piastra di fondo", f"{z0:.1f} mm")]
            st.table({"Dato": [i18n.tr(a) for a, _ in rows], "Valore": [b for _, b in rows]})
            for w_ in _probe.check_feed(geo, lau):
                st.warning(i18n.tr(w_))
            st.caption("Regole classiche (W1GHZ, VE4MA, W2IMU): a λg/4 dal fondo il corto diventa un circuito aperto "
                       "sulla sonda e tutta la potenza va verso la tromba; la seconda sonda, ruotata di 90°, sta a "
                       "3λg/4. Dopo l'ultima sonda almeno λg/2 di guida liscia. La lunghezza della sonda si rifinisce "
                       "per il minimo S11 (misura o openEMS); una sonda più grossa dà più banda.")
        with c2:
            st.subheader(_T("Fori per il connettore {c}", c=con.name))
            st.radio("Fori di fissaggio sul feed", list(_probe.FIX_MODES), key="coax_fix", horizontal=True,
                     format_func=lambda m: {"tap": i18n.tr("filettati nella parete"),
                                            "nut": i18n.tr("passanti con vite e dado")}[m],
                     help="filettati: preforo e maschio della vite del connettore; passanti: foro di passaggio della "
                          "vite e dado all'interno (meglio con lamiera sottile). Vale per il modello 3D, lo STEP/STL "
                          "e il disegno PDF")
            _clear = _probe.clear_hole(con.screw)
            _tap = ("Fori di fissaggio filettati", _T("{s}: preforo Ø {d:.2f} mm, poi maschio", s=con.screw, d=con.tap_drill))
            _nut = ("Fori di fissaggio passanti", _T("Ø {d:.1f} mm, vite {s} e dado all'interno", d=_clear, s=con.screw))
            hrows = [("Foro centrale (passa il PTFE)", f"Ø {con.ptfe_diam:.1f} mm"),
                     ("Flangia quadrata del connettore", f"{con.flange:.1f} × {con.flange:.1f} mm"),
                     ("Interasse dei 4 fori di fissaggio", f"{con.spacing:.2f} mm"),
                     ("Fori della flangia del connettore", _T("Ø {d:.2f} mm: la vite {s} passa", d=con.fix_hole, s=con.screw)),
                     *((_tap, ("… oppure passanti con dado", _nut[1])) if lau.fix == "tap" else
                       (_nut, ("… oppure filettati", _tap[1]))),
                     ("Lunghezza delle viti", _T("{s} × {l} mm (almeno {n:.1f} mm)", s=con.screw,
                                                  l=_probe.seat_info(lau)["screw_len"], n=_probe.seat_info(lau)["screw_need"])),
                     ("Pin centrale del connettore", f"Ø {con.pin_diam:.2f} mm"),
                     ("Frequenza massima del connettore", f"{con.f_max_ghz:g} GHz")]
            st.table({"Dato": [i18n.tr(a) for a, _ in hrows], "Valore": [b for _, b in hrows]})
            st.markdown("**" + i18n.tr("Come si monta") + "**")
            st.markdown("\n".join(f"{i}. {i18n.tr(t_)}" for i, t_ in enumerate([
                "Traccia sul tubo la quota della sonda (dalla base) e la generatrice del connettore; per due sonde la "
                "seconda è a 90° attorno al tubo.",
                "Fora il centro al diametro del PTFE, poi appoggia il connettore e segna i 4 fori di fissaggio.",
                "Fora e filetta i 4 fori (oppure passanti, con i dadi all'interno; nella guida sporgono poco e "
                "non disturbano a queste frequenze).",
                "Salda al pin un tondino di ottone o rame del diametro indicato e taglialo un po' più lungo del "
                "valore calcolato: si accorcia a piccoli passi misurando S11.",
                "Chiudi il fondo con la piastra (backshort): deve fare un buon contatto su tutto il giro."], 1)))
            st.markdown("**" + i18n.tr("Connettori consigliati") + "**")
            _parts, _srcs = con.parts, list(con.sources)
            if lau.connector == "N" and S.get("coax_flange") == "17.5":
                _parts = [("Coax-Connectors", "25-371-2-B3", "flangia 17,5 mm, fori 12,7 mm, 0-11 GHz"),
                          ("G-Wave", "N-KFD0901", "flangia 17,5 mm, fori 12,7 mm, DC-18 GHz")]
                _srcs = [_probe.FLANGES["N"]["17.5"].source,
                         "https://gwavetech.com/products/n-female-connector-with-4-hole-flange-hole-spacing-12-7mm-dc-18ghz"]
            st.markdown("\n".join(f"- {mk} **{code}**: {i18n.tr(note)}" for mk, code, note in _parts))
            st.caption(i18n.tr("Quote dai disegni dei costruttori; prima di forare controlla il datasheet del "
                               "connettore che compri.") + " " + " · ".join(f"[{i + 1}]({u})" for i, u in enumerate(_srcs)))
        if lau.ports == 2:
            st.info(i18n.tr("Polarizzazione circolare: le due sonde vanno a un ibrido 90° esterno (porte RHCP e LHCP); "
                            "i cavi tra sonde e ibrido devono avere la stessa lunghezza elettrica."))
        _coax_seat_section(geo, lau)
        _coax_3d_section(geo, lau)
        _rx_chain_section(geo, lau)

# ---------------------------------------------------------------- credits
# ---------------------------------------------------------------- project outputs
@_fragment
def _compare_section():
    """📊 Several project files side by side: table, E/H patterns, S11 and efficiency factors (no recalculation)."""
    from feedlab import compare as _cmp
    st.subheader("📊 Confronta progetti")
    st.caption("Metti a confronto due o più file di progetto (.json), anche fatti con f/D, frequenze o parabole diverse: "
               "FeedLab usa i risultati salvati nei file, senza ricalcolare.")
    ups = st.file_uploader("File di progetto da confrontare", type=["json"], accept_multiple_files=True, key="cmp_up")
    use_cur = st.checkbox("Includi il progetto aperto", value=True, key="cmp_cur", disabled=bool(_missing()))
    entries, errs = [], []
    if use_cur and not _missing():
        try:
            from feedlab import project as _project
            _sig = repr(_project_snapshot())
            if S.get("cmp_cur_sig") != _sig:          # the open design is computed again only when it changed
                S["cmp_cur_data"] = _project.build(_project_snapshot(), current_geometry(), _fd_design())
                S["cmp_cur_sig"] = _sig
            entries.append(_cmp.entry(S["cmp_cur_data"], i18n.tr("Progetto aperto")))
        except Exception as e:
            _diag.log_exc("open project for the comparison")
            errs.append(f"{i18n.tr('Progetto aperto')}: {e}")
    for u in ups or []:
        try:
            entries.append(_cmp.entry(u.getvalue(), u.name))
        except Exception as e:
            errs.append(f"{u.name}: {e}")
    for name, data in (S.get("cmp_extra") or {}).items():
        try:
            entries.append(_cmp.entry(data, name))
        except Exception as e:
            errs.append(f"{name}: {e}")
    if S.get("cmp_extra"):
        if st.button(_T("🗑️ Togli dal confronto i {n} progetti del repository", n=len(S["cmp_extra"])), key="cmp_clr"):
            S["cmp_extra"] = {}
            st.rerun()
    for e in errs:
        st.warning(i18n.tr("File non valido") + f": {e}")
    if len(entries) < 2:
        st.info("Carica almeno due progetti (o uno più il progetto aperto) per vederli a confronto.")
        return
    entries = _cmp.unique_names(entries)
    head, rows, marks = _cmp.table(entries)
    import html as _h
    _col = {1: "background:#c8f0c8;color:#000", -1: "background:#f6d0d0;color:#000", 0: ""}
    body = "".join("<tr>" + "".join(
        f'<td style="{_col[marks[r][c - 2]] if c >= 2 else ""}">{_h.escape(i18n.tr(v) if c < 2 or r < 5 else v)}</td>'
        for c, v in enumerate(row)) + "</tr>" for r, row in enumerate(rows))
    _st.html('<style>.cmpt{border-collapse:collapse;font-size:13px;overflow-x:auto;display:block}'
             '.cmpt th{background:#2e5c8a;color:#fff;padding:5px 8px;text-align:left}'
             '.cmpt td{padding:4px 8px;border-top:1px solid #ccc5;white-space:nowrap}</style>'
             '<table class="cmpt"><tr>' + "".join(f"<th>{_h.escape(i18n.tr(h))}</th>" for h in head) + "</tr>"
             + body + "</table>")
    st.caption("🟩 il valore migliore · 🟥 il peggiore, sulle righe dove più alto (o più basso) è meglio.")
    for line in _cmp.deltas(entries):
        st.markdown("• " + line)
    _palette = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b", "#e377c2", "#17becf"]
    c1, c2 = st.columns(2)
    fig = go.Figure()
    for k, e in enumerate(entries):
        pt = _cmp.pattern(e)
        if pt is None:
            continue
        th, E, H = pt
        col = _palette[k % len(_palette)]
        fig.add_trace(go.Scatter(x=th, y=E, name=f"{e.name} · E", line=dict(color=col)))
        fig.add_trace(go.Scatter(x=th, y=H, name=f"{e.name} · H", line=dict(color=col, dash="dash")))
    fig.update_layout(title=i18n.tr("Lobo del feed: piano E (continuo) e H (tratteggio)"), height=420,
                      xaxis_title="θ (°)", yaxis_title="dB", yaxis=dict(range=[-40, 1]), xaxis=dict(range=[0, 180]),
                      legend=dict(orientation="h", y=-0.25), margin=dict(t=40, b=10))
    c1.plotly_chart(fig, width="stretch")
    fig2 = go.Figure()
    for k, e in enumerate(entries):
        fac = _cmp.efficiency_factors(e)
        if fac:
            fig2.add_trace(go.Bar(x=[i18n.tr(x) for x in fac], y=list(fac.values()), name=e.name,
                                  marker_color=_palette[k % len(_palette)]))
    fig2.update_layout(title=i18n.tr("Fattori dell'efficienza (%)"), barmode="group", height=420,
                       yaxis=dict(range=[min([70.0] + [v for t in fig2.data for v in t.y]) - 2, 100.5]),
                       legend=dict(orientation="h", y=-0.25), margin=dict(t=40, b=10))
    c2.plotly_chart(fig2, width="stretch")
    curves = [(e, _cmp.s11_curve(e)) for e in entries]
    curves = [(e, c) for e, c in curves if c is not None]
    if curves:
        fig3 = go.Figure()
        for k, (e, (f, d)) in enumerate(curves):
            fig3.add_trace(go.Scatter(x=f, y=d, name=e.name, line=dict(color=_palette[entries.index(e) % len(_palette)])))
        fig3.add_hline(y=-15, line=dict(dash="dot", color="gray"))
        fig3.update_layout(title=i18n.tr("S11 in banda (simulatore rapido)"), height=360, xaxis_title="f (GHz)",
                           yaxis_title="S11 (dB)", margin=dict(t=40, b=10))
        st.plotly_chart(fig3, width="stretch")
    st.download_button("⬇️ Tabella del confronto (CSV)", _cmp.csv_text(entries).encode("utf-8"),
                       file_name=f"FeedLab_{'comparison' if i18n.get_lang() == 'en' else 'confronto'}.csv", mime="text/csv", key="cmp_csv")


def _out_save(files: dict, name: str) -> None:
    """Project outputs → <output folder>/<name>/; the result is shown under the generated files."""
    try:
        d = _outdir.save(files, name)
        S["outputs_saved"] = ("ok", name, str(d), len(files))
    except Exception as e:
        _diag.log_exc("saving project outputs to the output folder")
        S["outputs_saved"] = ("err", name, str(e))


with _tab("output"):
    st.header("📦 Output di progetto")
    st.caption("Scegli quali documenti generare: PDF delle simulazioni e dei disegni, tabella di tutte le quote e i dati, "
               "risultati openEMS, report completo e il file di progetto (.json), che si può scambiare e riaprire in "
               "FeedLab.")
    if _missing():
        st.info(_T("Per iniziare seleziona: {m}.", m=", ".join(i18n.tr(x) for x in _missing())))
    else:
        from feedlab import project as _project, report as _report
        # 3 cm with a WR output, as in FeedLab 1.1.0: mechanical feasibility of feed + plate before the files
        if _X_WR and len(_QUOTE_PARTS) == 3:
            try:
                _production_check(*_QUOTE_PARTS)
            except Exception as ex_:
                _diag.log_exc("production check")
                st.caption(_T("Controllo di produzione non disponibile: {e}", e=ex_))
        # Grouped by kind: report, simulations, drawings, fabrication files, data (same order in every language).
        OUT_GROUPS = [
            (None, [("full", "📄 Report completo di progetto (PDF)", True)]),
            ("Simulazioni", [("sims", "📈 Simulazioni veloci del feed (PDF)", False),
                             ("openems", "🖥️ Simulazioni openEMS del feed (PDF)", False),
                             ("dish", "📡 Parabola: dati ed efficienza (PDF)", False),
                             ("simx", "🧪 Script per simulatori: openEMS + macro CST", False)]),
            ("Disegni meccanici", [("feed", "📐 Disegno del feed (PDF)", False),
                                   *([("plate", "🔲 Disegno della piastrina λ/4 (PDF)", False),
                                      ("assembly", "🔩 Montaggio feed + piastrina (PDF)", False)] if _X_WR else [])]),
            ("File di produzione", [("cad", "🧊 Modello 3D del feed (STEP + STL)", False),
                                    *([("plate3d", "🧊 Modello 3D della piastrina (STEP + STL)", False)] if _X_WR else [])]),
            ("Dati", [("data", "📋 Tabella di tutte le quote e i dati (PDF + CSV)", False),
                      ("json", "💾 File di progetto (.json)", True)]),
        ]
        OUT = [it for _g, items in OUT_GROUPS for it in items]
        for k, _lab, dflt in OUT:
            S.setdefault(f"out_{k}", dflt)
        S["out_all"] = all(S.get(f"out_{k}") for k, _l, _d in OUT)

        def _out_all_cb():
            for k, _l, _d in OUT:
                S[f"out_{k}"] = S["out_all"]
        st.checkbox("✅ Seleziona tutto (pacchetto completo)", key="out_all", on_change=_out_all_cb)
        pick = {}
        for k, lab, _d in OUT_GROUPS[0][1]:
            pick[k] = st.checkbox(lab, key=f"out_{k}")
        _groups = OUT_GROUPS[1:]
        _gcols = [c for _r in range(0, len(_groups), 2) for c in st.columns(2)]      # 2 x 2, read row by row
        for col, (g, items) in zip(_gcols, _groups):
            col.markdown(f"**{i18n.tr(g)}**")
            for k, lab, _d in items:
                pick[k] = col.checkbox(lab, key=f"out_{k}")
        if not S.get("wr_wg") or not S.get("plate_rf"):
            st.caption(i18n.tr("La piastrina si include dopo aver scelto la guida d'onda nella barra laterale."))
        if S.get("coax_seat") == "saddle":
            st.caption(i18n.tr("Con il modello 3D del feed ci sono anche lo STEP e l'STL dell'adattatore a sella del "
                               "connettore (alluminio CNC)."))
        base_name = f"FeedLab_{S.feed_kind}_{S.f_ghz:.3f}GHz"
        out_name = _filenames.pick(st, base_name, "outputs")
        try:
            _odir, _ofb = _outdir.default_dir()
        except OSError:
            _odir, _ofb = None, False
        S.setdefault("out_save", True)
        st.checkbox("💾 Salva anche nella cartella output", key="out_save", disabled=_odir is None,
                    help=i18n.tr("I file vanno in una sottocartella col nome scelto qui sopra; "
                                 "quelli con lo stesso nome vengono sostituiti."))
        if _odir is None:
            st.caption("Nessuna cartella scrivibile per salvare i file: usa i pulsanti di download.")
        else:
            st.caption(_T("📁 Cartella: `{p}`", p=_odir / out_name))
            if _ofb:
                st.caption(_T("La cartella di installazione ({p}) è in sola lettura, per questo i file vanno in "
                              "Documenti.", p=_outdir.install_dir()))
        if st.button("⚙️ Genera", type="primary", key="out_go"):
            files = {}
            with st.spinner("Calcolo del progetto e generazione dei documenti…"):
                geo_o = current_geometry()
                proj = _project.build(_project_snapshot(), geo_o, _fd_design())
                _project.save_auto(proj)
                wdir = WORK / "outputs"
                wdir.mkdir(exist_ok=True)
                jobs = {"full": lambda: _report.full_pdf(proj, S, geo_o, wdir), "sims": lambda: _report.sims_pdf(proj),
                        "feed": lambda: _report.feed_pdf(proj, geo_o, wdir), "dish": lambda: _report.dish_pdf(proj),
                        "plate": lambda: _report.plate_pdf(S, proj, wdir), "assembly": lambda: _report.assembly_pdf(proj, S),
                        "data": lambda: _report.data_pdf(proj), "openems": lambda: _report.openems_pdf(proj)}
                _en = i18n.get_lang() == "en"       # file names in the language of the interface
                names = ({"full": "full_report", "sims": "simulations", "feed": "feed", "dish": "dish",
                          "plate": "plate", "assembly": "feed_plate", "data": "data", "openems": "openems"} if _en else
                         {"full": "report_completo", "sims": "simulazioni", "feed": "feed", "dish": "parabola",
                          "plate": "piastrina", "assembly": "feed_piastrina", "data": "dati", "openems": "openems"})
                _pl, _da = ("plate", "data") if _en else ("piastrina", "dati")
                for k, fn in jobs.items():
                    if pick.get(k):
                        try:
                            b = fn()
                            if b:
                                files[f"{base_name}_{names[k]}.pdf"] = b
                        except Exception as e:
                            _diag.log_exc(f"project output {k}")
                            st.warning(f"{i18n.tr(dict((a, b) for a, b, _ in OUT)[k])}: {e}")
                if pick.get("plate3d"):
                    try:
                        b = _report.plate_step(S, proj, wdir)
                        if b:
                            files[f"{base_name}_{_pl}.stp"] = b
                        b = _report.plate_stl(S, proj, wdir)
                        if b:
                            files[f"{base_name}_{_pl}.stl"] = b
                    except Exception as e:
                        _diag.log_exc("project output plate STEP/STL")
                        st.warning(f"STEP/STL: {e}")
                if pick.get("data"):
                    files[f"{base_name}_{_da}.csv"] = _report.data_csv(proj)
                if pick.get("json"):
                    files[f"{base_name}.feedlab.json"] = _project.to_json(proj)
                if pick.get("cad"):
                    try:
                        files[f"{base_name}.stp"] = cad.export_step(geo_o, wdir / "feed.step").read_bytes()
                        files[f"{base_name}.stl"] = cad.export_stl(geo_o, wdir / "feed.stl").read_bytes()
                        if getattr(getattr(geo_o, "coax", None), "seat", "") == "saddle":   # connector saddle, CNC aluminium
                            _sa = "saddle_adapter" if _en else "adattatore_sella"
                            files[f"{base_name}_{_sa}.stp"] = cad.export_saddle(geo_o, wdir / "sella.step").read_bytes()
                            files[f"{base_name}_{_sa}.stl"] = cad.export_saddle(geo_o, wdir / "sella.stl", "stl").read_bytes()
                    except Exception as e:
                        _diag.log_exc("project output STEP/STL")
                        st.warning(f"STEP/STL: {e}")
                if pick.get("simx") and _sim_export.supported(geo_o):
                    files[f"{base_name}_openems.zip"] = _sim_export.openems_zip(geo_o)
                    files[f"{base_name}_cst.zip"] = _sim_export.cst_zip(geo_o, name=base_name)
            S["outputs"] = files
            S["outputs_base"] = base_name
            S.pop("outputs_saved", None)
            if files and S.get("out_save") and _odir is not None:
                _out_save(files, out_name)
        if S.get("outputs"):
            _ob = S.get("outputs_base", base_name)
            files = {(out_name + n[len(_ob):] if n.startswith(_ob) else n): d for n, d in S["outputs"].items()}
            st.success(_T("{n} file pronti.", n=len(files)) if len(files) != 1 else i18n.tr("1 file pronto."))
            _sv = S.get("outputs_saved")
            if _sv and _sv[0] == "ok" and _sv[1] == out_name:
                st.info(_T("💾 {n} file salvati in: `{p}`", n=_sv[3], p=_sv[2]) if _sv[3] != 1
                        else _T("💾 1 file salvato in: `{p}`", p=_sv[2]))
                if st.button("📂 Apri la cartella", key="out_open_dir"):
                    if not _outdir.open_folder(Path(_sv[2])):
                        st.warning("Non riesco ad aprire la cartella: aprila dal percorso qui sopra.")
            elif _sv and _sv[0] == "err":
                st.warning(_T("Salvataggio nella cartella output non riuscito: {e}", e=_sv[2]))
            if _odir is not None and not (_sv and _sv[0] == "ok" and _sv[1] == out_name):
                if st.button("💾 Salva nella cartella output", key="out_save_now"):
                    _out_save(files, out_name)
                    st.rerun()
            st.download_button("⬇️ Scarica tutto (ZIP)", _report.zip_all(files), file_name=f"{out_name}.zip",
                               mime="application/zip", type="primary")
            for name, data in files.items():
                mime = ("application/pdf" if name.endswith(".pdf") else "application/json" if name.endswith(".json")
                        else "text/csv" if name.endswith(".csv") else "application/zip" if name.endswith(".zip")
                        else "application/octet-stream")
                st.download_button(f"⬇️ {name}", data, file_name=name, mime=mime, key=f"dl_{name}")
        # price ESTIMATE, package for the quote and online workshops (as in FeedLab, adapted to sheet + tube feeds)
        if _X_WR:       # 3 cm with a WR output: FeedLab's CNC estimate of feed + plate and the CNC workshops
            if len(_QUOTE_PARTS) == 3:
                try:
                    _quote_section_cnc(*_QUOTE_PARTS[:2])
                except Exception as ex_:
                    _diag.log_exc("cost estimate")
                    st.caption(_T("Stima dei costi non disponibile: {e}", e=ex_))
            else:
                st.caption("La stima del prezzo compare dopo aver scelto lo schema di montaggio nella scheda 🔩 Montaggio feed + piastrina.")
        else:
            try:
                _quote_section(current_geometry())
            except Exception as ex_:
                _diag.log_exc("cost estimate")
                st.caption(_T("Stima dei costi non disponibile: {e}", e=ex_))
    st.divider()
    # the three ways to open a project, side by side (they wrap on narrow windows)
    _oc = st.columns(3, gap="large")
    with _oc[0]:
        st.subheader("📂 Apri un file di progetto")
        up = st.file_uploader("File di progetto FeedLab (.json)", type=["json"], key="proj_up")

        def _open_cb():
            """Runs before the widgets are drawn: only here their values (band, material…) may be set."""
            try:
                from feedlab import project as _project
                _apply_project(_project.load(S["proj_up"].getvalue()))
                S["proj_msg"] = ("ok", None)
            except _project.ProjectRefused as e:
                S["proj_msg"] = ("retired", e.message())
            except Exception as e:
                _diag.log_exc("opening a project file")
                S["proj_msg"] = ("err", str(e))
        st.button("📂 Apri progetto", key="proj_open", disabled=up is None, on_click=_open_cb)
        _pm = S.pop("proj_msg", None)
        if _pm and _pm[0] == "ok":
            st.success("Progetto aperto.")
        elif _pm and _pm[0] == "retired":
            st.error(_pm[1])
        elif _pm:
            st.error(i18n.tr("File non valido") + f": {_pm[1]}")
    with _oc[1]:
        st.subheader("📁 Apri dai miei feed")
        st.caption("Progetti salvati da FeedLab nella cartella output, i più recenti in cima.")
        try:
            _recent = _outdir.project_files()
        except Exception:
            _diag.log_exc("list of the project files in the output folder")
            _recent = []
        if _recent:
            def _rel(i):
                f, b = _recent[i]
                try:
                    r = f.relative_to(b)
                except ValueError:
                    r = Path(f.name)
                return f"{r.as_posix()}   ({time.strftime('%Y-%m-%d %H:%M', time.localtime(f.stat().st_mtime))})"
            _st.selectbox(_T("1 progetto") if len(_recent) == 1 else _T("{n} progetti", n=len(_recent)),        # raw streamlit: file names must not be translated
                          range(len(_recent)), key="proj_recent", format_func=_rel)

            def _open_recent_cb():
                try:
                    from feedlab import project as _project
                    f = _recent[S["proj_recent"]][0]
                    _apply_project(_project.load(f.read_bytes()))
                    S["proj_msg_mine"] = ("ok", None)
                except _project.ProjectRefused as e:
                    S["proj_msg_mine"] = ("retired", e.message())
                except Exception as e:
                    _diag.log_exc("opening a project file from the output folder")
                    S["proj_msg_mine"] = ("err", str(e))
            st.button("📂 Apri in FeedLab", key="proj_open_recent", on_click=_open_recent_cb)
            _pm = S.pop("proj_msg_mine", None)
            if _pm and _pm[0] == "ok":
                st.success("Progetto aperto.")
            elif _pm and _pm[0] == "retired":
                st.error(_pm[1])
            elif _pm:
                st.error(i18n.tr("File non valido") + f": {_pm[1]}")
        else:
            st.info("Nessun progetto nella cartella output: i progetti compaiono qui dopo «⚙️ Genera».")
    with _oc[2]:
        st.subheader("🌐 Progetti dal repository pubblico")
        from feedlab import public_projects as _pub
        st.caption(_T("Progetti pronti (file di progetto, disegno PDF e modello STEP) nella cartella [projects]({url}) "
                      "del repository GitHub di FeedLab: nuovi progetti compaiono lì senza aggiornare FeedLab.",
                      url=_pub.PAGE))
        if st.button("🌐 Mostra i progetti", key="pub_list_btn"):
            try:
                S["pub_list"] = _pub.list_projects()
                S.pop("pub_err", None)
            except Exception as e:
                _diag.log_exc("list of the public projects")
                S["pub_err"] = str(e)
        if S.get("pub_err"):
            st.warning(_T("Repository non raggiungibile ({e}): apri la cartella dal browser: {url}", e=S["pub_err"], url=_pub.PAGE))
        if S.get("pub_list"):
            _pl = S["pub_list"]
            _pick = st.selectbox(_T("1 progetto") if len(_pl) == 1 else _T("{n} progetti", n=len(_pl)), range(len(_pl)), key="pub_pick",
                                 format_func=lambda i: (_pl[i]["folder"] + " / " if _pl[i]["folder"] else "") + _pl[i]["name"])

            def _pub_open_cb():
                try:
                    from feedlab import project as _project
                    _apply_project(_project.load(_pub.download(S["pub_list"][S["pub_pick"]]["path"])))
                    S["proj_msg_pub"] = ("ok", None)
                except _project.ProjectRefused as e:
                    S["proj_msg_pub"] = ("retired", e.message())
                except Exception as e:
                    _diag.log_exc("opening a public project")
                    S["proj_msg_pub"] = ("err", str(e))
            st.button("📂 Apri in FeedLab", key="pub_open", on_click=_pub_open_cb, type="primary")
            _pm = S.pop("proj_msg_pub", None)
            if _pm and _pm[0] == "ok":
                st.success("Progetto aperto.")
            elif _pm and _pm[0] == "retired":
                st.error(_pm[1])
            elif _pm:
                st.error(i18n.tr("File non valido") + f": {_pm[1]}")
            c = st.columns(2)              # one level of nesting inside the outer columns
            if _pl[_pick].get("pdf"):
                c[0].link_button("📄 Disegno PDF", _pl[_pick]["pdf"])
            if _pl[_pick].get("step"):
                c[1].link_button("🧊 Modello STEP", _pl[_pick]["step"])
            if st.button("📊 Aggiungi al confronto", key="pub_cmp", help="mette questo progetto nel confronto qui sotto"):
                try:
                    _it = S["pub_list"][S["pub_pick"]]
                    S.setdefault("cmp_extra", {})[_it["name"]] = _pub.download(_it["path"])
                except Exception as e:
                    _diag.log_exc("adding a public project to the comparison")
                    st.warning(str(e))

    st.divider()
    _compare_section()

# ---------------------------------------------------------------- measurements vs simulation
def _measure_sim_s11(f_lo, f_hi):
    """Simulated S11 curves over the measured range: fast mode matching (where available) and openEMS (if loaded)."""
    out = []
    geo = current_geometry()
    if not isinstance(geo, geometry.RectHornGeometry) and geo.kind in geometry.MODEMATCH_OK:
        a, b = max(f_lo, 0.85 * S.f_ghz), min(f_hi, 1.15 * S.f_ghz)
        if b > a:
            mm = run_modematch(tuple(geo.staircase()), tuple(np.linspace(a, b, 31)), 16)
            out.append(("FeedLab rapido", mm.f_ghz, mm.s11_db))
    fw = S.get("fullwave")
    if fw is not None and fw.get("s11") is not None:
        out.append(("openEMS", fw["freq_ghz"], 20 * np.log10(np.abs(fw["s11"]) + 1e-15)))
    return out


def _measure_sim_pattern():
    fw = S.get("fullwave")
    if fw is not None:
        return fw["pattern"], "openEMS"
    geo = current_geometry()
    is_rect = isinstance(geo, geometry.RectHornGeometry)
    if not is_rect and geo.kind not in geometry.MODEMATCH_OK:
        return None, ""
    pat, _ = quick_pattern(geo.kind, tuple(geo.staircase()) if not is_rect else (), S.f_ghz,
                           (geo.params["a"], geo.params["b"], geo.params["aperture_H"], geo.params["aperture_E"],
                            geo.params["axial_length"]) if is_rect else None)
    return pat, "FeedLab rapido"


@_fragment
def _measure_tab(geo, dish, f0):
    """Measurements are only shown here: their widgets rerun this tab only (saved in the project at the next full run)."""
    from feedlab import app_measure
    app_measure.render(S, geo, dish, f0, _measure_sim_s11, _measure_sim_pattern)


with _tab("measure"), contextlib.suppress(_Skip):
    _need()
    _measure_tab(current_geometry(), S.dish or wizard.dish_from_prime(600, 0.6), S.f_ghz)

# ---------------------------------------------------------------- septum feeds (FeedLab LSCX, phase 2)
with _tab("septum"), contextlib.suppress(_Skip):
    if _X:                                           # 3 cm = FeedLab 1.1.0: no septum tab
        raise _Skip
    from feedlab import app_septum
    app_septum.render(S)

with _tab("credits"):
    from feedlab import credits as _credits
    _credits.render(st)

# the mounting and plate tabs run after the 3D model and drawing tabs: when they changed the drilling, the page runs
# once more so that those tabs show the holes just chosen (check 1.0.4: «Base del feed senza fori» and a 3D model
# without holes right after choosing a scheme). At most one extra run in a row, so a config that kept changing
# could never loop.
if S.pop("_mount_changed", False) and not S.get("_mount_rerun"):
    S["_mount_rerun"] = True
    st.rerun()
S["_mount_rerun"] = False
