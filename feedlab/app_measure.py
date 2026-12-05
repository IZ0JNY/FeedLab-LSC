# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Tab "Measurements vs simulation": the S11 of a VNA, the radiation pattern measured in the E and H planes and
the sun noise / cold sky Y factor, each laid over what FeedLab simulates for the same feed and dish.

The measured data go in S["measurements"] and are saved in the project file (.json)."""
from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go
import streamlit as _st

from feedlab import efficiency, i18n, measure, noise, reflector
from feedlab.measure_guide import GUIDE
from feedlab.waveguide import wavelength_mm

st = i18n.wrap(_st)

VERDICT_ICON = {"buono": "🟢", "discreto": "🟡", "scarso": "🔴"}
# number widgets of the noise section: key -> default (also restored from a project file)
NOISE_KEYS = {"el": 40.0, "nf": None, "line": 0.1, "tg": 290.0, "zen": None, "rms": 0.1, "y_cold": None,
              "y_sun": None, "flux_mode": "f", "flux": None, "s88": None, "s154": None,
              "s1415": None, "s2695": None, "s4995": None, "s8800": None}


def _T(tpl: str, **kw) -> str:
    return i18n.tr(tpl).format(**kw)


def _meas(S) -> dict:
    if not isinstance(S.get("measurements"), dict):
        S["measurements"] = {}
    return S["measurements"]


def restore_widgets(S) -> None:
    """After opening a project: put the saved measurements back in the widgets of the tab."""
    m = S.get("measurements") or {}
    for k, v in (m.get("noise") or {}).items():
        if k in NOISE_KEYS:
            S[f"meas_{k}"] = v
    S["meas_pat_text"] = (m.get("pattern") or {}).get("text", "")
    S["meas_cable"] = (m.get("s11") or {}).get("cable_loss_db", 0.0)


def _guide(section: str, title: str = "📘 Come fare la misura"):
    with st.expander(title):
        _st.markdown(GUIDE[section]["en" if i18n.get_lang() == "en" else "it"])


def _verdict(title: str, lvl: str, causes: list[str]):
    st.markdown(_T("**{t}: accordo {v}** {i}", t=i18n.tr(title), v=i18n.tr(lvl), i=VERDICT_ICON[lvl]))
    for c in causes:
        st.markdown("- " + i18n.tr(c))


def _fmt(v, f="{:.1f}", none="—"):
    return none if v is None else f.format(v)


# ---------------------------------------------------------------- 1. S11
def _s11_section(S, f0, sim_s11):
    _guide("s11")
    m = _meas(S)
    up = st.file_uploader("File della misura S11 (Touchstone .s1p/.s2p o CSV frequenza, dB)",
                          type=["s1p", "s2p", "csv", "txt"], key=f"meas_s11_file_{S.get('meas_s11_n', 0)}")
    if up is not None and (m.get("s11") or {}).get("source") != up.name + str(up.size):
        try:
            d = measure.parse_touchstone(up.getvalue().decode("utf-8", errors="replace"))
            m["s11"] = {"source": up.name + str(up.size), "name": up.name, "f_ghz": d["f_ghz"].tolist(),
                        "s11_db": d["s11_db"].tolist(), "cable_loss_db": S.get("meas_cable", 0.0)}
        except Exception as e:
            st.error(_T("File non leggibile: {e}", e=i18n.tr(str(e))))
    s = m.get("s11")
    if not s:
        st.info("Carica la misura di S11 per sovrapporla alla simulazione.")
        return None
    c1, c2 = st.columns([3, 1])
    c1.caption(_T("Misura: {n} · {k} punti · {a:.3f}–{b:.3f} GHz", n=s.get("name", ""), k=len(s["f_ghz"]),
                  a=min(s["f_ghz"]), b=max(s["f_ghz"])))
    if c2.button("🗑️ Rimuovi misura S11", key="meas_s11_del"):
        m.pop("s11", None)
        S["meas_s11_n"] = S.get("meas_s11_n", 0) + 1
        _st.rerun()
    S.setdefault("meas_cable", float(s.get("cable_loss_db") or 0.0))
    cab = st.number_input("Perdita di cavo e adattatore non calibrati, sola andata (dB)", 0.0, 10.0, step=0.1,
                          key="meas_cable", help="0 se hai calibrato al piano della flangia; la misura viene "
                                                 "corretta di 2× questo valore")
    s["cable_loss_db"] = cab
    f_m = np.array(s["f_ghz"])
    db_m = measure.correct_cable(s["s11_db"], cab)
    curves = sim_s11(float(f_m.min()), float(f_m.max()))
    fig = go.Figure(go.Scatter(x=f_m, y=db_m, name="Misurato", line=dict(width=3)))
    for name, f, db in curves:
        fig.add_trace(go.Scatter(x=f, y=db, name=name, line=dict(dash="dash")))
    fig.add_vline(x=f0, line_dash="dot")
    for lvl in (-15, -20):
        fig.add_hline(y=lvl, line_dash="dot", line_color="gray")
    lo = min([float(np.min(db_m))] + [float(np.min(c[2])) for c in curves])
    fig.update_layout(title="S11: misura e simulazione", xaxis_title="GHz", yaxis_title="dB", height=380,
                      yaxis_range=[min(-40, lo - 3), 0])
    st.plotly_chart(fig, width="stretch")
    if not curves:
        st.warning("Nessuna curva S11 simulata per questo feed: carica una simulazione openEMS nella scheda "
                   "Full-wave openEMS (pulsante ↪️ Usa questo lobo nelle altre schede).")
        return None
    out = {}
    rows = []
    for name, f, db in curves:
        try:
            c = measure.s11_compare(f_m, db_m, f, db, f0)
        except ValueError as e:
            st.warning(f"{i18n.tr(name)}: {i18n.tr(str(e))}")
            continue
        lvl, causes = measure.s11_verdict(c)
        bw = lambda b: "—" if not b else f"{b[0]:.3f}–{b[1]:.3f}"  # noqa: E731
        rows.append({"Confronto": name, "S11 a f0 misura / sim (dB)": f"{_fmt(c['meas_f0_db'])} / {_fmt(c['sim_f0_db'])}",
                     "Minimo misura (GHz, dB)": f"{c['meas_min_f']:.3f}, {c['meas_min_db']:.1f}",
                     "Minimo sim (GHz, dB)": f"{c['sim_min_f']:.3f}, {c['sim_min_db']:.1f}",
                     "Spostamento risonanza": "—" if c["shift_mhz"] is None else f"{c['shift_mhz']:+.0f} MHz ({c['shift_pct']:+.2f} %)",
                     "Scarto RMS / medio (dB)": f"{c['rms_db']:.1f} / {c['mean_db']:+.1f}",
                     "Banda < −15 dB misura (GHz)": bw(c["meas_bw15"]), "Banda < −15 dB sim (GHz)": bw(c["sim_bw15"]),
                     "Accordo": f"{VERDICT_ICON[lvl]} {lvl}"})
        out[name] = {"verdict": lvl, "rms_db": c["rms_db"], "mean_db": c["mean_db"], "shift_mhz": c["shift_mhz"],
                     "meas_f0_db": c["meas_f0_db"], "sim_f0_db": c["sim_f0_db"]}
        last = (name, lvl, causes)
    if not rows:
        return None
    st.dataframe(rows, hide_index=True, width="stretch")
    _verdict("S11", last[1], last[2])
    return out


# ---------------------------------------------------------------- 2. radiation pattern
def _pattern_section(S, geo, dish, f0, sim_pattern):
    _guide("pattern")
    lam = wavelength_mm(f0)
    p = getattr(geo, "params", {}) or {}
    ap = max(2 * getattr(geo, "r_aperture", 0.0), p.get("aperture_H", 0.0) or 0.0, p.get("aperture_E", 0.0) or 0.0)
    if ap:
        st.caption(_T("Distanza minima sorgente-feed: {d:.2f} m (2D²/λ con l'apertura del feed Ø{a:.1f} mm; se la "
                      "tromba sorgente è più grande usa la sua misura) e comunque più di 10 λ = {l:.2f} m.",
                      d=max(measure.far_field_distance_m(ap, f0), 10 * lam / 1000), a=ap, l=10 * lam / 1000))
    m = _meas(S)
    S.setdefault("meas_pat_text", (m.get("pattern") or {}).get("text", ""))
    c1, c2 = st.columns([3, 1])
    txt = c1.text_area("Tabella misurata: angolo; livello E; livello H (dB, una riga per angolo)", height=180,
                       key="meas_pat_text", placeholder="-90; -28.5; -31.0\n-85; -26.1; -29.4\n…\n0; -3.2; -3.1\n…")
    up = c2.file_uploader("oppure un file .csv/.txt", type=["csv", "txt", "dat"], key="meas_pat_file")
    lin = c2.checkbox("Livelli in potenza lineare (mW, µW), non in dB", key="meas_pat_lin")
    center = c2.checkbox("Correggi lo zero del rotore (centro dei punti a −3 dB)", True, key="meas_pat_center")
    if up is not None and (m.get("pattern") or {}).get("source") != up.name + str(up.size):
        S["meas_pat_text"] = up.getvalue().decode("utf-8", errors="replace")
        m["pattern"] = {"source": up.name + str(up.size), "text": S["meas_pat_text"]}
        _st.rerun()
    if not txt.strip():
        m.pop("pattern", None)
        st.info("Incolla o carica la tabella del diagramma misurato per sovrapporlo al lobo simulato.")
        return None
    try:
        d = measure.parse_pattern(txt, lin)
    except ValueError as e:
        st.error(i18n.tr(str(e)))
        return None
    m["pattern"] = {**(m.get("pattern") or {}), "text": txt, "linear": lin}
    pat, src = sim_pattern()
    if pat is None:
        st.warning("Nessun lobo simulato per questo feed: carica una simulazione openEMS nella scheda Full-wave "
                   "openEMS.")
        return None
    st.caption(_T("Lobo simulato: {s}. Colonne lette: {n} (la seconda è il piano E, la terza il piano H).",
                  s=i18n.tr(src), n=2 if d["H"] is None else 3))
    psi0 = reflector.half_angle_from_fD(dish.fD)
    se, sh = pat.db()
    cuts, out, rows = {}, {}, []
    for plane, meas_y, sim_y in (("E", d["E"], se), ("H", d["H"], sh)):
        if meas_y is None:
            continue
        c = measure.pattern_compare(d["theta"], meas_y, pat.theta_deg, sim_y, psi0, center)
        cuts[plane] = c
        lvl, causes = measure.pattern_verdict(c)
        fig = go.Figure([go.Scatter(x=c["theta"], y=c["db"], name="Misurato", mode="lines+markers",
                                    line=dict(width=3)),
                         go.Scatter(x=np.concatenate([-pat.theta_deg[::-1], pat.theta_deg]),
                                    y=np.concatenate([sim_y[::-1], sim_y]) - sim_y.max(), name="Simulazione",
                                    line=dict(dash="dash"))])
        for s_ in (-1, 1):
            fig.add_vline(x=s_ * psi0, line_dash="dot", line_color="gray")
        fig.add_hline(y=-10, line_dash="dot", line_color="gray")
        fig.update_layout(title=_T("Piano {p}: misura e simulazione (bordo parabola ±{a:.0f}°)", p=plane, a=psi0),
                          xaxis_title="θ (°)", yaxis_title="dB", height=380, yaxis_range=[-40, 1],
                          xaxis_range=[max(-180, float(c["theta"].min()) - 5), min(180, float(c["theta"].max()) + 5)])
        st.plotly_chart(fig, width="stretch")
        rows.append({"Piano di misura": plane, "Larghezza −10 dB misura / sim (°)": f"{_fmt(c['w10_meas'])} / {_fmt(c['w10_sim'])}",
                     "Asimmetria −10 dB (°)": _fmt(c["asym_deg"], "{:+.1f}"),
                     "Livello del feed al bordo misura / sim (dB)": f"{_fmt(c['rim_meas_db'])} / {_fmt(c['rim_sim_db'])}",
                     "Scarto RMS entro il bordo (dB)": _fmt(c["rms_db"]),
                     "Zero del rotore corretto (°)": f"{c['offset_deg']:+.1f}",
                     "Accordo": f"{VERDICT_ICON[lvl]} {lvl}"})
        out[plane] = {"verdict": lvl, "rms_db": c["rms_db"], "w10_meas": c["w10_meas"], "w10_sim": c["w10_sim"],
                      "asym_deg": c["asym_deg"], "rim_meas_db": c["rim_meas_db"], "rim_sim_db": c["rim_sim_db"]}
        _verdict(_T("Piano {p}", p=plane), lvl, causes)
    st.dataframe(rows, hide_index=True, width="stretch")
    if len(cuts) == 2:
        blk = geo.blockage_diameter() / dish.D_mm if dish.kind == "prime" and hasattr(geo, "blockage_diameter") else 0.0
        pm = measure.measured_pattern(cuts["E"], cuts["H"], pat)
        em = measure.amplitude_efficiency(pm, dish.fD, blk)
        es = measure.amplitude_efficiency(pat, dish.fD, blk)
        a, b = st.columns(2)
        a.metric("Spillover × illuminazione dai lobi misurati", f"{100 * em:.1f} %", f"{100 * (em - es):+.1f} punti",
                 help="solo ampiezza: la fase non si misura con un rivelatore, l'efficienza di fase resta quella "
                      "della simulazione; oltre gli angoli misurati si usa il lobo simulato")
        b.metric("Spillover × illuminazione simulati", f"{100 * es:.1f} %")
        out["amplitude_eff_meas"], out["amplitude_eff_sim"] = em, es
    return out


# ---------------------------------------------------------------- 4. pattern from another simulator
def _external_section(S, geo, dish, f0, sim_pattern):
    """Feed pattern exported by CST, HFSS or GRASP against FeedLab's simulation: lobes, widths, efficiency."""
    from feedlab import farfield
    st.markdown("Carica il lobo del feed esportato da un altro simulatore: FeedLab lo confronta con la propria "
                "simulazione dello stesso feed e calcola l'efficienza sulla tua parabola con le stesse formule.")
    with st.expander("📘 Formati accettati"):
        st.markdown("- **CST Studio**: Farfield → *Export → ASCII* (.txt), con Abs/Phase di Theta e Phi oppure Copol\n"
                    "- **HFSS**: report del diagramma esportato in .csv (dB(rETheta), dB(rEPhi), anche con ang_deg per la fase; "
                    "una colonna per ogni φ oppure colonne Phi e Theta) o file far field .ffd\n"
                    "- **TICRA GRASP**: file .cut con i tagli polari a φ = 0° e 90°\n\n"
                    "Il feed si considera polarizzato lungo x: piano E = taglio a φ = 0°, piano H = taglio a φ = 90°. "
                    "Senza la fase, l'efficienza di fase è considerata del 100 % e il centro di fase non si calcola.")
    c1, c2 = st.columns([3, 1])
    up = c1.file_uploader("File del lobo (CST .txt, HFSS .csv/.ffd, GRASP .cut)", type=["txt", "csv", "ffd", "cut", "dat"],
                          key="ext_ff_file")
    swap = c2.checkbox("Feed polarizzato lungo y (scambia i piani E e H)", key="ext_ff_swap")
    if up is None:
        st.info("Carica un file esportato da CST, HFSS o GRASP per confrontarlo con FeedLab.")
        return None
    try:
        ext = farfield.read(up.getvalue(), up.name)
    except farfield.FarFieldError as e:
        st.error(i18n.tr(str(e)))
        return None
    if swap:
        ext = farfield.swap_planes(ext)
    meta = ext.meta
    st.caption(_T("Letto come {f}; angoli fino a {t:.0f}°; fase: {p}.", f=farfield.FORMATS[meta["format"]],
                  t=meta["theta_max_deg"], p=i18n.tr("sì" if meta.get("phase") else "no")))
    pat, src = sim_pattern()
    psi0 = reflector.half_angle_from_fD(dish.fD)
    lam = wavelength_mm(f0)
    fig = go.Figure()
    ee, eh = ext.db()
    fig.add_trace(go.Scatter(x=ext.theta_deg, y=ee, name=_T("{n} · piano E", n=up.name), line=dict(color="#d62728", width=3)))
    fig.add_trace(go.Scatter(x=ext.theta_deg, y=eh, name=_T("{n} · piano H", n=up.name), line=dict(color="#1f77b4", width=3)))
    if pat is not None:
        se, sh = pat.db()
        fig.add_trace(go.Scatter(x=pat.theta_deg, y=se, name=_T("{n} · piano E", n=i18n.tr(src)),
                                 line=dict(color="#d62728", dash="dash")))
        fig.add_trace(go.Scatter(x=pat.theta_deg, y=sh, name=_T("{n} · piano H", n=i18n.tr(src)),
                                 line=dict(color="#1f77b4", dash="dash")))
    fig.add_vline(x=psi0, line_dash="dot", line_color="gray")
    fig.add_hline(y=-10, line_dash="dot", line_color="gray")
    fig.update_layout(title=_T("Lobo importato e simulazione FeedLab (bordo parabola {a:.0f}°)", a=psi0), height=420,
                      xaxis_title="θ (°)", yaxis_title="dB", yaxis_range=[-40, 1], xaxis_range=[0, 180],
                      legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig, width="stretch")
    blk = geo.blockage_diameter() / dish.D_mm if dish.kind == "prime" and hasattr(geo, "blockage_diameter") else 0.0

    def metrics(p):
        e = efficiency.dish_efficiency(p, dish.fD, blk)
        w = farfield.width_at(p, -10.0)
        d = p.db()
        pc = efficiency.phase_center_by_efficiency(p, dish.fD, 2.0, 0.01, blk)[0] * lam if (p is pat or meta.get("phase")) else None
        return {"w10E": w[0], "w10H": w[1], "rimE": float(np.interp(psi0, p.theta_deg, d[0])),
                "rimH": float(np.interp(psi0, p.theta_deg, d[1])), "eta": e.total, "spill": e.spillover,
                "illum": e.illumination, "phase": e.phase, "pol": e.polarization, "pc_mm": pc}
    me = metrics(ext)
    ms = metrics(pat) if pat is not None else None
    lab = [("Larghezza −10 dB piano E (°)", "w10E", "{:.1f}", 1), ("Larghezza −10 dB piano H (°)", "w10H", "{:.1f}", 1),
           ("Livello al bordo piano E (dB)", "rimE", "{:.1f}", 1), ("Livello al bordo piano H (dB)", "rimH", "{:.1f}", 1),
           ("Efficienza d'apertura (%)", "eta", "{:.1f}", 100), ("Spillover (%)", "spill", "{:.1f}", 100),
           ("Illuminazione (%)", "illum", "{:.1f}", 100), ("Fase (%)", "phase", "{:.1f}", 100),
           ("Cross-pol (%)", "pol", "{:.1f}", 100), ("Centro di fase (mm, + verso la parabola)", "pc_mm", "{:+.1f}", 1)]
    rows = []
    for name, k, f, sc in lab:
        a_ = me[k] * sc if me[k] is not None else None
        b_ = ms[k] * sc if ms and ms[k] is not None else None
        rows.append({"Grandezza": name, i18n.tr("File importato"): _fmt(a_, f),
                     i18n.tr("FeedLab") + f" ({i18n.tr(src)})" if src else "FeedLab": _fmt(b_, f),
                     "Differenza": _fmt(None if a_ is None or b_ is None else a_ - b_, "{:+.1f}")})
    st.dataframe(rows, hide_index=True, width="stretch")
    st.caption(_T("Efficienza calcolata sulla parabola scelta: f/D {fd:.3f}, semi-angolo {a:.1f}°.", fd=dish.fD, a=psi0))
    return {"file": up.name, "format": meta["format"], "eta": me["eta"], "eta_feedlab": ms["eta"] if ms else None,
            "w10E": me["w10E"], "w10H": me["w10H"]}


# ---------------------------------------------------------------- 3. sun and cold sky
def _num(label, key, lo, hi, step, fmt="%.2f", help=None):
    return st.number_input(label, lo, hi, step=step, format=fmt, key=f"meas_{key}", help=help)


def _noise_section(S, geo, dish, f0, sim_pattern):
    _guide("noise")
    _guide("tuning", "🎯 Regolare feed e choke col Sole e il cielo freddo")
    m = _meas(S)
    saved = m.get("noise") or {}
    defaults = {**NOISE_KEYS, "nf": 1.0 if f0 < 30 else 3.0 if f0 < 80 else 8.0,
                "zen": 0.1 if f0 < 20 else 0.3 if f0 < 60 else 1.0}
    for k, v in defaults.items():
        S.setdefault(f"meas_{k}", saved.get(k, v))
    st.markdown("**Stazione al momento della misura**")
    c = st.columns(3)
    with c[0]:
        el = _num("Elevazione del cielo freddo e del Sole (°)", "el", 5.0, 90.0, 1.0, "%.0f")
        nf = _num("NF del preamplificatore (dB)", "nf", 0.1, 15.0, 0.05)
    with c[1]:
        line = _num("Perdita tra feed e preamplificatore (dB)", "line", 0.0, 6.0, 0.05)
        tg = _num("Temperatura del terreno o dell'assorbitore (K)", "tg", 200.0, 330.0, 1.0, "%.0f")
    with c[2]:
        zen = _num("Attenuazione zenitale atmosfera (dB)", "zen", 0.0, 5.0, 0.05)
        rms = _num("Errore rms della superficie della parabola (mm)", "rms", 0.0, 3.0, 0.01,
                   help="perdita di Ruze nell'efficienza attesa; 0.1 mm per una buona parabola commerciale")
    st.markdown("**Misure (dB)**")
    c = st.columns(2, vertical_alignment="bottom")
    y_cold = c[0].number_input("Y terreno / cielo freddo (dB)", 0.0, 30.0, step=0.05, format="%.2f", key="meas_y_cold",
                               help="vuoto se non misurato")
    y_sun = c[1].number_input("Y Sole / cielo freddo (dB)", 0.0, 40.0, step=0.05, format="%.2f", key="meas_y_sun",
                              help="vuoto se non misurato")
    mode = st.radio("Flusso solare", ["f", "rstn"], horizontal=True, key="meas_flux_mode",
                    format_func=lambda v: {"f": "Alla mia frequenza (SFU)",
                                           "rstn": "Interpolato da RSTN 1415, 2695, 4995 e 8800 MHz"}[v])
    c = st.columns(2, vertical_alignment="bottom")
    if mode == "f":
        flux = c[0].number_input(_T("Flusso solare a {f:g} GHz (SFU)", f=f0), 1.0, 100000.0, step=1.0, format="%.0f",
                                 key="meas_flux")
    else:
        c = st.columns(len(measure.RSTN_LSC_GHZ), vertical_alignment="bottom")
        vals = {fg: c[i].number_input(_T("Flusso a {m} MHz (SFU)", m=f"{fg * 1000:.0f}"), 1.0, 100000.0, step=1.0,
                                      format="%.0f", key=f"meas_s{fg * 1000:.0f}")
                for i, fg in enumerate(measure.RSTN_LSC_GHZ)}
        flux = measure.sun_flux_interp(f0, vals) if sum(1 for v in vals.values() if v) >= 2 else None
        if flux:
            st.caption(_T("Flusso stimato a {f:g} GHz: {s:.0f} SFU", f=f0, s=flux) + (
                " (" + i18n.tr("estrapolato oltre 8800 MHz: incertezza maggiore") + ")" if f0 > 8.8 else ""))
    m["noise"] = {k: S.get(f"meas_{k}") for k in NOISE_KEYS}
    pat, src = sim_pattern()
    if pat is None:
        st.warning("Nessun lobo simulato per questo feed: carica una simulazione openEMS nella scheda Full-wave "
                   "openEMS.")
        return None
    lam = wavelength_mm(f0)
    blk = geo.blockage_diameter() / dish.D_mm if dish.kind == "prime" and hasattr(geo, "blockage_diameter") else 0.0
    pc, _ = efficiency.phase_center_by_efficiency(pat, dish.fD, span_lambda=1.5, step=0.02, block_diam_ratio=blk)
    eff = efficiency.dish_efficiency(pat.shifted(pc), dish.fD, blk)
    eta = eff.total * reflector.ruze(rms, lam)
    beam = efficiency.dish_beam(pat.shifted(pc), dish.fD, dish.D_mm, lam, blk)
    tsky = noise.sky_temp(el, zen, f_ghz=f0)
    t_ant = noise.antenna_temp_prime_focus(pat, dish.fD, el, tsky, t_ground=tg)
    L = 10 ** (line / 10)
    t_rx = (L - 1) * 290.0 + L * noise.receiver_temp(nf)          # receiver + line, referred to the feed
    y_cold_sim = measure.cold_ground_y_db(t_ant, t_rx, tg)
    t_ant_meas = measure.t_ant_from_cold_ground(y_cold, t_rx, tg) if y_cold else None
    tsys_sim = t_ant + t_rx
    y_sun_sim = noise.sun_noise_expected_db(flux, dish.D_mm / 1000, eta, f0,
                                            tsys_sim, hpbw_deg=beam.hpbw_deg) if flux else None
    eta_meas = measure.eta_from_sun(y_sun, flux, dish.D_mm / 1000, (t_ant_meas if t_ant_meas and t_ant_meas > 0
                                                                     else t_ant) + t_rx, beam.hpbw_deg) \
        if (y_sun and flux) else None
    st.caption(_T("Attesi dalla simulazione ({s}): η {e:.1f} % (feed nel centro di fase, Ruze compreso), HPBW "
                  "{h:.2f}°, T cielo {ts:.1f} K, T antenna {ta:.1f} K, T ricevitore + linea {tr:.0f} K.",
                  s=i18n.tr(src), e=100 * eta, h=beam.hpbw_deg, ts=tsky, ta=t_ant, tr=t_rx))
    c = st.columns(4)
    c[0].metric("Y terreno / cielo atteso", f"{y_cold_sim:.2f} dB",
                None if not y_cold else f"{y_cold - y_cold_sim:+.2f} dB misurati", delta_color="off")
    c[1].metric("T antenna dalla misura", "—" if t_ant_meas is None else f"{t_ant_meas:.1f} K",
                None if t_ant_meas is None else _T("{d:+.1f} K rispetto alla simulazione", d=t_ant_meas - t_ant),
                delta_color="inverse")
    c[2].metric("Sun noise atteso", "—" if y_sun_sim is None else f"{y_sun_sim:.2f} dB",
                None if not (y_sun and y_sun_sim) else f"{y_sun - y_sun_sim:+.2f} dB misurati", delta_color="off")
    c[3].metric("η dal sun noise", "—" if eta_meas is None else f"{100 * eta_meas:.1f} %",
                None if eta_meas is None else _T("{d:+.1f} punti rispetto all'attesa", d=100 * (eta_meas - eta)))
    if t_ant_meas is not None:
        lo = measure.t_ant_from_cold_ground(y_cold, (L - 1) * 290 + L * noise.receiver_temp(nf + 0.2), tg)
        hi = measure.t_ant_from_cold_ground(y_cold, (L - 1) * 290 + L * noise.receiver_temp(max(nf - 0.2, 0.01)), tg)
        st.caption(_T("Con NF ± 0.2 dB la T antenna dalla misura va da {a:.1f} a {b:.1f} K: il NF reale conta più "
                      "di ogni altro dato.", a=min(lo, hi), b=max(lo, hi)))
        if t_ant_meas <= 0:
            st.warning("T antenna negativa: il NF inserito è peggiore di quello reale, oppure la misura del "
                       "terreno è stata fatta con il preamplificatore saturo.")
    if not (y_cold or y_sun):
        st.info("Inserisci almeno una delle due misure di Y per il confronto.")
        return None
    d_sun = (y_sun - y_sun_sim) if (y_sun and y_sun_sim) else None
    d_t = (t_ant_meas - t_ant) if t_ant_meas is not None else None
    lvl, causes = measure.noise_verdict(d_sun, d_t)
    _verdict("Sole e cielo freddo", lvl, causes)
    return {"verdict": lvl, "y_cold_sim_db": y_cold_sim, "t_ant_sim": t_ant, "t_ant_meas": t_ant_meas,
            "y_sun_sim_db": y_sun_sim, "eta_sim": eta, "eta_meas": eta_meas, "flux_sfu": flux}


# ---------------------------------------------------------------- tab
def render(S, geo, dish, f0, sim_s11, sim_pattern):
    """sim_s11(f_lo, f_hi) -> [(name, f_ghz, s11_db)]; sim_pattern() -> (Pattern | None, source name)."""
    st.header("Misure reali e simulazione a confronto")
    st.caption("Carica le misure fatte sul feed e sulla stazione: FeedLab le sovrappone alla simulazione dello "
               "stesso feed sulla stessa parabola. Le misure vengono salvate nel file di progetto (.json).")
    t = st.tabs(["① S11 / ROS", "② Diagramma di radiazione", "③ Sole e cielo freddo", "④ Lobo da CST / HFSS / GRASP"])
    summary = {}
    with t[0]:
        summary["s11"] = _s11_section(S, f0, sim_s11)
    with t[1]:
        summary["pattern"] = _pattern_section(S, geo, dish, f0, sim_pattern)
    with t[2]:
        summary["noise"] = _noise_section(S, geo, dish, f0, sim_pattern)
    with t[3]:
        summary["external"] = _external_section(S, geo, dish, f0, sim_pattern)
    _meas(S)["summary"] = {k: v for k, v in summary.items() if v}
