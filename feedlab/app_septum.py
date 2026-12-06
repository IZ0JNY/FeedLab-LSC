# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Tab «Feed septum» of FeedLab LSC (phase 2): OM6AA round septum, OK1DFC square septum, square septum with the
W1GHZ round choke. Two coaxial ports (N or SMA): one RHCP, one LHCP, no hybrid.

Design → 3D view → files to build it (septum DXF to cut, back plate, flat pattern of the guide, STEP, STL, PDF) →
openEMS files (both ports, feed alone or feed + dish) → results (S11, isolation, axial ratio, RHCP/LHCP patterns).
"""
from __future__ import annotations

import io
import json
import zipfile

import numpy as np
import plotly.graph_objects as go
import streamlit as _st

from feedlab import cst_septum, i18n, openems_local, openems_septum, septum, septum_cad, septum_results
from feedlab.probe import CONNECTORS, default_connector

st = i18n.wrap(_st)

BANDS = {"23 cm (1296 MHz)": 1.296, "13 cm (2320 MHz)": 2.320, "13 cm (2304 MHz)": 2.304,
         "9 cm (3400 MHz)": 3.400, "6 cm (5760 MHz)": 5.760}

SOURCES = ("Fonti: OK1DFC, foglio di calcolo del septum (23 cm) e pagina del feed; R. Galuščák OM6AA e P. Hazdra, "
           "*Prime-focus circular waveguide feed with septum polarization transformer*; P. Wade W1GHZ, *Septum "
           "Polarizers and Feeds*; prove e parabola insieme al feed come chiesto da Bill KB2SA.")


@st.cache_data(show_spinner=False, max_entries=40)
def _package(feed_json: str) -> bytes:
    return septum_cad.package_zip(_feed_from(feed_json))


@st.cache_data(show_spinner=False, max_entries=40)
def _pdf(feed_json: str) -> bytes:
    return septum_cad.drawing_pdf(_feed_from(feed_json))


def _feed_from(js: str) -> septum.SeptumFeed:
    d = json.loads(js)
    ch = d.pop("choke", None)
    for k in ("lam0", "length", "septum_len", "lam_g"):
        d.pop(k, None)
    d["steps"] = [tuple(s) for s in d["steps"]]
    return septum.SeptumFeed(**d, choke=septum.Choke(**ch) if ch else None)


def _outline_fig(feed: septum.SeptumFeed):
    out = feed.septum_outline()
    z = [p[1] for p in out] + [out[0][1]]
    u = [p[0] for p in out] + [out[0][0]]
    fig = go.Figure(go.Scatter(x=z, y=u, fill="toself", mode="lines", line=dict(color="#7a3e0d"),
                               fillcolor="rgba(201,119,43,0.45)", hoverinfo="x+y", name="setto"))
    zz = 0.0
    for L, h in feed.steps:
        fig.add_annotation(x=zz + 0.5 * L, y=h, text=f"{L:.1f} × {h:.1f}", showarrow=False, yshift=10,
                           font=dict(size=11))
        zz += L
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), showlegend=False,
                      xaxis=dict(title="dal fondo (mm)", constrain="domain"),
                      yaxis=dict(title="altezza dalla parete (mm)", scaleanchor="x", scaleratio=1))
    return fig


def _inputs(S):
    # the septum picked in the feed list or in the guided procedure opens here (Ivan, 6/12/2026)
    ch = S.get("sep_choice")
    if ch in septum.SEPTUM_TYPES and S.get("sep_choice_applied") != ch:
        S["sep_kind"] = ch
        S["sep_choice_applied"] = ch
    c = st.columns([1.4, 1, 1])
    kind = c[0].selectbox("Feed septum", list(septum.SEPTUM_TYPES), key="sep_kind",
                          format_func=lambda k: septum.SEPTUM_TYPES[k])
    f_side = S.get("f_ghz")
    if f_side:                     # the project's frequency (sidebar): locked for the project
        f = float(f_side)
        c[1].markdown(f"**{i18n.tr('Frequenza')}**  \n{f * 1000:.1f} MHz")
        c[1].caption("dalla barra laterale (bloccata per il progetto)")
    else:
        band = c[1].selectbox("Frequenza", list(BANDS), key="sep_band")
        f = BANDS[band]
    con_list = list(CONNECTORS)
    con = c[2].selectbox("Connettore", con_list, index=con_list.index(default_connector(f)), key=f"sep_con_{f:g}")
    lam = septum.wavelength_mm(f)
    c = st.columns(4)
    sheets = septum.SHEETS
    t_s = c[0].selectbox("Lamiera del setto (mm)", sheets, index=sheets.index(septum.sheet_for(lam)),
                         key=f"sep_ts_{f:g}")
    t_w = c[1].selectbox("Parete della guida (mm)", sheets, index=sheets.index(septum.DEFAULT_WALL),
                         key=f"sep_tw_{f:g}")
    choke = None
    if kind == "om6aa":
        choke = c[2].checkbox("Choke OM6AA (f/D 0,5)", False, key="sep_choke",
                              help="anello 0,61λ × 0,47λ, 0,15λ dietro la bocca: per parabole meno profonde (f/D 0,5)")
    conn = _connector_inputs(S, kind, con)
    base = septum.design(kind, f, connector=con, septum_t=t_s, wall=t_w, choke=choke, **conn)
    with st.expander("Sonde (taratura)"):
        cc = st.columns(2)
        pl = cc[0].number_input("Lunghezza sonda (mm)", 1.0, float(base.size), float(base.probe_len), 0.5,
                                key=f"sep_pl_{kind}_{f:g}_{con}",
                                help="dalla parete verso il setto; valore ottimizzato con openEMS. Si rifila per S11 minimo")
        pz = cc[1].number_input("Distanza sonda dal fondo (mm)", 1.0, float(base.steps[0][0]), float(base.probe_z),
                                0.5, key=f"sep_pz_{kind}_{f:g}_{con}")
    feed = septum.design(kind, f, connector=con, septum_t=t_s, wall=t_w, choke=choke, probe_len=pl, probe_z=pz,
                         **conn)
    S["sep_changed"] = (abs(pl - base.probe_len) > 0.05 or abs(pz - base.probe_z) > 0.05 or
                        t_w != septum.DEFAULT_WALL or (kind == "om6aa" and bool(choke)))
    return feed


def _connector_inputs(S, kind: str, con: str) -> dict:
    """Connector flange, fixing holes and (round guide) seat: the same choices as the «Coaxial input» tab of the
    other feeds (Ivan, 6/12/2026: «connectors are chosen for every feed»)."""
    from feedlab import probe as _p
    c = st.columns(3)
    variants = list(_p.FLANGES[con])
    custom = {k: S.get(f"coax_cu_{k}") for k in _p.CUSTOM_KEYS if S.get(f"coax_cu_{k}") is not None}
    if custom.get("flange") and custom.get("spacing"):
        variants.append(_p.CUSTOM)
    fl = c[0].selectbox("Flangia del connettore", variants, key=f"sep_fl_{con}",
                        format_func=lambda v: (i18n.tr("Altra (misure della scheda 🔌 Ingresso coassiale)")
                                               if v == _p.CUSTOM else
                                               f"{_p.FLANGES[con][v].flange:g} mm, {i18n.tr('fori a')} "
                                               f"{_p.FLANGES[con][v].spacing:g} mm ({_p.FLANGES[con][v].makers.split(',')[0]})"),
                        help="le flange quadre a 4 fori cambiano tra i costruttori: controlla il datasheet del tuo "
                             "connettore")
    fix = c[1].radio("Fori di fissaggio", list(_p.FIX_MODES), key="sep_fix", horizontal=True,
                     format_func=lambda m: {"tap": i18n.tr("filettati nella parete"),
                                            "nut": i18n.tr("passanti con dado")}[m],
                     help="con pareti sottili (sotto 2,5 mm con M3) meglio fori passanti e dado all'interno")
    seat = "shim"
    if kind == "om6aa":
        seat = c[2].radio("Appoggio della flangia sul tubo", list(_p.SEATS), key="sep_seat", horizontal=True,
                          format_func=lambda m: {"shim": i18n.tr("diretto"), "saddle": i18n.tr("adattatore a sella"),
                                                 "flat": i18n.tr("zona spianata")}[m],
                          help="la flangia è piana e il tubo è tondo: adattatore a sella in alluminio (STEP/STL nel "
                               "pacchetto) o parete spianata sotto la flangia")
    else:
        c[2].caption("Guida quadra: la flangia appoggia sulla parete piana.")
    return {"flange": fl, "custom": custom if fl == _p.CUSTOM else None, "fix": fix, "seat": seat}


def _fd_note(S, feed):
    dish = S.get("dish")
    lo, hi = (septum.FD_RANGE_CHOKE if feed.choke is not None and feed.kind == "om6aa" else septum.FD_RANGE).get(
        feed.kind, septum.FD_RANGE[feed.kind])
    if dish is None:
        st.caption(f"Adatto a parabole con f/D {lo:.2f}–{hi:.2f}.")
        return
    if lo - 0.02 <= dish.fD <= hi + 0.02:
        st.success(f"Parabola della barra laterale: f/D {dish.fD:.3f}, nel campo del feed ({lo:.2f}–{hi:.2f}).")
    else:
        st.warning(f"Parabola della barra laterale: f/D {dish.fD:.3f}, fuori dal campo del feed ({lo:.2f}–{hi:.2f}): "
                   "illuminazione non ottimale.")


def _eta_cols(S, d, m) -> dict:
    """Efficiency of the sidebar dish lit by this feed (feed-alone runs), at the best focus."""
    dish = S.get("dish")
    if m["dish"] or dish is None:
        return {}
    try:
        e = septum_results.dish_efficiency(d, dish.fD)
    except Exception:
        return {}
    return {f"η parabola f/D {dish.fD:.2f} (%)": round(100 * e["eta"], 1),
            "fuoco dalla bocca (mm)": round(e["focus_mm"], 1)}


def _results_section(S, feed):
    st.subheader("Risultati openEMS")
    st.caption("Carica i results.json delle due porte (simulazioni fatte qui, su un altro PC o sul workflow GitHub). "
               "Le simulazioni avviate da qui compaiono anche nella scheda «Full-wave openEMS»: per feed + parabola "
               "lì ci sono G/T in funzione dell'elevazione e il campo lontano per CST.")
    ups = st.file_uploader("results.json (porta 1 e porta 2)", type=["json"], accept_multiple_files=True,
                           key="sep_res_up")
    runs = []
    for u in ups or []:
        try:
            d = json.loads(u.getvalue())
            if (d.get("config") or {}).get("septum"):
                runs.append((u.name, d))
            else:
                st.warning(f"{u.name}: non è una simulazione di feed septum.")
        except ValueError:
            st.warning(f"{u.name}: file non valido.")
    for jd in sorted(openems_local.work_dir().glob("*septum*"), reverse=True)[:12]:
        r = jd / "results.json"
        if r.exists():
            try:
                runs.append((jd.name, json.loads(r.read_text())))
            except ValueError:
                pass
    if not runs:
        st.info("Nessun risultato ancora.")
        return
    names = [n for n, _ in runs]
    pick = st.multiselect("Simulazioni da mostrare", names, default=names[:2], key="sep_res_pick")
    sel = [(n, d) for n, d in runs if n in pick]
    if not sel:
        return
    rows, fig, fig_ar = [], go.Figure(), go.Figure()
    for n, d in sel:
        m = septum_results.metrics(d)
        w = septum_results.band_worst(m, 0.04)
        rows.append({"simulazione": n, "porta": m["port"], "polarizzazione": m.get("sense", ""),
                     "S11 a f0 (dB)": round(m["s11_f0_db"], 1), "isolamento a f0 (dB)": round(m.get("iso_f0_db", 0), 1),
                     "S11 peggiore ±2% (dB)": round(w["s11_db"], 1), "isolamento peggiore ±2% (dB)": round(w.get("iso_db", 0), 1),
                     "rapporto assiale a f0 (dB)": round(m.get("ar_f0_db", float("nan")), 2),
                     **_eta_cols(S, d, m),
                     "celle/λ": (d.get("config") or {}).get("cells_per_lambda"),
                     "parabola": "sì" if m["dish"] else "no"})
        f = m["freq_ghz"] * 1000
        fig.add_trace(go.Scatter(x=f, y=m["s11_db"], name=f"S{m['port']}{m['port']} {n[-28:]}"))
        if m["s21_db"] is not None:
            fig.add_trace(go.Scatter(x=f, y=m["s21_db"], name=f"accoppiamento {n[-28:]}", line=dict(dash="dot")))
        if m["axis"]:
            fig_ar.add_trace(go.Scatter(x=[r["f_ghz"] * 1000 for r in m["axis"]], y=[r["ar_db"] for r in m["axis"]],
                                        mode="lines+markers", name=f"{m.get('sense', '')} porta {m['port']}"))
    st.dataframe(rows, hide_index=True, width="stretch")
    fig.update_layout(height=360, xaxis_title="MHz", yaxis_title="dB", margin=dict(t=20, b=10))
    fig.add_hline(y=-20, line=dict(color="gray", dash="dash", width=1))
    c = st.columns(2)
    c[0].plotly_chart(fig, width="stretch", key="sep_s")
    fig_ar.update_layout(height=360, xaxis_title="MHz", yaxis_title="rapporto assiale in asse (dB)",
                         margin=dict(t=20, b=10))
    c[1].plotly_chart(fig_ar, width="stretch", key="sep_ar")
    n0, d0 = sel[0]
    cuts = septum_results.cp_cuts(d0)
    figc = go.Figure()
    for ph, (ang, co, cr) in cuts["cuts"].items():
        figc.add_trace(go.Scatter(x=ang, y=co, name=f"{cuts['sense']} φ {ph:g}°"))
        figc.add_trace(go.Scatter(x=ang, y=cr, name=f"incrociata φ {ph:g}°", line=dict(dash="dot")))
    figc.update_layout(height=380, xaxis_title="angolo dal fascio (°)", yaxis_title="dB", yaxis_range=[-45, 1],
                       margin=dict(t=30, b=10), title=f"{n0[-40:]}: {cuts['f_ghz'] * 1000:.1f} MHz")
    st.plotly_chart(figc, width="stretch", key="sep_cuts")


def _fmt_dur(sec: float) -> str:
    m = int(round(sec / 60.0))
    if m < 60:
        return i18n.tr("{m} min").format(m=max(m, 1))
    return i18n.tr("{h} h {m:02d} min").format(h=m // 60, m=m % 60)


def _estimate_box(feed, cfg):
    """How long one run takes on this PC, from its processor and memory (Ivan, 6/12/2026)."""
    from feedlab import sysinfo
    e = openems_septum.estimate(feed, cfg)
    mcs, measured = sysinfo.openems_speed()
    ram = sysinfo.ram_gb()
    t1 = e["cell_steps"] / (mcs * 1e6)
    need_gb = e["ram_mb"] / 1024
    st.info(i18n.tr("Stima per questo PC: {th} thread, RAM {ram} → openEMS circa {mcs:.0f} milioni di celle al secondo "
                    "({how}). Modello: {cells:.1f} milioni di celle, {need:.1f} GB di RAM. Tempo: circa {t1} per porta, "
                    "{t2} per le due porte (una dopo l'altra).").format(
        th=sysinfo.threads(), ram=(f"{ram:.0f} GB" if ram else "?"), mcs=mcs,
        how=i18n.tr("misurata nelle simulazioni fatte su questo PC") if measured else
        i18n.tr("stimata dai core del processore"),
        cells=e["cells"] / 1e6, need=need_gb, t1=_fmt_dur(t1), t2=_fmt_dur(2 * t1)))
    if ram and need_gb > 0.8 * ram:
        st.warning(i18n.tr("Memoria insufficiente su questo PC per questo modello: scegli meno celle per λ, oppure "
                           "lancia lo script su un PC con più RAM o sul workflow GitHub."))


def _openems_section(S, feed):
    st.subheader("Simulazione openEMS")
    st.caption("Modello 3D intero (il setto non ha simmetrie), due porte coassiali da 50 Ω: in ogni simulazione una "
               "porta è alimentata e l'altra è chiusa su 50 Ω. Due simulazioni danno RHCP e LHCP, l'isolamento e il "
               "rapporto assiale. Regola di FeedLab: 100 celle per λ nel feed.")
    c = st.columns(3)
    cells = c[0].selectbox("Celle per λ nel feed", [30, 50, 100, 120, 150], index=2, key="sep_cells",
                           help="100 per i risultati; 30 solo per una prova veloce")
    with_dish = c[1].checkbox("Feed + parabola nello stesso modello", False, key="sep_dish",
                              help="come chiede Bill KB2SA: la parabola cambia guadagno, isolamento, rapporto assiale e "
                                   "lobo. Molto più lunga del solo feed (ore)")
    dish_pay = {}
    dish = S.get("dish")
    if with_dish:
        if dish is None or dish.kind != "prime":
            st.warning("Per il modello feed + parabola scegli una parabola primo fuoco nella barra laterale.")
            with_dish = False
        else:
            focus = c[2].number_input("Fuoco dall'apertura (mm)", -0.5 * feed.length, 0.5 * feed.length, 0.0, 1.0,
                                      key="sep_focus", help="+ = davanti alla bocca. Centro di fase dei feed septum: "
                                                            "vicino alla bocca (OM6AA ±2 cm a 23 cm)")
            dish_pay = openems_septum.dish_payload(feed, dish.D_mm, dish.fD, focus)
            st.caption(f"Parabola Ø {dish.D_mm:g} mm, f/D {dish.fD:.3f}, piena, metallo perfetto.")
    cfg = openems_septum.default_config(feed, dish_pay or None, cells_per_lambda=int(cells))
    _estimate_box(feed, cfg)
    c = st.columns(3)
    c[0].download_button("📦 File openEMS (2 porte)", openems_septum.scripts_zip(feed, cfg),
                         file_name=f"openems_septum_{feed.kind}_{feed.f_ghz * 1000:.0f}MHz.zip",
                         mime="application/zip", key="sep_oems_zip",
                         help="script per porta 1 e porta 2, run_both.py e istruzioni: si lanciano su qualsiasi PC "
                              "con openEMS")
    c[2].download_button("📦 Macro CST (feed" + (" + parabola)" if dish_pay else ")"),
                         cst_septum.cst_zip(feed, dish_pay or None, int(cells)),
                         file_name=f"cst_septum_{feed.kind}_{feed.f_ghz * 1000:.0f}MHz{'_parabola' if dish_pay else ''}.zip",
                         mime="application/zip", key="sep_cst",
                         help="macro VBA per CST Studio Suite (versioni vecchie e nuove): stesso modello, due porte "
                              "discrete da 50 Ω")
    inst = openems_local.find_install()
    py = openems_local.find_working_python(inst) if inst.found else None
    if c[1].button("▶️ Avvia qui in background (2 porte)", disabled=not py, key="sep_run"):
        jobs = openems_septum.create_jobs(feed, cfg, label=f"{feed.kind} {feed.f_ghz * 1000:.0f} MHz")
        openems_local.start_batch(jobs, py["python"], inst)
        st.success("Avviate 2 simulazioni: le segui nella scheda «Full-wave openEMS», ③ Simulazioni.")
    if not py:
        c[1].caption("openEMS non installato: scheda «Full-wave openEMS», ① Installazione.")


def _explain(S):
    st.info(i18n.tr("**Come lavora FeedLab sul septum.** Le simulazioni veloci di FeedLab (Laboratorio, Simulazione & "
                    "S11, Lobo 3D) valgono solo per i feed a simmetria di rotazione: il septum non lo è, quindi FeedLab "
                    "non lo calcola al volo. Le misure proposte qui sono già verificate con openEMS a 100 celle/λ (vedi "
                    "«Risultati di riferimento» più sotto). Se cambi una misura (sonde, lamiera, parete, choke), "
                    "prepara lo script openEMS qui sotto e simula il tuo feed: il tempo stimato per questo PC è "
                    "indicato accanto."))
    if S.get("sep_changed"):
        st.warning(i18n.tr("Hai cambiato delle misure rispetto al progetto verificato: i risultati di riferimento non "
                           "valgono più per il tuo feed. Simulalo con openEMS (script qui sotto)."))


def _full_3d(feed):
    """The whole feed as built, with connectors, screws, nuts, saddle (Ivan, 6/12/2026)."""
    st.subheader("Il feed completo in 3D")
    c = st.columns(2)
    cut = c[0].toggle("Sezione a quarto (vedi il setto)", True, key="sep_full_cut")
    ex = c[1].toggle("Vista esplosa dei connettori", False, key="sep_full_ex")
    try:
        fig = _full_fig(json.dumps(feed.to_dict()), cut, ex, i18n.get_lang())
        st.plotly_chart(fig, width="stretch", key="sep_full_3d")
    except Exception:
        try:
            from feedlab import diagnostics as _dg
            _dg.log_exc("septum: full 3D")
        except Exception:
            pass
        st.info("Vista 3D completa non disponibile (manca OpenCascade): resta la vista semplice qui sopra.")
        return
    st.markdown(i18n.tr("🔩 Viteria: {v}").format(v=septum.hardware(feed)))
    si = septum.seat_info(feed)
    if feed.shape == "round" and feed.seat == "saddle":
        st.caption(i18n.tr("Adattatore a sella (in blu) sotto ogni flangia: {a:g} × {a:g} mm, {c:.1f} mm al centro e "
                           "{e:.2f} mm ai bordi, alluminio; STEP e STL nel pacchetto completo.").format(
            a=feed.con.flange, c=si["saddle_centre"], e=si["saddle_edge"]))
    elif feed.shape == "round" and feed.seat == "flat":
        st.caption(i18n.tr("Zona spianata (in arancio) sotto ogni flangia: {a:g} × {a:g} mm, profonda {g:.2f} mm, "
                           "restano {w:.2f} mm di parete.").format(a=feed.con.flange, g=si["gap"], w=si["wall_left"]))
    st.caption("Trascina per ruotare · Ctrl + rotella per lo zoom.")


@st.cache_data(show_spinner=False, max_entries=20)
def _full_fig(feed_json: str, cut: bool, ex: bool, lang: str):
    return septum_cad.full_figure(_feed_from(feed_json), cut, ex, i18n.tr, height=600)


def reference_section(S, kind: str, key: str = "sep_ref", lobe_only: bool = False):
    """openEMS results at 100 cells/λ of the feed as designed (shipped with FeedLab): what the fast simulation gives
    for the other feeds (Ivan, 6/12/2026). Also used by the «Simulation & S11» and «3D pattern» tabs."""
    d = septum_results.reference(kind)
    if d is None:
        st.info("Risultati di riferimento non disponibili.")
        return
    m = septum_results.metrics(d)
    w = septum_results.band_worst(m, 0.04)
    st.caption(i18n.tr("openEMS a 100 celle/λ, {name} come lo progetta FeedLab a 1296 MHz, porta 1 (la porta 2 dà "
                       "l'altra polarizzazione con gli stessi numeri). Le misure scalano con λ: valgono anche a 13 e "
                       "9 cm.").format(name=septum.SEPTUM_TYPES[kind]))
    cuts = septum_results.cp_cuts(d)
    if not lobe_only:
        dish = S.get("dish")
        eta = None
        if dish is not None:
            try:
                eta = septum_results.dish_efficiency(d, dish.fD)
            except Exception:
                eta = None
        c = st.columns(5)
        c[0].metric("S11 a f0", f"{m['s11_f0_db']:.1f} dB", help=i18n.tr("peggiore nel ±2 %: {v:.1f} dB").format(v=w["s11_db"]))
        c[1].metric(i18n.tr("Isolamento"), f"{m.get('iso_f0_db', float('nan')):.1f} dB",
                    help=i18n.tr("peggiore nel ±2 %: {v:.1f} dB").format(v=w.get("iso_db", float("nan"))))
        c[2].metric(i18n.tr("Rapporto assiale"), f"{m.get('ar_f0_db', float('nan')):.1f} dB")
        c[3].metric(i18n.tr("Polarizzazione porta 1"), m.get("sense", ""))
        if eta is not None:
            c[4].metric(i18n.tr("η parabola f/D {fd:.2f}").format(fd=dish.fD), f"{100 * eta['eta']:.0f} %")
        f = m["freq_ghz"] * 1000
        fig = go.Figure(go.Scatter(x=f, y=m["s11_db"], name="S11"))
        if m["s21_db"] is not None:
            fig.add_trace(go.Scatter(x=f, y=m["s21_db"], name=i18n.tr("accoppiamento S21"), line=dict(dash="dot")))
        fig.add_hline(y=-20, line=dict(color="gray", dash="dash", width=1))
        fig.update_layout(height=340, xaxis_title="MHz", yaxis_title="dB", margin=dict(t=20, b=10))
        fig_ar = go.Figure(go.Scatter(x=[r["f_ghz"] * 1000 for r in m["axis"]], y=[r["ar_db"] for r in m["axis"]],
                                      mode="lines+markers", name="AR"))
        fig_ar.update_layout(height=340, xaxis_title="MHz", yaxis_title=i18n.tr("rapporto assiale in asse (dB)"),
                             margin=dict(t=20, b=10))
        c = st.columns(2)
        c[0].plotly_chart(fig, width="stretch", key=f"{key}_s")
        c[1].plotly_chart(fig_ar, width="stretch", key=f"{key}_ar")
    figc = go.Figure()
    for ph, (ang, co, cr) in cuts["cuts"].items():
        figc.add_trace(go.Scatter(x=ang, y=co, name=f"{cuts['sense']} φ {ph:g}°"))
        figc.add_trace(go.Scatter(x=ang, y=cr, name=f"{i18n.tr('incrociata')} φ {ph:g}°", line=dict(dash="dot")))
    figc.update_layout(height=380, xaxis_title=i18n.tr("angolo dal fascio (°)"), yaxis_title="dB", yaxis_range=[-45, 1],
                       margin=dict(t=30, b=10), title=i18n.tr("Diagramma di radiazione a {f:.0f} MHz (polarizzazione "
                                                              "circolare)").format(f=cuts["f_ghz"] * 1000))
    st.plotly_chart(figc, width="stretch", key=f"{key}_cuts")


def render(S):
    st.header("Feed septum (polarizzazione circolare, due porte coassiali)")
    st.caption("Un setto a gradini divide la guida in due metà, ognuna con la sua sonda N o SMA: una porta riceve in "
               "RHCP, l'altra in LHCP, senza ibrido. Il setto è una lamiera tagliata: c'è il disegno di taglio e il DXF.")
    st.caption(SOURCES)
    feed = _inputs(S)
    _explain(S)
    for w in feed.warnings:
        st.warning(w)
    _fd_note(S, feed)
    c = st.columns([1.1, 1])
    with c[0]:
        st.plotly_chart(septum_cad.figure(feed, height=460), width="stretch", key="sep_3d")
    with c[1]:
        st.dataframe([{"": k, "valore": v} for k, v in septum.summary(feed)] +
                     [{"": i18n.tr("Viteria"), "valore": septum.hardware(feed)}], hide_index=True, width="stretch")
        for n in feed.notes:
            st.caption(n)
    _full_3d(feed)
    st.subheader("Setto da tagliare")
    st.plotly_chart(_outline_fig(feed), width="stretch", key="sep_outline")
    js = json.dumps(feed.to_dict())
    name = f"septum_{feed.kind}_{feed.f_ghz * 1000:.0f}MHz"
    c = st.columns(4)
    c[0].download_button("✂️ Setto DXF (1:1)", septum_cad.septum_dxf(feed), file_name=f"{name}_setto.dxf",
                         mime="application/dxf", key="sep_dxf")
    c[1].download_button("📐 Sviluppo guida DXF", septum_cad.development_dxf(feed),
                         file_name=f"{name}_sviluppo_guida.dxf", mime="application/dxf", key="sep_dev",
                         help="lamiera della guida con i fori dei connettori e le pieghe (guida quadra), o dima da "
                              "avvolgere sul tubo (guida tonda)")
    c[2].download_button("📄 Disegno PDF", _pdf(js), file_name=f"{name}_disegno.pdf", mime="application/pdf",
                         key="sep_pdf")
    if c[3].button("🧊 Prepara STEP, STL e tutto il pacchetto", key="sep_pack_go"):
        S["sep_pack_data"] = (js, _package(js))
    if S.get("sep_pack_data") and S["sep_pack_data"][0] == js:
        st.download_button("⬇️ Pacchetto completo (DXF, PDF, STEP, STL)", S["sep_pack_data"][1], file_name=f"{name}.zip",
                           mime="application/zip", key="sep_pack")
    st.subheader("Risultati di riferimento (openEMS)")
    reference_section(S, feed.kind)
    _openems_section(S, feed)
    _results_section(S, feed)
