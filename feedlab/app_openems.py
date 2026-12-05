"""Tab "Full-wave openEMS" of the FeedLab app: optional deep analysis with openEMS on this PC.

Four parts: guided installation of openEMS, new analysis (single run, mesh convergence, parameter sweep),
background simulations with progress, results (deep analysis, comparisons, report and exports).
"""
from __future__ import annotations

import io
import json
import time
import zipfile
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as _st

from feedlab import filenames as _filenames
from feedlab import diagnostics as _diag
from feedlab import i18n
from feedlab import deep_analysis, explore, geometry, materials, openems_local, openems_sim, spacemap, wizard
from feedlab.waveguide import wavelength_mm

st = i18n.wrap(_st)

STATE_IT = {"done": "✅ completata", "running": "⏳ in corso", "queued": "🕒 in coda", "error": "❌ errore",
            "stopped": "⏹️ fermata", "interrotto": "⚠️ interrotta", "nuovo": "📝 solo script"}

OLD_OPENEMS = ("Questa versione di openEMS è troppo vecchia: manca AddCircWaveGuidePort (porta in guida circolare), "
               "che serve ai feed tondi. Aggiorna openEMS all'ultima versione dalla sezione ① Installazione openEMS.")

_fragment = getattr(_st, "fragment", None)


def _auto(run_every):
    """st.fragment(run_every=...) when available (auto refresh of a part of the page)."""
    def deco(fn):
        if _fragment is None:
            return fn
        return _fragment(run_every=run_every)(fn)
    return deco


def _key(path):
    p = Path(path)
    p = p / "results.json" if p.is_dir() else p
    return str(p), p.stat().st_mtime


@_st.cache_data(show_spinner="Analisi dei risultati…", max_entries=64)
def _analyze_cached(path: str, mtime: float, spec: tuple):
    return deep_analysis.analyze(deep_analysis.load(path), deep_analysis.DishSpec(*spec))


@_st.cache_data(show_spinner=False, max_entries=64)
def _fast_cached(path: str, mtime: float):
    return deep_analysis.compare_fast_model(deep_analysis.load(path))


@_st.cache_data(show_spinner=False, max_entries=256)
def _dish_cached(path: str, mtime: float, f_ghz: float, spec: tuple):
    r = deep_analysis.load(path)
    return deep_analysis.dish_performance(r.ff_at(f_ghz).pattern(), f_ghz, deep_analysis.DishSpec(*spec))


@_st.cache_data(show_spinner="Confronto delle simulazioni…", max_entries=32)
def _compare_cached(items: tuple, spec: tuple):
    return deep_analysis.compare([(lab, deep_analysis.load(p)) for lab, p, _ in items], deep_analysis.DishSpec(*spec))


def _spec_tuple(spec):
    from dataclasses import astuple
    return astuple(spec)


def _cp0(a: dict) -> dict:
    """Circular polarisation of a feed + dish analysis: RHCP when there is, else the sense the run has (a septum
    feed gives one sense per port)."""
    return a["cp"].get("R") or next(iter(a["cp"].values()))


def _fmt_time(s):
    if s is None:
        return "—"
    s = float(s)
    return f"{s / 3600:.1f} h" if s > 5400 else f"{s / 60:.0f} min" if s > 90 else f"{s:.0f} s"


def _env_state(S, refresh=False):
    if refresh or "oems_env" not in S:
        inst = openems_local.find_install()
        py = openems_local.find_working_python(inst) if inst.found else None
        own = openems_local.own_python()
        info = openems_local.py_info(own) if own else {}
        env = {"inst": inst, "py": py, "own_tag": info.get("tag", ""), "own_support": None, "others": []}
        if inst.found and not py and own:
            env["own_support"] = openems_local.python_support(info, inst)
            if not env["own_support"]["ok"]:
                env["others"] = [p for p in openems_local.supported_pythons(inst) if p != own]
        S["oems_env"] = env
    return S["oems_env"]


# ================================================================== 1. installation
def _install_section(S):
    env = _env_state(S)
    inst, py = env["inst"], env["py"]
    c = st.columns([3, 1])
    with c[0]:
        if inst.found:
            st.success(f"openEMS trovato in `{inst.root}`" + (f" (versione {inst.version})" if inst.version else "")
                       + f" — {inst.source}")
        else:
            st.warning("openEMS non è installato su questo PC.")
        if py:
            st.success(f"Binding Python funzionanti: openEMS {py['openems']}, CSXCAD {py['csxcad']} · Python `{py['python']}`")
            if not py.get("circ_port", True):
                _old_openems_box(S)
        elif inst.found:
            st.warning("I binding Python di openEMS non si importano ancora.")
        _new = openems_local.newer_release((py or {}).get("openems") or inst.version) if inst.found else None
        if _new and not (py and not py.get("circ_port", True)):
            st.info(i18n.tr("È uscita una nuova versione di openEMS: **{tag}** del {d}. [Scarica]({url}) · [note di rilascio]({page}) "
                       "— oppure aggiornala da qui con «Reinstalla o aggiorna openEMS».").format(tag=_new["tag"],
                       d=_new.get("published", "")[:10], url=_new["url"], page=_new["page"]))
    if c[1].button("🔄 Verifica di nuovo", key="oems_recheck"):
        _env_state(S, refresh=True)
        st.rerun()

    if S.get("oems_install_status"):
        _install_progress(S)
        return

    if inst.found and py:
        with st.expander("Reinstalla o aggiorna openEMS"):
            _install_form(S, inst)
        return

    if inst.found and not py:
        st.markdown(f"Wheel Python incluse in openEMS: **{', '.join(inst.wheel_tags()) or 'nessuna'}** · "
                    f"Python di FeedLab: **{env['own_tag'] or '—'}**")
        _python_support_box(env, inst)
        if st.button("Installa i binding Python in FeedLab", type="primary"):
            log = []
            with st.spinner("pip install delle wheel di openEMS…"):
                ok = openems_local.install_bindings(openems_local.own_python(), inst, log.append)
            st.code("\n".join(log)[-3000:])
            if ok:
                _env_state(S, refresh=True)
                st.rerun()
            else:
                st.error("Installazione non riuscita: aggiorna openEMS con la procedura qui sotto (le versioni recenti "
                         "includono le wheel per Python 3.13).")
    _install_form(S, inst)


def _python_support_box(env, inst):
    """Is FeedLab's Python one openEMS' wheels can go into? If not: why (too old / too new / 32 bit) and what to do."""
    sup = env.get("own_support")
    if not sup or sup["status"] == "no_wheels":
        return
    msg = openems_local.support_message(sup, inst.version)
    if sup["ok"]:
        st.success("✅ " + msg)
        return
    st.error("⚠️ " + msg)
    if env.get("others"):
        st.info(i18n.tr("Python adatti già presenti su questo PC (la procedura guidata li usa da sola):") + " "
                + ", ".join(f"`{p}`" for p in env["others"]))


def _latest_release_cached(S):
    """Latest openEMS release (once per session; None offline)."""
    if "oems_latest" not in S:
        try:
            S["oems_latest"] = openems_local.latest_release(timeout=8)
        except Exception:
            S["oems_latest"] = None
    return S["oems_latest"]


def _old_openems_box(S):
    """openEMS too old for FeedLab's scripts: name the latest release and update to it with one click."""
    rel = _latest_release_cached(S)
    page = (rel or {}).get("page") or openems_local.RELEASES_PAGE
    st.error(i18n.tr("Questa versione di openEMS è troppo vecchia: manca AddCircWaveGuidePort (porta in guida "
                     "circolare), che serve ai feed tondi. FeedLab usa l'ultima versione di openEMS: {v}.").format(
             v=f"**{rel['tag']}**" if rel else i18n.tr("vedi la pagina delle release")) + f" [{i18n.tr('Release openEMS')}]({page})")
    if S.get("oems_install_status"):
        return
    if openems_local.IS_WIN:
        if st.button(i18n.tr("⬆️ Aggiorna openEMS all'ultima versione"), type="primary", key="oems_upgrade"):
            S["oems_install_status"] = str(openems_local.start_guided_install(openems_local.default_install_dir(), None, True))
            st.rerun()
    else:
        st.info("Su Linux/macOS installa l'ultima versione dal gestore di pacchetti o compilala "
                "(https://docs.openems.de/install/), poi indica qui sotto la cartella.")


def _install_form(S, inst):
    st.markdown("#### Procedura guidata di installazione")
    st.markdown(
        "1. **Scarico** l'ultima versione ufficiale per Windows dal repository di openEMS su GitHub (~100 MB).\n"
        "2. **Estraggo** i file in una cartella dell'utente (non servono permessi di amministratore).\n"
        "3. **Imposto** la variabile `OPENEMS_INSTALL_PATH`.\n"
        "4. **Installo i binding Python** di openEMS nel Python di FeedLab (più `h5py`).\n"
        "5. **Verifico** l'importazione e lancio una **simulazione di prova** di pochi secondi.")
    if not openems_local.IS_WIN:
        st.info("Il download automatico riguarda Windows. Su Linux/macOS installa openEMS dal gestore di pacchetti o "
                "compilalo (https://docs.openems.de/install/), poi indica qui sotto la cartella.")
    c = st.columns([3, 2], vertical_alignment="bottom")
    target = c[0].text_input("Cartella di installazione", str(openems_local.default_install_dir()), key="oems_target")
    mode = c[1].radio("Sorgente", ["Scarica da GitHub", "Zip già scaricato", "Già installato in una cartella"],
                      key="oems_src", horizontal=False)
    zip_path = None
    if mode == "Zip già scaricato":
        zip_path = st.text_input("Percorso dello zip openEMS_win…zip", key="oems_zip")
    if mode == "Già installato in una cartella":
        folder = st.text_input("Cartella che contiene openEMS.exe", inst.root or "", key="oems_existing")
        if st.button("Usa questa cartella"):
            i2 = openems_local.find_install(folder)
            if i2.found:
                openems_local.save_settings(openems_root=i2.root)
                openems_local.set_user_env("OPENEMS_INSTALL_PATH", i2.root)
                _env_state(S, refresh=True)
                st.rerun()
            else:
                st.error("openEMS.exe non trovato in quella cartella.")
        return
    test = st.checkbox("Esegui la simulazione di prova al termine", True, key="oems_test")
    if mode == "Scarica da GitHub" and st.button("🔎 Mostra l'ultima versione disponibile"):
        try:
            rel = openems_local.latest_release()
            st.info(f"**{rel['tag']}** — `{rel['name']}` ({rel['size'] / 1e6:.0f} MB), pubblicata {rel['published'][:10]}")
        except Exception as e:
            _diag.log_exc("latest openEMS release")
            st.error(f"GitHub non raggiungibile: {e}. Scarica lo zip a mano da {openems_local.RELEASES_PAGE}")
    if st.button("⬇️ Installa openEMS", type="primary", disabled=bool(mode == "Zip già scaricato" and not zip_path)):
        S["oems_install_status"] = str(openems_local.start_guided_install(target, zip_path or None, test))
        st.rerun()
    st.caption(f"Pagina ufficiale delle release: {openems_local.RELEASES_PAGE} · documentazione: https://docs.openems.de")


@_auto("2s")
def _install_progress(S):
    d = openems_local.read_status(S["oems_install_status"]) or {"state": "running", "step": "avvio", "progress": 0.0,
                                                               "log": [], "steps_done": []}
    st.progress(min(1.0, float(d.get("progress", 0))), text=openems_local.STEP_LABELS.get(d.get("step"), d.get("step", "")))
    lines = []
    for s in openems_local.INSTALL_STEPS:
        mark = "✅" if s in d.get("steps_done", []) else ("⏳" if s == d.get("step") and d["state"] == "running" else "▫️")
        lines.append(f"{mark} {openems_local.STEP_LABELS[s]}")
    st.markdown("  \n".join(lines))
    if d.get("total_mb"):
        st.caption(f"Scaricati {d.get('downloaded_mb', 0):.0f} / {d['total_mb']:.0f} MB")
    with st.expander("Dettagli", expanded=d["state"] == "error"):
        st.code("\n".join(d.get("log", []))[-4000:] or "…")
    if d["state"] == "done":
        st.success("openEMS è installato e funzionante. Passa a **Nuova analisi**.")
        if st.button("Chiudi", key="oems_inst_close"):
            S.pop("oems_install_status", None)
            _env_state(S, refresh=True)
            st.rerun()
    elif d["state"] == "error":
        st.error(d.get("error", "errore"))
        if st.button("Riprova", key="oems_inst_retry"):
            S.pop("oems_install_status", None)
            st.rerun()


# ================================================================== 2. new analysis
def _plate_option(S, f0, key: str = "oems_plate") -> dict:
    """Checkbox 'λ/4 plate + WR guide': the whole stack WR | plate | feed instead of the feed alone. Uses the plate
    designed in the WR plate tab; {} when off or not designed."""
    from feedlab import project
    try:
        pl = project.plate_obj(S, f0)
    except Exception:
        pl = None
    on = st.checkbox("Includi piastrina λ/4 + guida WR (assieme completo)", False, key=key,
                     disabled=pl is None,
                     help="simula tutto lo stack: guida rettangolare con porta TE10, piastrina λ/4 progettata nella "
                          "scheda 🔲 Piastrina WR, base e feed. S11 è quello visto dalla guida WR. Spento: solo il feed, "
                          "alimentato dalla sua guida circolare (porta TE11)")
    if pl is None:
        st.caption(i18n.tr("Per includere la piastrina scegli la guida d'onda nella barra laterale."))
        return {}
    if not on:
        return {}
    st.caption(i18n.tr("Piastrina per {wg}: apertura {a:.2f} × {b:.2f} mm, spessore λ/4 {t:.2f} mm, Ø guida circolare "
                       "{d:.2f} mm.").format(wg=pl.wg, a=pl.a, b=pl.b, t=pl.thickness, d=pl.circ_diam))
    return openems_sim.plate_payload(pl)


@_st.cache_data(show_spinner=False, max_entries=16)
def _phase_centre_mm(sections: tuple, f0: float, fD: float, blk: float) -> float:
    """Phase centre of the feed from the fast model (mm, + = in front of the aperture): default focus position."""
    from feedlab import efficiency, modematch
    r = modematch.simulate(list(sections), [f0], n_modes=16)
    pat = modematch.aperture_pattern(r, 0, f0, n_rho=48, n_phi=60, n_theta=361)
    pc, _ = efficiency.phase_center_by_efficiency(pat, fD, span_lambda=1.5, step=0.01, block_diam_ratio=blk)
    return float(pc * wavelength_mm(f0))


def dish_option(S, geo, dish, key: str = "oems_dish", default: bool = False) -> tuple[dict, bool]:
    """FeedLab LSC, option «Feed + parabola»: the prime-focus dish and its struts in the same model as the feed
    (Bill KB2SA). Returns (openems_sim.dish_payload or {}, both probes). default=True in the «⑥ Feed+Dish
    simulation» sub-tab: the 3D dish + feed and the feed position are shown at once (Ivan, 2026-12-05)."""
    on = st.checkbox("Feed + parabola nello stesso modello", default, key=key,
                     help="simula il feed davanti alla parabola, con i supporti: si vede l'interazione tra feed e "
                          "parabola (guadagno, isolamento S12, rapporto assiale, lobo) che l'analisi del solo feed non "
                          "vede. Richiesta di Bill KB2SA. Molto più lunga del solo feed")
    if not on:
        return {}, False
    st.caption("Metodo di Bill KB2SA (feed e parabola nello stesso modello). Temperatura d'antenna e G/T in "
               "funzione dell'elevazione col codice ANTC di Martin Macaš e Rastislav Galuščák (2009).")
    if dish is None or dish.kind != "prime":
        st.warning("Per ora il modello feed + parabola copre le parabole a fuoco primario: scegli una parabola primo "
                   "fuoco nella barra laterale.")
        return {}, False
    blk = geo.blockage_diameter() / dish.D_mm
    pat = S.get("last_pattern")
    try:
        if pat is not None:
            from feedlab import efficiency
            pc, _ = efficiency.phase_center_by_efficiency(pat, dish.fD, span_lambda=1.5, step=0.01, block_diam_ratio=blk)
            pc_mm = float(pc * wavelength_mm(geo.f_ghz))
        else:
            pc_mm = _phase_centre_mm(tuple(geo.staircase()), float(geo.f_ghz), float(dish.fD), float(blk))
    except Exception:
        pc_mm = 0.0
    if geo.kind == "kb2sa":            # the fast model does not see the choke: KB2SA found the focus 65 mm inside the
        pc_mm = -65.0 * 1.296 / float(geo.f_ghz)       # feed at 1296 MHz (scaled with λ)
    from feedlab import rxchain
    ch = {**rxchain.default_chain("prime"), **(S.get("rx_chain") or {})}
    lau = getattr(geo, "coax", None)
    c = st.columns(3, vertical_alignment="bottom")
    foc = c[0].number_input("Posizione del feed: fuoco dall'apertura (mm)", -2000.0, 2000.0, round(pc_mm, 1), 1.0,
                            key=f"{key}_foc_{geo.kind}_{geo.f_ghz:g}",
                            help="+ = fuoco davanti all'apertura, − = dentro il feed. Il valore proposto è il centro di "
                                 "fase del feed; per i feed a choke cade spesso dentro il feed (KB2SA: 65 mm a 23 cm)")
    n_st = int(ch.get("struts_n") or 0)
    w_st = float(ch.get("strut_w_mm") or 0.0)
    mat = str(ch.get("strut_mat") or "none")
    c[1].caption(i18n.tr("Supporti: {n} × Ø {w:g} mm, {m} (scheda Ingresso coassiale).").format(
        n=n_st, w=w_st, m=i18n.tr({"metal": "metallo", "fiberglass": "vetroresina"}.get(mat, "nessuno")))
        if n_st and mat != "none" else i18n.tr("Senza supporti (scheda Ingresso coassiale)."))
    two = lau is not None and int(lau.ports) == 2
    both = c[2].checkbox("Tutte e due le sonde (2 simulazioni)", two, disabled=not two, key=f"{key}_both",
                         help="una simulazione per sonda: insieme danno la polarizzazione circolare (rapporto "
                              "assiale) come con l'ibrido a 90°. S12 (isolamento) c'è già con una sola")
    pay = openems_sim.dish_payload(geo, dish.D_mm, dish.fD, float(foc), n_st, w_st, mat)
    notes = [i18n.tr("Parabola Ø {D:g} cm, f/D {fD:.3f} (f = {f:.1f} cm), modellata piena e in metallo perfetto.").format(
        D=round(dish.D_mm / 10.0, 1), fD=dish.fD, f=pay["f"] / 10.0)]
    if getattr(dish, "surface", "solid") == "mesh":
        notes.append(i18n.tr("La rete non è nel modello: il passaggio di potenza attraverso le maglie lo aggiunge "
                             "l'analisi rapida."))
    notes.append(i18n.tr("Il feed resta a piena risoluzione; nell'aria e sulla parabola vale «Celle per λ in aria»."))
    st.caption(" ".join(notes))
    with st.expander("🧊 Modello 3D: parabola + feed, all'elevazione di lavoro", expanded=True):
        from feedlab import dish_fullwave, elevation
        _mesh = getattr(dish, "surface", "solid") == "mesh"
        c3, cp = st.columns([2.3, 1])
        with cp:
            elevation.prime(S, f"{key}_elev")
            el = st.slider("Elevazione °", 0, 90, key=f"{key}_elev", on_change=elevation.changed, args=(S, f"{key}_elev"),
                           help="l'elevazione di lavoro dell'antenna: inclina la parabola nel 3D ed è la stessa del "
                                "Laboratorio, dei Risultati openEMS e degli script qui sotto (T antenna e G/T calcolati "
                                "a questa elevazione col metodo ANTC di Bill KB2SA). Si salva nel progetto")
            _elevation_panel(S, geo, dish, float(el))
        c3.plotly_chart(dish_fullwave.model_figure(geo, pay, height=500, mesh_surface=_mesh, elev_deg=float(el)),
                        width="stretch", key=f"{key}_3d")
        st.caption(i18n.tr("Il modello che va in simulazione: feed col fondo e le sonde, parabola, supporti e il fuoco "
                           "(punto rosso), sul palo all'elevazione scelta. In giallo il fascio principale; attorno al "
                           "bordo lo spillover, la parte del lobo del feed che manca la parabola: in rosso dove guarda il "
                           "terreno caldo (290 K), in azzurro dove guarda il cielo freddo. Alzando la parabola il fascio "
                           "si allontana dall'orizzonte, ma col fuoco primario il feed guarda in basso e lo spillover "
                           "vede sempre più terreno: per questo il G/T cala un poco verso lo zenit. Per spostare il feed "
                           "cambia «Posizione del feed».")
                   + (" " + i18n.tr("In openEMS la rete è simulata come superficie piena; la perdita della rete "
                                    "(Otoshi) si aggiunge dopo nel G/T.") if _mesh else ""))
    return pay, both and two


@_st.cache_data(show_spinner=False, max_entries=64)
def _elev_curve_cached(key: tuple, _geo, sc_t: tuple):
    """Fast model: dish performance and T antenna / G/T from 0 to 90° of elevation (2° steps)."""
    from feedlab import explore, modematch
    f = float(_geo.f_ghz)
    r = modematch.simulate(_geo.staircase(wavelength_mm(f) / 20), [f], n_modes=10)
    pat = modematch.aperture_pattern(r, 0, f, n_rho=28, n_phi=32, n_theta=181)
    base, rows = explore.elevation_curve(_geo.kind, f, explore.Scenario(*sc_t), _geo, pat, list(range(0, 91, 2)))
    return {"gain_dbi": base.gain_dbi, "eta": base.eta, "spill": base.spill, "rows": rows}


def elevation_scenario(S, dish) -> dict:
    """Receiver values for the elevation panel and the scripts: those of the Laboratory scenario (saved in the
    project), typical ones when it was never opened."""
    f = float(S.get("f_ghz") or 1.296)
    from feedlab import elevation
    sc = {"nf_db": 0.3 if f < 4 else 0.5, "line_loss_db": 0.1, "rms_mm": float(min(getattr(dish, "rms_mm", None) or 0.5, 3.0)),
          "zenith_db": 0.05, **(S.get("lab_scenario") or {})}
    sc["elev_deg"] = elevation.get(S)
    return sc


def _elevation_panel(S, geo, dish, el: float):
    """Beside the 3D: T antenna, Tsys and G/T at the working elevation, and the G/T curve with that point."""
    from feedlab import explore, noise, rxchain
    sc = elevation_scenario(S, dish)
    try:
        scn = explore.Scenario(dish.kind, float(dish.D_mm), float(dish.fD), float(el), noise.receiver_temp(sc["nf_db"]),
                               float(sc["zenith_db"]), 290.0, float(sc["rms_mm"]), float(sc["line_loss_db"]),
                               material=S.get("material") or "Ottone CuZn39Pb3",
                               **rxchain.extras(dish, S.get("rx_chain"), S.get("coax_ports") or 1))
        k = (geo.kind, float(geo.f_ghz), tuple(map(tuple, geo.staircase(wavelength_mm(geo.f_ghz) / 20))),
             geo.blockage_diameter())
        cv = _elev_curve_cached(k, geo, tuple(scn.__dict__.values()))
    except Exception:
        _diag.log_exc("elevation panel")
        st.caption(i18n.tr("Il modello rapido non riesce a calcolare questo feed: T antenna e G/T vengono dalla "
                           "simulazione (scheda ④ Risultati)."))
        return
    rows = cv["rows"]
    els = np.array([x["elev"] for x in rows])
    ta = float(np.interp(el, els, [x["t_ant"] for x in rows]))
    ts = float(np.interp(el, els, [x["t_sys"] for x in rows]))
    gt = float(np.interp(el, els, [x["g_over_t_db"] for x in rows]))
    c = st.columns(2)
    c[0].metric("T antenna", f"{ta:.1f} K")
    c[1].metric("Tsys", f"{ts:.1f} K", help=i18n.tr("NF {nf:.2f} dB, perdita linea {l:.2f} dB (scenario del "
                                                     "Laboratorio)").format(nf=sc["nf_db"], l=sc["line_loss_db"]))
    c = st.columns(2)
    c[0].metric("G/T (dB/K)", f"{gt:.2f}")
    c[1].metric("Guadagno", f"{cv['gain_dbi']:.2f} dBi", help=i18n.tr("η {e:.1f} %, non cambia con l'elevazione").format(
        e=100 * cv["eta"]))
    fig = go.Figure(go.Scatter(x=els, y=[x["g_over_t_db"] for x in rows], mode="lines", line=dict(color="#1c7ed6"),
                               name="G/T", hovertemplate="%{x:.0f}° · %{y:.2f} dB/K<extra></extra>"))
    fig.add_trace(go.Scatter(x=[el], y=[gt], mode="markers", marker=dict(size=11, color="#c92a2a",
                                                                          line=dict(color="white", width=2)),
                             hoverinfo="skip"))
    fig.update_layout(height=190, margin=dict(l=0, r=8, t=6, b=0), showlegend=False,
                      xaxis=dict(title=None, range=[0, 90], dtick=15, ticksuffix="°"),
                      yaxis=dict(title="G/T dB/K", title_font_size=11))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=f"elev_gt_{id(dish)}")
    st.caption(i18n.tr("Modello rapido (lobo del feed sulla parabola). Il valore di riferimento, col metodo ANTC sul "
                       "lobo dell'antenna intera, lo danno lo script openEMS o la macro CST qui sotto, calcolati a "
                       "{el:.0f}°, e la scheda ④ Risultati.").format(el=el))


def _new_section(S, geo, dish):
    env = _env_state(S)
    if isinstance(geo, geometry.RectHornGeometry):
        st.warning("L'analisi full-wave automatica copre i feed a simmetria di rotazione (non le trombe rettangolari e diagonali).")
        return
    f0 = geo.f_ghz
    st.markdown(i18n.tr("**Feed:** {name} a {f:g} GHz · apertura Ø{d:.2f} mm · lunghezza {l:.1f} mm — quote dalla "
                        "scheda *Progetto feed* / *Laboratorio*.").format(name=i18n.tr(geometry.FEED_TYPES[geo.kind]),
                                                                        f=f0, d=2 * geo.r_aperture, l=geo.z_aperture))
    mode = st.radio("Tipo di analisi", ["Singola simulazione", "Convergenza della mesh", "Sweep di un parametro"],
                    horizontal=True, key="oems_mode")
    c = st.columns(4, vertical_alignment="bottom")
    bw = c[0].slider("Banda ± %", 2, 25, 10, key="oems_bw2")
    nff = c[1].select_slider("Frequenze del lobo", [1, 3, 5, 7], 3, key="oems_nff")
    end_db = c[2].select_slider("Fine simulazione (energia −dB)", [30, 40, 50, 60], 40, key="oems_end")
    threads = c[3].number_input("Thread CPU (0 = tutti)", 0, 128, 0, key="oems_thr")
    c = st.columns(4, vertical_alignment="bottom")
    if mode == "Convergenza della mesh":
        cells_list = c[0].multiselect("Celle per λ", openems_sim.CELL_PRESETS, openems_sim.convergence_cells(f0),
                                      key=f"oems_cl_{f0:g}")
    else:
        cells_list = [c[0].select_slider("Celle per λ", openems_sim.CELL_PRESETS, openems_sim.suggested_cells(f0),
                                         key=f"oems_cells_{f0:g}", help=_cells_help(f0))]
    sphere = c[1].checkbox("Sfera completa a f0", True, help="direttività vera, potenza irradiata, verifica BOR1", key="oems_sph")
    dump = c[2].checkbox("Salva il campo E (ParaView)", False, key="oems_dump")
    pad = c[3].select_slider("Aria attorno al feed (λ)", [0.25, 0.5, 0.75, 1.0], 0.5, key="oems_pad")
    user_label = st.text_input("Etichetta (facoltativa)", key="oems_ulabel", placeholder="es. DRI-FEED_v1",
                               help="compare nel nome di ogni simulazione, insieme al tipo di analisi e alle celle per λ")
    c = st.columns(3, vertical_alignment="bottom")
    air = c[0].select_slider("Celle per λ in aria", [10, 15, 20, 30, 40, 60, "come nel feed"], 20, key="oems_air",
                             help="fuori dal feed la mesh si allarga gradualmente fino a questo valore: "
                                  "le quote del feed restano a piena risoluzione, RAM e tempo scendono molto")
    grading = c[1].select_slider("Gradazione mesh (rapporto tra celle vicine)", [1.2, 1.3, 1.4, 1.5], 1.4,
                                 key="oems_grad", help="più basso = transizione più dolce, più celle")
    lau = getattr(geo, "coax", None)
    if lau is not None:
        # FeedLab LSC: the feed is fed by its coaxial probe (N/SMA) in front of the backshort, 50 Ω lumped port
        sym = 1                 # the probe needs the full model (no symmetry wall, see openems_sim.effective_symmetry)
        c[2].caption(i18n.tr("Simmetria: modello intero (la sonda coassiale non è simmetrica)"))
        st.info(i18n.tr("Ingresso coassiale: connettore {con}, sonda Ø {d:.1f} mm lunga {l:.1f} mm a {z:.1f} mm dal "
                        "fondo, porta concentrata da 50 Ω tra parete e sonda{p2}. S11 è quello visto dal connettore.")
                .format(con=lau.connector, d=lau.probe_diam, l=lau.probe_len, z=lau.probe_z[0],
                        p2=i18n.tr("; la seconda sonda è chiusa su 50 Ω") if lau.ports == 2 else ""))
        pl_cfg = {}
    else:
        sym = c[2].selectbox("Simmetria", [1, 2, 4], 0, key="oems_sym",
                             format_func={1: "modello intero", 2: "mezzo modello (parete PEC x = 0)",
                                          4: "quarto di modello (PEC + PMC, approssimato)"}.get,
                             help="feed a simmetria di rotazione eccitati in TE11: il mezzo modello dimezza RAM e tempo "
                                  "con lo stesso risultato (entro 0.1 punti di efficienza); il quarto li divide per 4 ma "
                                  "la parete PMC sposta il risultato di circa mezzo punto")
        pl_cfg = _plate_option(S, f0)
    _th = max(openems_sim.wall_thickening(geo, int(c_), f0 * (1 + bw / 100)) for c_ in (cells_list or [100]))
    if _th > 0:
        st.caption(i18n.tr("Con queste celle per λ la lamiera da {t:g} mm è più sottile di 1,5 celle e la mesh non la "
                           "vedrebbe: nel modello le pareti sono ispessite verso l'esterno di {d:.2f} mm (le superfici "
                           "interne restano dove sono).").format(t=float(geo.params.get("wall") or 0), d=_th))
    dish_pay, both = dish_option(S, geo, dish) if lau is not None else ({}, False)
    if dish_pay and max(cells_list or [100]) > 100:
        st.caption(i18n.tr("Con la parabola nel modello bastano 100 celle per λ nel feed: con di più la simulazione "
                           "dura molto di più (le celle crescono col cubo)."))
    sweep = None
    if mode == "Sweep di un parametro":
        tun = explore.OEMS_TUNABLE.get(geo.kind)
        if not tun:
            st.info("Per questo feed lo sweep parametrico non è disponibile.")
            return
        labels = {k: lab for k, lab, _ in tun}
        key = st.selectbox("Parametro", list(labels), format_func=lambda k: labels[k], key="oems_par")
        base = float(geo.params[explore.PARAM_FROM_GEOM[key]])
        span = dict((k, s) for k, _, s in tun)[key]
        c = st.columns(3, vertical_alignment="bottom")
        lo = c[0].number_input("Da", value=round(base * (1 - span / 2), 3), key="oems_lo")
        hi = c[1].number_input("A", value=round(base * (1 + span / 2), 3), key="oems_hi")
        n = c[2].number_input("Valori", 2, 15, 5, key="oems_n")
        if key == "ring_setback":
            st.caption(i18n.tr("L'arretramento del choke (dal bordo della tromba all'apertura del choke) si regola "
                               "per la f/D della parabola: KB2SA ha trovato 30 mm in CST, KA1GT 15 mm col sole su una "
                               "f/D 0,33. Guarda il G/T dei risultati a confronto."))
        sweep = (key, labels[key], list(np.linspace(lo, hi, int(n))))
    f_lo, f_hi = f0 * (1 - bw / 100), f0 * (1 + bw / 100)
    ffs = list(np.linspace(f_lo, f_hi, nff)) if nff > 1 else [f0]

    def cfg_for(cells):
        return openems_sim.DeepConfig(f_lo=f_lo, f_hi=f_hi, cells_per_lambda=int(cells), end_db=float(end_db),
                                      ff_freqs=[float(x) for x in ffs], dump_fields=dump,
                                      threads=int(threads), pad_lambda=float(pad),
                                      air_cells_per_lambda=0 if air == "come nel feed" else int(air),
                                      grading=float(grading), symmetry=int(sym), plate=dict(pl_cfg),
                                      **({**openems_sim.DISH_FF, "dish": dict(dish_pay)} if dish_pay else {"sphere": sphere}))

    plan = []                     # (label, geometry, config)
    if mode == "Sweep di un parametro" and sweep:
        k, lab, vals = sweep
        ov = dict(S.overrides.get(geo.kind, {}))
        for v in vals:
            g = geometry.build(geo.kind, f0, fD=float(S.get("fd_design") or dish.fD), wall=S.wall, **{**ov, k: float(v)})
            plan.append((f"{k}={v:.3f}", g, cfg_for(cells_list[0])))
    else:
        for cl in sorted(cells_list):
            plan.append((f"{cl} {i18n.tr('celle/λ')}" if mode != "Singola simulazione" else "", geo, cfg_for(cl)))
    if dish_pay:                                 # feed + dish: say it in the name; one run per probe for CP
        import dataclasses as _dc
        tag = f"feed + {i18n.tr('parabola')} {dish.D_mm / 10:g} cm"
        if both:
            plan = [(" · ".join(x for x in (lab, tag, f"{i18n.tr('sonda')} {k}") if x), g,
                     _dc.replace(cf, excite_port=k)) for lab, g, cf in plan for k in (1, 2)]
        else:
            plan = [(" · ".join(x for x in (lab, tag) if x), g, cf) for lab, g, cf in plan]
    if pl_cfg:                                   # the stack WR | plate | feed: say it in the name of every run
        plan = [(" · ".join(x for x in (lab, f"{pl_cfg['wg']} + λ/4") if x), g, cf) for lab, g, cf in plan]
    ul = (user_label or "").strip()
    if ul:
        plan = [(" · ".join(x for x in (ul, lab) if x), g, cf) for lab, g, cf in plan]
    if not plan:
        return
    est = [openems_sim.mesh_estimate(g, cf) for _, g, cf in plan]
    k_time, n_cal = openems_local.time_calibration()
    for e in est:
        e["time_min"] *= k_time
    rows = [{"Simulazione": lab or "singola", "Celle (M)": f"{e['cells'] / 1e6:.2f}", "RAM ~": f"{e['ram_mb']:.0f} MB",
             "Durata stimata": _fmt_time(e["time_min"] * 60)} for (lab, _, _), e in zip(plan, est)]
    st.dataframe(rows, hide_index=True, width="stretch")
    tot = sum(e["time_min"] for e in est) * 60
    calib = (i18n.tr("stima calibrata su {n} simulazioni già fatte su questo PC (×{k:.2f}), sempre indicativa").format(
             n=n_cal, k=k_time) if n_cal else
             i18n.tr("su un PC desktop tipico (stima indicativa: dipende da CPU e memoria; si calibra da sola dopo le prime simulazioni)"))
    st.caption(f"Totale stimato ≈ {_fmt_time(tot)}, {calib}. "
               "Le simulazioni girano una dopo l'altra in background: puoi continuare a usare FeedLab o chiuderlo.")
    study = {"Singola simulazione": "", "Convergenza della mesh": "convergenza",
             "Sweep di un parametro": f"sweep {sweep[0] if sweep else ''}"}[mode]
    project = {"dish": {"kind": dish.kind, "D_mm": dish.D_mm, "fD": dish.fD}, "material": S.get("material")}
    c = st.columns(3)
    old_oems = bool(env["py"]) and not env["py"].get("circ_port", True)
    if old_oems:
        st.error(OLD_OPENEMS)
    can_run = bool(env["py"]) and not old_oems
    if c[0].button("▶️ Avvia in background", type="primary", disabled=not can_run, key="oems_go"):
        jobs = [openems_local.create_job(g, cf, label=lab, study=study, project=project) for lab, g, cf in plan]
        openems_local.start_batch(jobs, env["py"]["python"], env["inst"])
        st.success(f"Avviate {len(jobs)} simulazioni. Seguile in **Simulazioni**.")
    if not can_run and not old_oems:
        c[0].caption("Prima installa openEMS (sezione ①).")
    if c[1].button("📦 Solo script (per un altro PC)", key="oems_scripts"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i, (lab, g, cf) in enumerate(plan):
                jd = openems_local.create_job(g, cf, label=lab, study=study, project=project)
                for f in ("feed.json", "job.json", json.loads((jd / "job.json").read_text())["script"]):
                    z.write(jd / f, f"{jd.name}/{f}")
            z.writestr("LEGGIMI_README.txt",
                       "Per ogni cartella: python -u sim_<feed>.py  (serve openEMS con i binding Python).\n"
                       "Poi carica results.json in FeedLab, scheda Full-wave openEMS > Risultati.\n\n"
                       "For each folder: python -u sim_<feed>.py  (needs openEMS with the Python bindings).\n"
                       "Then load results.json in FeedLab, tab Full-wave openEMS > Results.\n")
        S["oems_zip"] = buf.getvalue()
    if S.get("oems_zip"):
        with c[1]:
            _zn = _filenames.pick(st, f"openems_{geo.kind}_{f0:g}GHz", "oems_zip")
        c[1].download_button("Scarica gli script (.zip)", S["oems_zip"], file_name=f"{_zn}.zip")
    if can_run and c[2].button("🧊 Anteprima geometria (AppCSXCAD)", key="oems_prev"):
        d = openems_local.work_dir() / "_preview"
        p = openems_sim.make_deep_script(geo, d, plan[0][2])
        with st.spinner("Preparo il modello…"):
            S["oems_preview"] = openems_local.preview_geometry(p, env["py"]["python"], env["inst"])
    pv = S.get("oems_preview")
    if pv:
        if pv["ok"]:
            st.info("Si apre AppCSXCAD con il modello (nessuna simulazione).")
        else:
            st.error(i18n.tr("Anteprima non riuscita: {e}").format(e=pv["error"]))
            with st.expander("Log completo dell'anteprima"):
                st.caption(f"`{pv['log_path']}`")
                st.code(pv["log"][-6000:] or "…")


# ================================================================== 3. jobs
def _jobs_section(S):
    if st.button("🔄 Aggiorna lo stato", key="oems_jobs_refresh"):
        st.rerun()
    jobs = openems_local.list_jobs()
    if any(j["state"] in ("running", "queued") for j in jobs):
        _jobs_live(S)
    else:
        _jobs_list(jobs)


@_auto("3s")
def _jobs_live(S):
    _jobs_list(openems_local.list_jobs())


def _jobs_list(jobs):
    if not jobs:
        st.info("Nessuna simulazione. Avviane una da **Nuova analisi**.")
        return
    st.caption(f"Cartella: `{openems_local.work_dir()}`")
    for j in jobs[:30]:
        c = st.columns([4, 2, 3, 2])
        name = j["label"] if j["label"] and j["label"] != j["kind"] else ""
        c[0].markdown(f"**{j['kind']} {j['f_ghz']:g} GHz · {j['cells_per_lambda']} celle/λ**" + (f" · {name}" if name else "")
                      + (f" · _{i18n.tr(j['study'])}_" if j["study"] else "")
                      + f"  \n<small>{time.strftime('%d/%m %H:%M', time.localtime(j['created']))}</small>",
                      unsafe_allow_html=True)
        c[1].markdown(STATE_IT.get(j["state"], j["state"]))
        if j["state"] == "running":
            extra = f" · {j['energy_db']:.0f} dB" if j["energy_db"] is not None else ""
            c[2].progress(min(1.0, j["progress"]), text=f"{j['stage']}{extra} · resta {_fmt_time(j['eta_s'])}")
        elif j["state"] == "done":
            s = j["summary"]
            c[2].markdown(f"S11 {s.get('s11_f0_db', float('nan')):.1f} dB · D {s.get('Dmax_dbi', float('nan')):.1f} dBi · "
                          f"{_fmt_time(s.get('total_s'))}")
            if j["has_results"] and c[2].button("📊 Vedi i risultati", key="view" + j["name"]):
                _st.session_state["oems_view"] = j["dir"]
                st.rerun()
        elif j["state"] == "error":
            c[2].markdown(f"<small>{j['error'][:160]}</small>", unsafe_allow_html=True)
        with c[3].popover("⋯"):
            if j["state"] in ("running", "queued") and st.button("⏹️ Ferma", key="stop" + j["name"]):
                openems_local.stop_job(j["dir"])
            if st.button("📂 Apri cartella", key="open" + j["name"]):
                openems_local.open_folder(j["dir"])
            if j["state"] not in ("running", "queued") and st.button("🗑️ Elimina", key="del" + j["name"]):
                openems_local.delete_job(j["dir"])
            st.code(j["log_tail"][-1500:] or i18n.tr("(nessun log)"))


# ================================================================== 4. results
def _dish_inputs(S, dish, geo):
    with st.expander("Parabola e ricevitore per l'analisi", expanded=False):
        c = st.columns(4, vertical_alignment="bottom")
        kind = c[0].selectbox("Tipo", ["offset", "prime"], index=0 if dish.kind == "offset" else 1, key="da_kind")
        D = 10.0 * c[1].number_input("D (cm)", 5.0, 2000.0, round(float(dish.D_mm) / 10.0, 1), key="da_Dcm")
        fD = c[2].number_input("f/D (equivalente per offset)", 0.2, 2.0, float(dish.fD), 0.01, key="da_fD")
        from feedlab import elevation
        elevation.prime(S, "da_el", 1, 90)
        elev = c[3].slider("Elevazione °", 1, 90, key="da_el", on_change=elevation.changed, args=(S, "da_el"),
                           help="l'elevazione di lavoro: è la stessa del 3D (scheda ⑥) e del Laboratorio")
        c = st.columns(4, vertical_alignment="bottom")
        f = geo.f_ghz
        nf = c[0].number_input("NF LNA (dB)", 0.1, 20.0, 1.0 if f < 30 else 3.0 if f < 80 else 8.0, 0.1, key="da_nf")
        azen = c[1].number_input("Att. zenitale (dB)", 0.0, 10.0, 0.1 if f < 20 else 0.3 if f < 60 else 1.0, 0.05, key="da_az")
        rms = c[2].number_input("RMS superficie (mm)", 0.0, 3.0, float(min(getattr(dish, "rms_mm", None) or 0.1, 3.0)),
                                0.01, key="da_rms")
        line = c[3].number_input("Perdita linea (dB)", 0.0, 10.0, 0.1, 0.05, key="da_line")
    ohm = 0.0
    if not isinstance(geo, geometry.RectHornGeometry):
        mat = materials.MATERIALS.get(S.get("material", ""), None)
        if mat:
            ohm = materials.feed_ohmic_loss_db(geo.staircase(wavelength_mm(f) / 10), f, mat)
    blk = geo.blockage_diameter() if kind == "prime" else 0.0
    from . import rxchain
    rx = rxchain.extras(dish, S.get("rx_chain"), S.get("coax_ports") or 1)
    if kind != dish.kind and not S.get("rx_chain"):        # typical struts follow the dish type chosen here
        rx.update({k: v for k, v in rxchain.extras(type(dish)(kind, D, fD), None, S.get("coax_ports") or 1).items()
                   if k.startswith("strut")})
    return deep_analysis.DishSpec(kind, D, fD, elev, nf, azen, rms, line + ohm, block_diam_mm=blk, **rx)


def _rx_and_focus(d0):
    """Tsys breakdown (struts, mesh, second probe) and the feed position for receive and for transmit (KB2SA §6.5)."""
    ts = d0.get("tsys") or {}
    if ts:
        parts = [i18n.tr("antenna {a:.1f} K").format(a=ts["ant"])]
        if ts.get("struts"):
            parts.append(i18n.tr("di cui supporti {k:.1f} K").format(k=ts["struts"] * ts["ant"] / max(ts["t_ant"], 1e-9)))
        if ts.get("iso"):
            parts.append(i18n.tr("seconda sonda {k:.1f} K").format(k=ts["iso"]))
        parts += [i18n.tr("perdite {k:.1f} K").format(k=ts["line"]), i18n.tr("preamplificatore {k:.1f} K").format(k=ts["rx"])]
        tail = []
        if ts.get("leak"):
            tail.append(i18n.tr("rete: passa {p:.2f}% della potenza").format(p=100 * ts["leak"]))
        if ts.get("struts_eff", 1) < 1:
            tail.append(i18n.tr("ombra dei supporti: guadagno ×{e:.3f}").format(e=ts["struts_eff"]))
        st.caption(" · ".join([f"**Tsys {ts['sys']:.1f} K** = " + " + ".join(parts)] + tail))
    fo = d0.get("focus")
    if not fo:
        return
    with st.expander("📍 Posizione del feed: ricezione e trasmissione", expanded=False):
        st.caption("Il feed si sposta lungo l'asse attorno al centro di fase. Avvicinandolo alla parabola vede il bordo "
                   "sotto un angolo più largo (meno spillover verso il terreno caldo, quindi meno rumore), ma la fase "
                   "si sfuoca: per questo il punto migliore in ricezione (G/T massimo) non coincide con quello in "
                   "trasmissione (G massimo). Posizione = distanza del fuoco della parabola dal piano dell'apertura del "
                   "feed (+ = fuoco davanti all'apertura).")
        c = st.columns(3)
        c[0].metric("Migliore in RX (G/T)", f"{fo['best_rx_mm']:+.1f} mm",
                    help=i18n.tr("−{d:.2f} dB a 10 mm").format(d=fo["rx_drop_10mm_db"]))
        c[1].metric("Migliore in TX (G)", f"{fo['best_tx_mm']:+.1f} mm",
                    help=i18n.tr("−{d:.2f} dB a 10 mm").format(d=fo["tx_drop_10mm_db"]))
        c[2].metric("Distanza RX ↔ TX", f"{abs(fo['best_rx_mm'] - fo['best_tx_mm']):.1f} mm")
        fig = go.Figure()
        y0g, y0t = max(fo["gain_fit"]), max(fo["gt_fit"])
        fig.add_trace(go.Scatter(x=fo["fit_mm"], y=np.array(fo["gain_fit"]) - y0g, name="G (TX)"))
        fig.add_trace(go.Scatter(x=fo["fit_mm"], y=np.array(fo["gt_fit"]) - y0t, name="G/T (RX)"))
        fig.add_trace(go.Scatter(x=fo["pos_mm"], y=np.array(fo["gain_dbi"]) - y0g, mode="markers", showlegend=False,
                                 marker=dict(size=4, color="#1f77b4")))
        fig.add_trace(go.Scatter(x=fo["pos_mm"], y=np.array(fo["g_over_t_db"]) - y0t, mode="markers", showlegend=False,
                                 marker=dict(size=4, color="#ff7f0e")))
        for x, col in ((fo["best_tx_mm"], "#1f77b4"), (fo["best_rx_mm"], "#ff7f0e")):
            fig.add_vline(x=x, line_dash="dot", line_color=col)
        fig.update_layout(height=320, xaxis_title=i18n.tr("posizione del fuoco (mm)"), yaxis_title=i18n.tr("dB dal massimo"),
                          margin=dict(t=30, b=30))
        st.plotly_chart(fig, width="stretch")
        st.caption(i18n.tr("Stando nel punto TX si perdono {a:.2f} dB di G/T; nel punto RX {b:.2f} dB di guadagno. "
                           "Sulla parabola si regola col sole o col cielo freddo (scheda 🧪 Misure, guida alla taratura): "
                           "passi di 10 mm.").format(a=fo["rx_cost_at_tx_db"], b=fo["tx_cost_at_rx_db"])
                   + (" " + i18n.tr("L'ottimo cade al bordo dell'intervallo provato (±λ/2): il centro di fase è lontano "
                                    "dall'apertura.") if fo.get("edge") else ""))


def _results_section(S, geo, dish, polar_fig):
    _cst_farfield_section()
    done = [j for j in openems_local.list_jobs() if j["has_results"]]
    up = st.file_uploader("…oppure carica un results.json (da un altro PC)", type="json", key="oems_up")
    if up is not None:
        d = openems_local.work_dir() / "_uploaded" / time.strftime("%Y%m%d-%H%M%S")
        d.mkdir(parents=True, exist_ok=True)
        (d / "results.json").write_bytes(up.getvalue())
        S["oems_uploaded"] = str(d)
    opts = {j["dir"]: f"{j['kind']} {j['f_ghz']:g} GHz · {j['cells_per_lambda']} celle/λ · "
                      + (f"{j['label']} · " if j["label"] and j["label"] != j["kind"] else "")
                      + f"{i18n.tr(j['study'] or 'singola')} · {time.strftime('%d/%m %H:%M', time.localtime(j['created']))}"
            for j in done}
    if S.get("oems_uploaded"):
        opts = {S["oems_uploaded"]: "results.json caricato", **opts}
    if not opts:
        st.info("Nessun risultato ancora. Le simulazioni completate compaiono qui.")
        return
    view = S.pop("oems_view", None)
    if view in opts:
        S["oems_sel"] = [view]
        st.toast(i18n.tr("Simulazione selezionata in ④ Risultati."))
    elif "oems_sel" in S:
        S["oems_sel"] = [k for k in S["oems_sel"] if k in opts]
    else:
        S["oems_sel"] = list(opts)[:1]
    sel = st.multiselect("Simulazioni da analizzare (più di una = confronto)", list(opts),
                         format_func=lambda k: opts[k], key="oems_sel")
    if not sel:
        return
    spec = _dish_inputs(S, dish, geo)
    try:
        results = [(opts[k], deep_analysis.load(k)) for k in sel]
    except Exception as e:
        _diag.log_exc("reading openEMS results")
        st.error(f"Risultati non leggibili: {e}")
        return
    from feedlab import dish_fullwave
    if any(dish_fullwave.is_dish(x) for _, x in results):
        dres = [(lab, x) for lab, x in results if dish_fullwave.is_dish(x)]
        if len(dres) < len(results):
            st.info(i18n.tr("Le simulazioni feed + parabola si guardano a parte: mostro solo quelle."))
        _dish_view(S, dres, done, spec)
        return
    if len(results) > 1:
        _compare_view(results, spec)
        return
    label, r = results[0]
    rk = _key(r.path)
    st_ = _spec_tuple(spec)
    a = _analyze_cached(*rk, st_)
    for w in a["warnings"]:
        st.warning(w)
    s = a["s11"]
    d0 = a["f0_detail"]
    c = st.columns(3)
    c[0].metric("S11 a f0", f"{s['s11_f0_db']:.1f} dB", help=f"VSWR {s['vswr_f0']:.2f}")
    c[1].metric("Efficienza sulla parabola", f"{100 * d0['eta_total']:.1f} %")
    sph = a.get("sphere") or {}
    c[2].metric("Direttività del feed", f"{sph.get('D_dbi', a['per_freq'][0]['D_bor_dbi']):.2f} dBi")
    c = st.columns(3)
    c[0].metric("Guadagno", f"{d0['gain_dbi']:.2f} dBi")
    c[1].metric("G/T", f"{d0['g_over_t_db']:.2f} dB/K")
    c[2].metric("Centro di fase", f"{d0['phase_center']['d_mm']:+.2f} mm", help="+ = davanti all'apertura (verso il riflettore)")
    c = st.columns(3)
    c[0].metric("HPBW della parabola", f"{d0['hpbw_deg']:.3f}°", help="dal lobo full-wave del feed, per integrazione sull'apertura")
    c[1].metric("HPBW piano E / H", f"{d0['hpbw_E_deg']:.3f}° / {d0['hpbw_H_deg']:.3f}°")
    c[2].metric("Primo lobo laterale", f"{d0['sidelobe_db']:.1f} dB")

    fig = go.Figure(go.Scatter(x=r.freq_ghz, y=r.s11_db, name="openEMS"))
    fm = _fast_cached(*rk)
    if fm:
        fig.add_trace(go.Scatter(x=fm["freq_ghz"], y=fm["s11_db"], name="FeedLab rapido", line=dict(dash="dash")))
    for lvl in (-15, -20):
        fig.add_hline(y=lvl, line_dash="dot", line_color="gray")
    fig.update_layout(title="S11", xaxis_title="GHz", yaxis_title="dB", height=320)
    st.plotly_chart(fig, width="stretch")
    bw = lambda b: "—" if not b else f"{b['f_lo']:.3f}–{b['f_hi']:.3f} GHz ({b['pct']:.1f} %{'+' if b['beyond_sweep'] else ''})"  # noqa: E731
    st.caption(i18n.tr("Banda S11 < −15 dB: {b15} · < −20 dB: {b20} · minimo {m:.1f} dB a {f:.3f} GHz").format(
               b15=bw(s['bw15']), b20=bw(s['bw20']), m=s['s11_min_db'], f=s['f_min_ghz'])
               + (f" · Zin {s['zin_f0'].real:.0f}{s['zin_f0'].imag:+.0f}j Ω" if 'zin_f0' in s else ""))

    freqs = [ff.f_ghz for ff in r.ff]
    fsel = st.select_slider("Frequenza del lobo", freqs, value=min(freqs, key=lambda x: abs(x - r.f0)),
                            format_func=lambda x: f"{x:g} GHz", key="oems_fsel")
    ff = r.ff_at(fsel)
    c = st.columns(2)
    pp = ff.pattern()
    c[0].plotly_chart(polar_fig(pp, f"Lobo co-polare {fsel:g} GHz"), width="stretch")
    fig = go.Figure()
    ref = max(np.abs(pp.E).max(), np.abs(pp.H).max())
    for ph, col in ((0, "#d62728"), (45, "#2ca02c"), (90, "#1f77b4")):
        co, cr = ff.ludwig3(ph)
        fig.add_trace(go.Scatter(x=ff.theta, y=20 * np.log10(np.abs(co) / ref + 1e-12), name=f"co φ={ph}°", line=dict(color=col)))
        fig.add_trace(go.Scatter(x=ff.theta, y=20 * np.log10(np.abs(cr) / ref + 1e-12), name=f"cross φ={ph}°",
                                 line=dict(color=col, dash="dot")))
    fig.update_layout(title="Co/cross-polare (Ludwig-3)", xaxis_title="θ °", yaxis_title="dB", yaxis_range=[-50, 1], height=460)
    c[1].plotly_chart(fig, width="stretch")
    dp = _dish_cached(*rk, float(fsel), st_)
    ps = pp.shifted(dp["phase_center"]["d_lambda"])
    c = st.columns(2)
    fig = go.Figure()
    for v, nm, col in ((ps.E, "piano E", "#d62728"), (ps.H, "piano H", "#1f77b4")):
        fig.add_trace(go.Scatter(x=ps.theta_deg, y=np.degrees(np.angle(v * np.conj(v[0]))), name=nm, line=dict(color=col)))
    fig.update_layout(title=f"Fase riferita al centro di fase ({dp['phase_center']['d_mm']:+.2f} mm)", xaxis_title="θ °",
                      yaxis_title="°", xaxis_range=[0, 120], height=340)
    c[0].plotly_chart(fig, width="stretch")
    cv = dp["curve"]
    fig = go.Figure()
    for k, nm in (("total", "totale"), ("spill", "spillover"), ("illum", "illuminazione"), ("phase", "fase"), ("pol", "polarizz.")):
        fig.add_trace(go.Scatter(x=cv["fD"], y=100 * np.array(cv[k]), name=nm, line=dict(width=3 if k == "total" else 1.5)))
    fig.add_vline(x=spec.fD, line_dash="dash", line_color="gray")
    fig.update_layout(title=f"Efficienza vs f/D (ottimo {dp['best_fD']:.2f})", xaxis_title="f/D", yaxis_title="%",
                      yaxis_range=[40, 101], height=340)
    c[1].plotly_chart(fig, width="stretch")
    rows = [{"GHz": x["f_ghz"], "−10 dB E °": round(x["bw10_E"], 1), "−10 dB H °": round(x["bw10_H"], 1),
             "X-pol dB": round(x["xpol_peak_db"], 1), "F/B dB": round(x["fb_db"], 1), "D dBi": round(x["D_bor_dbi"], 2),
             "C. fase mm": round(x["pc_mm"], 2), "η %": round(100 * x["eta_total"], 1), "taper dB": round(x["edge_taper_db"], 1),
             "G dBi": round(x["gain_dbi"], 2), "G/T dB/K": round(x["g_over_t_db"], 2)} for x in a["per_freq"]]
    st.dataframe(rows, hide_index=True, width="stretch")
    e = d0["eff"]
    st.caption(f"A f0: spillover {100 * e['spillover']:.1f} % · illuminazione {100 * e['illumination']:.1f} % · fase "
               f"{100 * e['phase']:.1f} % · polarizzazione {100 * e['polarization']:.1f} % · bloccaggio {100 * e['blockage']:.1f} % · "
               f"T antenna {d0['t_ant']:.1f} K (cielo {d0['t_sky']:.1f} K) · spostamento del centro di fase in banda "
               f"{a['pc_spread_mm']:.2f} mm" + (f" · P irr./P acc. {sph['rad_eff']:.3f} · scostamento BOR1 {sph['bor_dev_db']:.2f} dB"
                                                if sph else "") + f" · mesh {(r.mesh.get('cells') or 0) / 1e6:.2f} M celle, "
               f"{_fmt_time(r.timing.get('total_s'))}")

    _rx_and_focus(d0)

    _dd = f"FeedLab_deep_{r.meta.get('kind')}"
    _dn = _filenames.pick(st, _dd, "oems_deep")
    c = st.columns(4)
    jd = Path(r.path).parent
    if c[0].button("📄 Report HTML", key="oems_rep"):
        S["oems_report"] = deep_analysis.html_report(r, a, spec, jd / "report.html").read_bytes()
    if S.get("oems_report"):
        c[0].download_button("Scarica il report", S["oems_report"], file_name=f"{_dn}.html",
                             mime="text/html")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for p in deep_analysis.export_csv(r, jd / "export") + deep_analysis.export_dat(r, jd / "export"):
            z.write(p, p.name)
    _da = "data" if i18n.get_lang() == "en" else "dati"
    c[1].download_button("CSV + .dat W1GHZ", buf.getvalue(), file_name=(f"{_dn}_{_da}.zip" if _dn != _dd else f"openems_{r.meta.get('kind')}_{_da}.zip"))
    if c[2].button("↪️ Usa questo lobo nelle altre schede", key="oems_use"):
        S.fullwave = openems_sim.load_results(r.path)
        st.success("Lobo full-wave caricato: la scheda *Simulazione & S11* può usarlo al posto del modello rapido.")
    if c[3].button("📂 Apri cartella", key="oems_open_res"):
        openems_local.open_folder(jd)


@_st.cache_data(show_spinner=False, max_entries=8)
def _dish_analyze_cached(path: str, mtime: float, partner: str, pmtime: float):
    from feedlab import dish_fullwave
    r = deep_analysis.load(path)
    pr = deep_analysis.load(partner) if partner else None
    a = dish_fullwave.analyze(r, pr)
    return r, a


def _dish_partner(r, done) -> str:
    """The run of the same feed + dish with the other probe fed (for circular polarisation)."""
    from feedlab import dish_fullwave
    for j in done:
        pth = Path(j["dir"]) / "results.json"
        if str(pth) == str(r.path) or not pth.exists():
            continue
        try:
            d = json.loads(pth.read_text())
        except Exception:
            continue
        if not (d.get("config") or {}).get("dish"):
            continue
        other = deep_analysis.DeepResult(d.get("meta", {}), np.zeros(1), np.zeros(1), None, None, [], None,
                                         d.get("config", {}), d.get("geometry", {}))
        if dish_fullwave.same_model(r, other):
            return str(pth)
    return ""


def _dish_view(S, results, done, spec):
    """FeedLab LSC: results of the feed + dish model (gain, S12, axial ratio, pattern, G/T against elevation)."""
    from feedlab import dish_fullwave
    rows, analyses = [], []
    for label, r0 in results:
        partner = _dish_partner(r0, done)
        r, a = _dish_analyze_cached(*_key(r0.path), partner, _key(partner)[1] if partner else 0.0)
        analyses.append((label, r, a))
        rows.append({"Simulazione": label, "G dBi": round(a["gain_dbi"], 2), "η apertura %": round(100 * a["eta_ap"], 1),
                     "S11 f0 dB": round(a["s11_f0_db"], 1),
                     "Isolamento dB": round(a["iso_f0_db"], 1) if "iso_f0_db" in a else None,
                     "HPBW E/H °": f"{a['E']['hpbw_deg']:.2f} / {a['H']['hpbw_deg']:.2f}",
                     "Rapp. assiale dB": round(_cp0(a)["ar_axis_db"], 2) if a.get("cp") else None})
    if len(analyses) > 1:
        st.dataframe(rows, hide_index=True, width="stretch")
    label, r, a = analyses[0]
    if len(analyses) > 1:
        label = st.selectbox("Dettagli di", [x[0] for x in analyses], key="oems_dish_pick")
        label, r, a = next(x for x in analyses if x[0] == label)
    st.markdown(i18n.tr("**Feed + parabola** · Ø {D:g} cm, f/D {fD:.3f}, fuoco a {foc:+.1f} mm dall'apertura del feed, "
                        "{f:g} GHz.").format(D=round(a["D_mm"] / 10.0, 1), fD=a["fD"], foc=a["focus_mm"] or 0.0, f=a["f_ghz"]))
    c = st.columns(4)
    c[0].metric("Guadagno", f"{a['gain_dbi']:.2f} dBi", help="4π·U / potenza accettata dalla sonda, tutta l'antenna")
    c[1].metric("Efficienza d'apertura", f"{100 * a['eta_ap']:.1f} %")
    c[2].metric("S11 a f0", f"{a['s11_f0_db']:.1f} dB", help="con la parabola davanti")
    if "iso_f0_db" in a:
        c[3].metric("Isolamento S12", f"{a['iso_f0_db']:.1f} dB", help=i18n.tr("peggiore in banda {w:.1f} dB").format(
            w=a["iso_min_db"]))
    c = st.columns(4)
    c[0].metric("HPBW piano E / H", f"{a['E']['hpbw_deg']:.2f}° / {a['H']['hpbw_deg']:.2f}°")
    c[1].metric("Primo lobo E / H", f"{a['E']['sidelobe_db']:.1f} / {a['H']['sidelobe_db']:.1f} dB")
    c[2].metric("Cross-pol (Ludwig 3)", f"{max(a['E']['xpol_db'], a['H']['xpol_db']):.1f} dB")
    if a.get("cp"):
        c[3].metric("Rapporto assiale sull'asse", f"{_cp0(a)['ar_axis_db']:.2f} dB",
                    help=i18n.tr("ibrido a 90° sulle due sonde; XPD {x:.1f} dB").format(x=_cp0(a)["xpd_db"]))
    else:
        c[3].caption(i18n.tr("Per il rapporto assiale servono le due simulazioni (sonda 1 e sonda 2)."))
    df = a["field"]
    fig = go.Figure()
    for ph, nm, col in ((0.0, "E", "#d62728"), (90.0, "H", "#1f77b4")):
        ang, co, cr = df.plane_cut(ph)
        k = 4 * np.pi / (2 * dish_fullwave.ETA0) / df.pacc
        fig.add_trace(go.Scatter(x=ang, y=10 * np.log10(k * np.abs(co) ** 2 + 1e-30), name=f"co {nm}", line=dict(color=col)))
        fig.add_trace(go.Scatter(x=ang, y=10 * np.log10(k * np.abs(cr) ** 2 + 1e-30), name=f"cross {nm}",
                                 line=dict(color=col, dash="dot")))
    gmax = a["gain_dbi"]
    fig.update_layout(title=i18n.tr("Lobo dell'antenna intera (guadagno)"), xaxis_title="θ °", yaxis_title="dBi",
                      xaxis_range=[-60, 60], yaxis_range=[gmax - 60, gmax + 2], height=420)
    st.plotly_chart(fig, width="stretch")
    c = st.columns(2)
    fig = go.Figure(go.Scatter(x=r.freq_ghz, y=r.s11_db, name="S11"))
    if "s21_db" in a:
        fig.add_trace(go.Scatter(x=r.freq_ghz, y=a["s21_db"], name="S21"))
    fig.update_layout(title="S11 / S21", xaxis_title="GHz", yaxis_title="dB", height=320)
    c[0].plotly_chart(fig, width="stretch")
    if a["gain_band"]:
        gb = a["gain_band"]
        fig = go.Figure(go.Scatter(x=[x["f_ghz"] for x in gb], y=[x["gain_dbi"] for x in gb], mode="lines+markers"))
        fig.update_layout(title=i18n.tr("Guadagno in banda"), xaxis_title="GHz", yaxis_title="dBi", height=320)
        c[1].plotly_chart(fig, width="stretch")

    st.subheader("G/T in funzione dell'elevazione")
    c = st.columns(3)
    model = c[0].radio("Cielo e terreno", ["antc", "feedlab"], horizontal=True, key="oems_dish_sky",
                       format_func={"antc": "ANTC (KB2SA)", "feedlab": "atmosfera FeedLab"}.get,
                       help="ANTC: la tabella di temperatura di brillanza del codice Matlab che usa Bill KB2SA con CST. "
                            "FeedLab: cielo dall'attenuazione atmosferica, terreno a 290 K")
    tilt = c[1].radio("Piano verticale", [90.0, 0.0], horizontal=True, key="oems_dish_tilt",
                      format_func={90.0: "piano H (come ANTC)", 0.0: "piano E"}.get,
                      help="il piano del lobo che, alzando la parabola, guarda verso il terreno")
    fld = df
    if a.get("cp"):
        if c[2].checkbox("Polarizzazione circolare (ibrido)", True, key="oems_dish_cp"):
            fld = _cp0(a)["field"]
    gt = dish_fullwave.gt_vs_elevation(fld, a["D_mm"], np.arange(0, 91, 2), model, float(tilt), spec.nf_db,
                                       spec.line_loss_db, spec.rms_mm, a.get("iso_f0_db"), spec.zenith_db)
    els = [x["elev"] for x in gt["rows"]]
    from feedlab import elevation
    el_w = elevation.get(S)
    g_w = float(np.interp(el_w, els, [x["g_over_t_db"] for x in gt["rows"]]))
    t_w = float(np.interp(el_w, els, [x["t_ant"] for x in gt["rows"]]))
    fig = go.Figure(go.Scatter(x=els, y=[x["g_over_t_db"] for x in gt["rows"]], name="G/T (dB/K)"))
    fig.add_trace(go.Scatter(x=els, y=[x["t_ant"] for x in gt["rows"]], name="T antenna (K)", yaxis="y2",
                             line=dict(dash="dot")))
    fig.add_trace(go.Scatter(x=[el_w], y=[g_w], mode="markers+text", name=i18n.tr("elevazione di lavoro"),
                             text=[f"{el_w:.0f}° · {g_w:.2f} dB/K · {t_w:.1f} K"], textposition="bottom right",
                             marker=dict(size=11, color="#c92a2a", line=dict(color="white", width=2))))
    fig.update_layout(xaxis_title=i18n.tr("elevazione °"), yaxis_title="G/T dB/K", height=380,
                      yaxis2=dict(overlaying="y", side="right", title="K"))
    st.plotly_chart(fig, width="stretch")
    at = {x["elev"]: x for x in gt["rows"]}
    st.caption(i18n.tr("Guadagno all'ingresso dell'LNA {g:.2f} dBi (NF {nf:.2f} dB, perdite {l:.2f} dB, rugosità {rms:.2f} mm, "
                       "dalla sezione «Parabola e ricevitore»). T antenna a 10°/30°/90°: {t10:.1f} / {t30:.1f} / "
                       "{t90:.1f} K. Metodo ANTC (M. Macaš, R. Galuščák): il lobo intero pesato con la temperatura di "
                       "cielo e terreno, girando l'antenna dallo zenit all'orizzonte.").format(
        g=gt["gain_dbi"], nf=spec.nf_db, l=spec.line_loss_db, rms=spec.rms_mm, t10=at[10.0]["t_ant"],
        t30=at[30.0]["t_ant"], t90=at[90.0]["t_ant"]))
    csv = "elev_deg,t_ant_K,t_sys_K,g_over_t_dB\n" + "".join(
        f"{x['elev']:g},{x['t_ant']:.2f},{x['t_sys']:.2f},{x['g_over_t_db']:.3f}\n" for x in gt["rows"])
    c = st.columns(2)
    c[0].download_button("G/T vs elevazione (.csv)", csv, file_name="feedlab_gt_vs_elevation.csv", mime="text/csv")
    if c[1].button("Campo lontano in formato CST (.txt, per ANTC)", key="oems_dish_cst"):
        S["oems_dish_cst"] = dish_fullwave.write_cst_farfield(fld)
    if S.get("oems_dish_cst"):
        c[1].download_button("Scarica il campo lontano (.txt)", S["oems_dish_cst"], file_name="feedlab_farfield_cst.txt",
                             mime="text/plain", help="stesso formato dell'export ASCII di CST (θ, φ a passi di 1°): si "
                                                     "usa con il codice Matlab ANTC di Bill KB2SA")


def _cst_farfield_section():
    """FeedLab LSC: G/T against elevation from a CST far field of the whole antenna (the ANTC input of Bill KB2SA)."""
    from feedlab import dish_fullwave
    with st.expander("📥 Campo lontano CST dell'antenna intera: T antenna e G/T in funzione dell'elevazione"):
        st.caption("Per chi simula parabola + feed in CST, come Bill KB2SA: esporta il campo lontano (Farfield > Export, "
                   "ASCII, θ e φ a passi di 1°) e caricalo qui. FeedLab fa il calcolo di ANTC (M. Macaš, R. Galuščák).")
        up = st.file_uploader("Campo lontano CST (.txt)", type=["txt", "dat"], key="oems_cst_ff")
        if up is None:
            return
        try:
            ff = dish_fullwave.read_cst_farfield(up.getvalue().decode("utf-8", "replace"))
        except Exception as e:
            st.error(i18n.tr("File non leggibile: {e}").format(e=e))
            return
        c = st.columns(4)
        f = c[0].number_input("Frequenza (MHz)", 1000.0, 10000.0, 1296.0, 1.0, key="oems_cst_f")
        nf = c[1].number_input("NF LNA (dB)", 0.05, 5.0, 0.3, 0.05, key="oems_cst_nf")
        loss = c[2].number_input("Perdita linea (dB)", 0.0, 3.0, 0.0, 0.05, key="oems_cst_loss")
        model = c[3].radio("Cielo e terreno", ["antc", "feedlab"], horizontal=True, key="oems_cst_sky",
                           format_func={"antc": "ANTC (KB2SA)", "feedlab": "atmosfera FeedLab"}.get)
        els = list(range(0, 91, 2))
        ta = dish_fullwave.antenna_temp_curve(ff["theta"], ff["phi"], ff["value"], els, model, f_ghz=f / 1000)
        from feedlab import rxchain, noise as _noise
        g = float(ff["value"].max()) * 10 ** (-loss / 10)
        gt = [10 * np.log10(g / rxchain.system_temp(t, loss, _noise.receiver_temp(nf))["sys"]) for t in ta]
        fig = go.Figure(go.Scatter(x=els, y=gt, name="G/T (dB/K)"))
        fig.add_trace(go.Scatter(x=els, y=ta, name="T antenna (K)", yaxis="y2", line=dict(dash="dot")))
        fig.update_layout(xaxis_title=i18n.tr("elevazione °"), yaxis_title="G/T dB/K", height=360,
                          yaxis2=dict(overlaying="y", side="right", title="K"))
        st.plotly_chart(fig, width="stretch")
        st.caption(i18n.tr("{q} massima {d:.2f} dBi · T antenna a 10°/30°/90°: {a:.1f} / {b:.1f} / {c:.1f} K.").format(
            q=i18n.tr("Guadagno" if ff["quantity"] == "gain" else "Direttività"), d=10 * np.log10(ff["value"].max()),
            a=ta[5], b=ta[15], c=ta[45]))


def _compare_view(results, spec):
    rows = _compare_cached(tuple((lab, r.path, _key(r.path)[1]) for lab, r in results), _spec_tuple(spec))
    table = [{"Simulazione": r["label"].split(" · ")[1] if " · " in r["label"] else r["label"],
              "celle/λ": r["cells_per_lambda"], "M celle": round(r["cells_M"], 2), "min": round(r["time_min"], 1),
              "S11 f0 dB": round(r["s11_f0_db"], 1), "S11 peggiore dB": round(r["s11_max_band_db"], 1),
              "D dBi": round(r["D_dbi"], 2), "η %": round(100 * r["eta"], 1), "C. fase mm": round(r["pc_mm"], 2),
              "X-pol dB": round(r["xpol_db"], 1), "G dBi": round(r["gain_dbi"], 2), "G/T": round(r["g_over_t_db"], 2)}
             for r in rows]
    st.dataframe(table, hide_index=True, width="stretch")
    if len({r["cells_per_lambda"] for r in rows}) == len(rows):
        conv = deep_analysis.convergence([dict(r) for r in rows])
        if conv["ok"] is True:
            st.success("Mesh convergente: tra le due mesh più fitte D cambia < 0.1 dB, η < 0.5 %, S11 < 2 dB.")
        elif conv["ok"] is False:
            st.warning("Mesh non ancora convergente: aggiungi una simulazione con più celle per λ.")
    fig = go.Figure()
    for label, r in results:
        fig.add_trace(go.Scatter(x=r.freq_ghz, y=r.s11_db, name=label.split(" · ")[1] if " · " in label else label))
    fig.update_layout(title="S11 a confronto", xaxis_title="GHz", yaxis_title="dB", height=360)
    st.plotly_chart(fig, width="stretch")
    best = max(rows, key=lambda r: r["g_over_t_db"])
    st.info(f"G/T migliore: **{best['label']}** ({best['g_over_t_db']:.2f} dB/K, η {100 * best['eta']:.1f} %).")


# ================================================================== entry point
def render(S, geo, polar_fig, feed_dish=None):
    st.header("Deep analysis full-wave con openEMS (opzionale)")
    st.caption("FeedLab funziona anche senza openEMS: le altre schede usano il simulatore rapido (secondi). openEMS (FDTD, "
               "gratuito) serve solo se vuoi un'analisi di riferimento: una simulazione richiede da alcuni minuti a ore, "
               "per questo la avvii tu, quando serve, e gira in background.")
    dish = S.dish or wizard.dish_from_prime(600, 0.6)
    t = st.tabs(["① Installazione openEMS", "② Nuova analisi", "③ Simulazioni", "④ Risultati", "⑤ Space mapping",
                 "⑥ Simulazione feed + parabola", "⑦ Modello STEP (CST)"])
    with t[0]:
        _install_section(S)
    with t[1]:
        _new_section(S, geo, dish)
    with t[2]:
        _jobs_section(S)
    with t[3]:
        _results_section(S, geo, dish, polar_fig)
    with t[4]:
        _spacemap_section(S, geo, dish)
    with t[5]:          # scripts for openEMS / CST with the dish in front (Ivan, 2026-12-05: from the Drawing tab)
        if feed_dish is not None:
            feed_dish()
    with t[6]:          # a whole feed + dish model from a STEP file, as it is (Bill KB2SA, 2026-12-05)
        _step_section(S)


# ================================================================== 7. STEP model (CST export)
@_st.cache_data(show_spinner=False, max_entries=4)
def _step_import_cached(data: bytes, name: str, f0: float, cells: int, air: int) -> dict:
    import tempfile
    from feedlab import openems_step
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / name
        p.write_bytes(data)
        return openems_step.import_step(p, f0, 1.05 * f0, cells, air)


def _step_section(S):
    from feedlab import openems_step
    st.subheader("Modello STEP: feed + parabola così com'è")
    st.caption("Carica il modello 3D completo esportato da CST o da un CAD (STEP AP203/AP214/AP242, millimetri): feed, "
               "sonde con il loro coassiale, setto, choke, parabola primo fuoco e bordo. Ogni solido diventa metallo "
               "perfetto in openEMS senza cambiare forma; i solidi «Air» restano vuoti. Ogni coassiale (pin dentro un "
               "tubo, a filo all'estremità esterna) diventa una porta da 50 Ω. Una simulazione per porta, come in CST.")
    up = st.file_uploader("File STEP", type=["stp", "step"], key="oems_step_file")
    c = st.columns(3)
    f0 = c[0].number_input("Frequenza (MHz)", 1200.0, 9500.0, 1296.0, 1.0, key="oems_step_f") / 1000.0
    cells = c[1].selectbox("Celle per λ nel feed", [30, 50, 100, 120], index=2, key="oems_step_cells",
                           help="100 per i risultati; 30 solo per una prova veloce")
    air = c[2].selectbox("Celle per λ in aria", [12, 16, 20], index=1, key="oems_step_air",
                         help="tra feed e parabola e fino al bordo del dominio")
    if up is None:
        return
    try:
        with st.spinner("Lettura dello STEP e conversione (circa un minuto)..."):
            G = _step_import_cached(up.getvalue(), up.name, float(f0), int(cells), int(air))
    except Exception as e:
        st.error(i18n.tr("Lo STEP non si può convertire: {e}").format(e=e))
        return
    d = G["dish"]
    st.success(i18n.tr("Parabola Ø {D:.1f} cm, f/D {fD:.3f}, fuoco a {foc:+.1f} mm dalla bocca del feed; {n} porte "
                       "coassiali.").format(D=d["D"] / 10.0, fD=d["fD"], foc=d["focus_mm"], n=len(G["ports"])))
    st.dataframe(openems_step.report_rows(G), hide_index=True, width="stretch")
    if not G["ports"]:
        st.warning("Nessuna porta coassiale trovata: serve un pin dentro un tubo, a filo all'estremità esterna.")
        return
    cfg = openems_step.default_config(G, air_cells_per_lambda=int(air))
    c = st.columns(2)
    c[0].download_button("📦 File openEMS (una cartella per porta)", openems_step.scripts_zip(G, cfg),
                         file_name=f"openems_{Path(up.name).stem}.zip", mime="application/zip", key="oems_step_zip",
                         help="script per ogni porta, run_both.py e istruzioni: si lanciano su qualsiasi PC con openEMS")
    inst = openems_local.find_install()
    py = openems_local.find_working_python(inst) if inst.found else None
    if c[1].button("▶️ Avvia qui in background (una simulazione per porta)", disabled=not py, key="oems_step_run"):
        jobs = openems_step.create_jobs(G, cfg, label=Path(up.name).stem)
        openems_local.start_batch(jobs, py["python"], inst)
        st.success("Simulazioni avviate: le segui in ③ Simulazioni, i risultati sono in ④ Risultati.")
    if not py:
        c[1].caption("openEMS non installato: scheda ① Installazione.")


# ================================================================== 5. space mapping
def _cells_help(f0):
    n = openems_sim.suggested_cells(f0)
    c = 299.792458 / f0 / n
    return i18n.tr("consigliato per questa banda: {n} celle/λ (cella {c:.2f} mm, quote arrotondate al massimo di ±{e:.2f} mm, come la tolleranza di lavorazione); più celle = più precisione, più RAM e tempo").format(n=n, c=c, e=c / 2)


def _sm_cfg(f0, cells):
    return openems_sim.DeepConfig(f_lo=f0 * 0.95, f_hi=f0 * 1.05, cells_per_lambda=int(cells), ff_freqs=[float(f0)],
                                  sphere=False, n_freq=101)


def _sm_launch(study: spacemap.SMStudy, pt: spacemap.SMPoint, env, cells: int):
    g = geometry.build(study.kind, study.f_ghz, fD=study.fD_design or study.sc.fD, wall=study.wall, **pt.over)
    i = study.points.index(pt)
    jd = openems_local.create_job(g, _sm_cfg(study.f_ghz, cells), label=f"SM {study.id} #{i}",
                                  study=f"space mapping {study.id}")
    pt.job = str(jd)
    study.save(openems_local.work_dir())
    openems_local.start_batch([jd], env["py"]["python"], env["inst"])


def _sm_fullwave(study):
    def fw(p):
        if not p.job:
            return None
        js = openems_local.job_state(p.job)
        if js["state"] == "done":
            return spacemap.fullwave_metrics(Path(p.job) / "results.json", study, p.over)
        if js["state"] in ("error", "stopped", "interrotto"):
            raise RuntimeError(f"simulazione {js['state']}: {js['error'][:200]}")
        return None
    return fw


def _sm_advance(study, env, cells):
    try:
        pt = spacemap.step(study, fullwave=_sm_fullwave(study))
    except RuntimeError as ex:
        study.status, study.note = "errore", str(ex)
        study.save(openems_local.work_dir())
        return
    study.save(openems_local.work_dir())
    if pt is not None and env["py"]:
        _sm_launch(study, pt, env, cells)


def _spacemap_section(S, geo, dish):
    st.markdown("Il **modello rapido** esplora, **openEMS** verifica pochi candidati e le differenze **correggono** il "
                "modello rapido, che viene ottimizzato di nuovo. Si ripete finché il risultato full-wave smette di migliorare "
                "(space mapping). Ogni iterazione è una simulazione openEMS in background.")
    env = _env_state(S)
    kind = geo.kind
    if kind not in geometry.MODEMATCH_OK or kind not in explore.TUNABLE or isinstance(geo, geometry.RectHornGeometry):
        st.info("Lo space mapping usa il modello rapido: disponibile per guida aperta, W2IMU, Skobelev, Pickett-Potter.")
    else:
        c = st.columns(4, vertical_alignment="bottom")
        objective = c[0].selectbox("Obiettivo", list(explore.OBJECTIVES), format_func=lambda k: explore.OBJECTIVES[k],
                                   index=1, key="sm_obj")
        keys = c[1].multiselect("Quote da ottimizzare", [k for k, _, _ in explore.TUNABLE[kind]],
                                default=[k for k, _, _ in explore.TUNABLE[kind]][:2], key="sm_keys",
                                format_func=lambda k: dict((a, b) for a, b, _ in explore.TUNABLE[kind])[k])
        cells = c[2].select_slider("Celle per λ", openems_sim.CELL_PRESETS, openems_sim.suggested_cells(geo.f_ghz),
                                   key=f"sm_cells_{geo.f_ghz:g}", help=_cells_help(geo.f_ghz))
        max_iter = c[3].slider("Simulazioni openEMS massime", 2, 8, 5, key="sm_max")
        c = st.columns(3, vertical_alignment="bottom")
        tol_mm = c[0].number_input("Convergenza: variazione quote < (mm)", 0.001, 0.2, 0.01, 0.005, format="%.3f", key="sm_tol")
        s11_lim = c[1].slider("S11 massimo (dB)", -30, -10, -18, key="sm_s11")
        auto = c[2].checkbox("Avanza da solo a fine simulazione", True, key="sm_auto",
                             help="quando la scheda è aperta, FeedLab controlla ogni 10 s e lancia il candidato successivo")
        est = openems_sim.mesh_estimate(geo, _sm_cfg(geo.f_ghz, cells))
        st.caption(f"Ogni simulazione ≈ {_fmt_time(est['time_min'] * 60)}, RAM ≈ {est['ram_mb']:.0f} MB; "
                   f"in totale al massimo {max_iter} simulazioni.")
        if st.button("▶️ Avvia space mapping", type="primary", disabled=not env["py"] or not keys, key="sm_go"):
            sc = explore.Scenario(dish.kind, dish.D_mm, dish.fD, material=S.get("material", "Ottone CuZn39Pb3"))
            with st.spinner("Punto di partenza…"):
                study = spacemap.new_study(kind, geo.f_ghz, sc, objective, keys, dict(S.overrides.get(kind, {})),
                                           S.wall, None, s11_lim, tol_mm, max_iter)
                study.note = "auto" if auto else ""
                _sm_launch(study, study.points[0], env, cells)
            st.success("Prima simulazione avviata: segui l'avanzamento qui sotto e in **Simulazioni**.")
        if not env["py"]:
            st.caption("Prima installa openEMS (sezione ①).")
    st.divider()
    _sm_studies(S, env)


@_auto("10s")
def _sm_studies(S, env):
    studies = spacemap.list_studies(openems_local.work_dir())
    if not studies:
        st.info("Nessuno studio di space mapping.")
        return
    for study in studies[:10]:
        cells = S.get(f"sm_cells_{study.f_ghz:g}", openems_sim.suggested_cells(study.f_ghz))
        if study.status == "in corso" and study.note == "auto":
            last = study.points[-1]
            if last.job and openems_local.job_state(last.job)["state"] in ("done", "error", "stopped", "interrotto"):
                _sm_advance(study, env, cells)
        best = spacemap.best_point(study)
        with st.expander(f"{study.kind} {study.f_ghz:g} GHz · {explore.OBJECTIVES[study.objective]} · {study.status} · "
                         f"{sum(1 for p in study.points if p.fw)} simulazioni", expanded=study is studies[0]):
            rows = []
            x0 = study.x0()
            for i, p in enumerate(study.points):
                stt = openems_local.job_state(p.job)["state"] if p.job else "—"
                r = {"#": i}
                for k in study.keys:
                    r[k] = f"{p.over.get(k, x0[k]):.3f}"
                r["Obiettivo rapido"] = f"{p.fast['objective']:.2f}"
                r["Obiettivo openEMS"] = f"{p.fw['objective']:.2f}" if p.fw else STATE_IT.get(stt, stt)
                r["Δ openEMS − rapido"] = f"{p.fw['objective'] - p.fast['objective']:+.2f}" if p.fw else ""
                r["η openEMS"] = f"{100 * p.fw['eta']:.1f} %" if p.fw else ""
                r["S11 openEMS"] = f"{p.fw['s11_db']:.1f} dB" if p.fw else ""
                rows.append(r)
            st.dataframe(rows, hide_index=True, width="stretch")
            if study.note and study.note != "auto":
                st.warning(study.note)
            c = st.columns(3)
            if study.status == "in corso" and study.note != "auto":
                last = study.points[-1]
                ready = last.job and openems_local.job_state(last.job)["state"] == "done"
                if c[0].button("➡️ Iterazione successiva", disabled=not ready, key="smn" + study.id):
                    with st.spinner("Correzione del modello rapido e nuovo candidato…"):
                        _sm_advance(study, env, cells)
            if best is not None and c[1].button("✅ Applica il migliore al progetto", key="sma" + study.id):
                S.overrides[study.kind] = {k: v for k, v in best.over.items()}
                for k, v in best.over.items():
                    S[f"lab_{study.kind}_{k}"] = float(v)
                st.success("Quote applicate: le trovi in Progetto feed e Laboratorio.")
            if best is not None:
                c[2].caption(f"Migliore verificato full-wave: {best.fw['objective']:.2f} "
                             f"(η {100 * best.fw['eta']:.1f}%, S11 {best.fw['s11_db']:.1f} dB)")
