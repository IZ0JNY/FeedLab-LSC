"""The whole Streamlit app runs without exceptions — without openEMS, and with an (fake) openEMS installed and a
completed simulation, so that the deep-analysis views are rendered too. Skipped where streamlit is missing."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FAKE = Path(__file__).resolve().parent / "fake_openems"


def _errors(at):
    return [e.value for e in at.exception]


def _start(at, band="1296", feed="w2imu"):
    """The app starts blank: choose band, material and feed type like a user (FeedLab LSCX: the dish is always the
    custom one, prime focus with the typical values of the band until the user changes them)."""
    b = next(s for s in at.selectbox if s.label == "Banda")
    b.select(next(o for o in b.options if o.startswith(band))).run()
    at.selectbox(key="material_sel").select("Ottone CuZn39Pb3").run()
    if feed:
        next(s for s in at.selectbox if s.label == "Tipo di feed").select(feed).run()
    return at


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("FEEDLAB_CONFIG", str(tmp_path / "cfg"))
    monkeypatch.setenv("FEEDLAB_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("OPENEMS_INSTALL_PATH", raising=False)
    monkeypatch.setenv("FEEDLAB_LANG", "it")          # CI runners have an English locale
    monkeypatch.setenv("FEEDLAB_NO_UPDATE_CHECK", "1")  # no network call / new-version popup in tests
    monkeypatch.setenv("FEEDLAB_DOWNLOADS", str(tmp_path / "dl"))  # not the real Downloads folder
    monkeypatch.chdir(ROOT)
    return tmp_path


def test_app_runs_without_openems(isolated):
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    assert not at.exception, _errors(at)
    text = " ".join(m.value for m in at.markdown) + " ".join(c.value for c in at.caption)
    assert "openEMS" in text
    assert any("Per iniziare seleziona" in i.value for i in at.info)       # blank start: nothing chosen yet
    assert at.selectbox(key="material_sel").value == "Alluminio 6082/6061 T6"   # except the material preset
    _start(at)
    assert not at.exception, _errors(at)
    assert not any("Per iniziare seleziona" in i.value for i in at.info)


def test_app_with_openems_and_results(isolated, monkeypatch):
    from feedlab import geometry, openems_local, openems_sim
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(FAKE), str(ROOT)]))
    root = isolated / "oems" / "openEMS"
    root.mkdir(parents=True)
    (root / openems_local.EXE).write_text("")
    openems_local.save_settings(openems_root=str(root), python=sys.executable)
    # one completed job (the feed chosen in _start: W2IMU 1296 MHz)
    geo = geometry.build("w2imu", 1.296, fD=0.6)
    jd = openems_local.create_job(geo, openems_sim.DeepConfig(cells_per_lambda=15, sphere_step=6), label="smoke")
    r = subprocess.run([sys.executable, "-u", str(jd / json.loads((jd / "job.json").read_text())["script"])], cwd=jd,
                       capture_output=True, text=True, env=os.environ.copy(), timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    (jd / "runner.json").write_text(json.dumps({"state": "done"}))
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    assert not at.exception, _errors(at)
    text = " ".join(m.value for m in at.markdown) + " ".join(str(s.value) for s in at.success)
    assert "Binding Python funzionanti" in text
    labels = [m.label for m in at.metric]
    assert "Centro di fase" in labels and "G/T" in labels


def test_mesh_convergence_at_6cm(isolated):
    """0.4.30: choosing Mesh convergence raised an error (default cells/λ not among the options)."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, "5760")
    next(r for r in at.radio if r.label == "Tipo di analisi").set_value("Convergenza della mesh").run()
    assert not at.exception, _errors(at)
    ms = next(m for m in at.multiselect if m.label == "Celle per λ")
    assert len(ms.value) == 3


@pytest.mark.parametrize("lang", ["en"])
def test_app_runs_in_every_language(isolated, lang):
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.session_state["lang"] = lang
    at.run()
    assert not at.exception, _errors(at)
    tabs = [t.label for t in at.tabs]
    assert tabs and not any("Procedura guidata" in t or "Progetto feed" in t for t in tabs), tabs


@pytest.mark.parametrize("band", ["1296", "2320", "2304", "3400", "5760"])
def test_lsc_bands_have_coax_input_and_no_waveguide(isolated, band):
    """FeedLab LSCX: 23/13/9/6 cm in the band list, no WR guide or square base in the sidebar, coaxial input tab with
    the N/SMA connector holes."""
    from feedlab import geometry
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, band)
    assert not at.exception, _errors(at)
    assert not [s for s in at.selectbox if s.label.startswith("Guida d'onda")]
    assert not [r for r in at.radio if r.label == "Base del feed"]
    assert at.radio(key="coax_con").value == ("SMA" if band == "5760" else "N")
    at.radio(key="coax_ports").set_value(2).run()
    assert not at.exception, _errors(at)
    assert geometry.COAX["ports"] == 2
    assert any("Fori per il connettore" in m.value for m in list(at.markdown) + list(at.subheader))
    geometry.COAX.update(connector="auto", ports=1)


def test_3cm_works_like_feedlab(isolated):
    """3 cm (Ivan 5/12/2026): the program becomes FeedLab 1.1.0: its feeds only there, output WR-75 / WR-90 (no SMA),
    the mounting and λ/4 plate tabs replace the coaxial one, no septum tab."""
    from feedlab import geometry
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, "1296", feed=None)
    k = next(s for s in at.selectbox if s.label == "Tipo di feed")
    assert not [o for o in k.options if o.startswith(("Pickett", "Axial", "Dual-Flare"))], k.options
    _start(at, "10368", feed="axial_corrugated")
    assert not at.exception, _errors(at)
    k = next(s for s in at.selectbox if s.label == "Tipo di feed")
    for n in ("Pickett-Potter", "Dual-mode 'optimum' Skobelev", "Axial Corrugated", "Dual-Flare, IZ0JNY", "Guida circolare aperta"):
        assert any(o.startswith(n) for o in k.options), (n, k.options)
    assert not any(o.startswith("KB2SA") for o in k.options)
    tabs = [t.label for t in at.tabs]
    assert "🔩 Montaggio feed + piastrina" in tabs and "🔲 Piastrina WR" in tabs and "Ingresso coassiale" not in tabs
    assert "🌀 Feed septum" not in tabs
    assert at.radio(key="x_out").options == ["WR-75", "WR-90"]
    assert at.radio(key="x_out").value == "WR-90" and at.session_state["wr_wg"] == "WR-90"
    at.radio(key="x_out").set_value("WR-75").run()
    assert not at.exception, _errors(at)
    assert at.session_state["wr_wg"] == "WR-75"
    # the project's frequency is locked (Ivan 5/12/2026): 23 cm is refused, the warning offers the procedure again
    b = next(s for s in at.selectbox if s.label == "Banda")
    b.select(next(o for o in b.options if o.startswith("1296"))).run()
    assert not at.exception, _errors(at)
    assert at.session_state["f_ghz"] == 10.368 and at.session_state["feed_kind"] == "axial_corrugated"
    assert any("bloccata" in w.value for w in at.sidebar.warning)
    next(x for x in at.button if x.label.startswith("🧭 Ricomincia")).click().run()
    assert not at.exception, _errors(at)
    # back to 23 cm: LSC feeds and coaxial input, the 3 cm feed is not kept
    assert at.session_state["f_ghz"] == 1.296 and at.session_state["feed_kind"] is None
    tabs = [t.label for t in at.tabs]
    assert "Ingresso coassiale" in tabs and "🌀 Feed septum" in tabs and "🔲 Piastrina WR" not in tabs


def test_dimension_edit_with_apply_button(isolated):
    """Editing a dimension and pressing "Applica modifiche" rebuilds the feed (e.g. the input guide length)."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, feed="w2imu")
    at.number_input(key="in_w2imu_C_phasing").set_value(400.0).run()
    next(b for b in at.button if b.label == "Applica modifiche").click().run()
    assert not at.exception, _errors(at)
    assert at.session_state["overrides"]["w2imu"]["C"] == 400.0
    assert at.number_input(key="in_w2imu_C_phasing").value == 400.0


def test_wall_and_base_apply_only_with_button(isolated):
    """Wall and base thickness behave like the other dimensions: nothing changes until "Applica modifiche"."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    at.number_input(key="base_t_in").set_value(5.0).run()
    at.number_input(key="wall_in").set_value(1.5).run()
    assert ("base_t" not in at.session_state or at.session_state["base_t"] is None) and not at.session_state["wall"]
    next(b for b in at.button if b.label == "Applica modifiche").click().run()
    assert not at.exception, _errors(at)
    assert at.session_state["base_t"] == 5.0 and at.session_state["wall"] == 1.5


def test_illumination_changes_the_feed(isolated):
    """Changing the edge taper in the wizard rebuilds the feed at once (designed for the new f/D)."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    fd_auto = at.session_state["fd_design"]
    next(r for r in at.radio if r.key == "ill_mode").set_value("taper").run()
    at.slider(key="ill_taper").set_value(16.0).run()
    assert not at.exception, _errors(at)
    fd16 = at.session_state["fd_design"]
    at.slider(key="ill_taper").set_value(8.0).run()
    fd8 = at.session_state["fd_design"]
    assert fd8 < fd_auto < fd16 or fd8 < fd16
    assert any("Progettato per f/D" in c.value for c in at.caption)


def test_lab_taper_slider_follows_and_drives_the_wizard(isolated):
    """The Laboratory has the same edge-taper slider as the wizard: moving it redesigns the feed at once."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    fd0 = at.session_state["fd_design"]
    at.slider(key="lab_ill_taper").set_value(16.0).run()
    assert not at.exception, _errors(at)
    assert at.session_state["ill_mode"] == "taper" and at.session_state["ill_taper"] == 16.0
    assert at.slider(key="ill_taper").value == 16.0 and at.session_state["fd_design"] != fd0
    at.slider(key="ill_taper").set_value(9.0).run()
    assert at.slider(key="lab_ill_taper").value == 9.0


def test_openems_invitation_after_some_changes(isolated):
    """Every 5 changes of the design the user is invited to validate it with openEMS."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    shown = []
    for m in ["Ottone argentato", "Ottone CuZn39Pb3"] * 3:
        at.selectbox(key="material_sel").select(m).run()
        shown += [t.value for t in at.toast]
    assert any("openEMS" in t for t in shown)


def test_measurements_tab_overlays_simulation(isolated):
    """Tab Misure vs simulazione: S11, pattern table and sun / cold sky Y laid over the simulation, saved in the
    project state."""
    import numpy as np
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    f = np.linspace(1.25, 1.35, 81)
    th = np.arange(-90, 91, 5)
    at.session_state["measurements"] = {"s11": {"source": "t", "name": "feed.s1p", "f_ghz": f.tolist(),
                                                "s11_db": np.minimum(-25 + 15 * ((f - 1.296) / 0.03) ** 2, -2).tolist()}}
    at.session_state["meas_pat_text"] = "\n".join(f"{t}; {-12 * (t / 50) ** 2:.1f}; {-12 * (t / 48) ** 2:.1f}" for t in th)
    at.session_state["meas_y_cold"] = 3.5
    at.session_state["meas_y_sun"] = 12.0
    at.session_state["meas_flux"] = 600.0
    at.run()
    assert not at.exception, _errors(at)
    summ = at.session_state["measurements"]["summary"]
    assert set(summ) == {"s11", "pattern", "noise"}
    assert {"E", "H", "amplitude_eff_meas"} <= set(summ["pattern"])
    assert summ["noise"]["t_ant_meas"] > 0 and summ["noise"]["eta_meas"] > 0
    assert at.session_state["measurements"]["noise"]["y_sun"] == 12.0


@pytest.mark.parametrize("lang", ["it", "en"])
def test_only_lsc_feeds_in_feed_list(isolated, monkeypatch, lang):
    """FeedLab LSCX, phase 1: W2IMU, VE4MA, Chaparral and KB2SA only (no horns, no 10-134 GHz feeds) before 3 cm."""
    monkeypatch.setenv("FEEDLAB_LANG", lang)
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    k = next(s for s in at.selectbox if s.label in ("Tipo di feed", "Feed type"))
    assert len(k.options) == 4, k.options
    assert [n for n in ("W2IMU", "VE4MA", "Chaparral", "KB2SA") if any(o.startswith(n) for o in k.options)] == \
        ["W2IMU", "VE4MA", "Chaparral", "KB2SA"], k.options
    assert not [o for o in k.options if re.search(r"\bhorn\b|tromba", o, re.I)], k.options
    assert not at.exception, _errors(at)


def _project_file(f, kind, dish, material, wall=None, over=None):
    from feedlab import geometry, project
    S = {"f_ghz": f, "dish": dish, "feed_kind": kind, "material": material, "overrides": {kind: dict(over or {})},
         "wall": wall, "fd_design": None}
    geo = geometry.build(kind, f, fD=dish.fD, wall=wall, **dict(over or {}))
    return project.to_json(project.build(S, geo, dish.fD)).encode()


def _open(at, monkeypatch, data):
    """Open a project file like the user (📂 Apri in FeedLab), with the public repository replaced by `data`."""
    from feedlab import public_projects
    monkeypatch.setattr(public_projects, "download", lambda path, *a, **k: data)
    monkeypatch.setattr(public_projects, "list_projects",
                        lambda *a, **k: [{"path": "projects/x.feedlab.json", "name": "x", "folder": ""}])
    at.button(key="pub_list_btn").click().run()
    at.button(key="pub_open").click().run()
    assert not at.exception, _errors(at)
    assert any("Progetto aperto" in s.value for s in at.success)


def test_second_project_does_not_keep_data_of_the_first(isolated, monkeypatch):
    """Opening a project after another one (or after working on a design) starts from a clean session: dish,
    dimensions, wall, base and fields come from the new file only, never from the design open before."""
    from feedlab import wizard
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, feed="w2imu")                           # typical dish of the band, 23 cm
    at.number_input(key="in_w2imu_C_phasing").set_value(400.0).run()
    at.number_input(key="wall_in").set_value(3.0).run()          # not a sheet default (2.5 mm, Ivan 5/12/2026)
    at.number_input(key="base_t_in").set_value(5.0).run()
    next(b for b in at.button if b.label == "Applica modifiche").click().run()
    assert at.session_state["wall"] == 3.0

    big = wizard.dish_from_prime(3200, 0.38)
    _open(at, monkeypatch, _project_file(2.32, "ve4ma", big, "Alluminio 6082/6061 T6"))
    ss = at.session_state
    assert ss["f_ghz"] == 2.32 and ss["feed_kind"] == "ve4ma" and ss["material"] == "Alluminio 6082/6061 T6"
    assert ss["dish"].D_mm == 3200 and abs(ss["dish"].fD - 0.38) < 1e-9     # not the dish left in the wizard
    assert not ss["wall"] and ("base_t" not in ss or ss["base_t"] is None) and ss["overrides"] == {"ve4ma": {}}
    assert ss["wall_in"] != 3.0 and "in_w2imu_C_phasing" not in ss

    # back to a W2IMU project: its own dimensions, not the 400 mm typed on the first design
    dish = at.session_state["dish"]
    _open(at, monkeypatch, _project_file(1.296, "w2imu", wizard.dish_from_prime(900, 0.6), "Ottone CuZn39Pb3", wall=1.2))
    ss = at.session_state
    assert ss["dish"].D_mm == 900 and ss["dish"] is not dish
    assert ss["wall"] == 1.2 and ss["overrides"] == {"w2imu": {}}
    assert at.number_input(key="in_w2imu_C_phasing").value != 400.0


def test_project_outputs_saved_to_output_folder(isolated, monkeypatch):
    """📦 Project outputs: «Genera» also writes the files in <output folder>/<file name>/ and shows the path."""
    out = isolated / "inst" / "output"
    monkeypatch.setenv("FEEDLAB_OUTPUT", str(out))
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    at.checkbox(key="out_full").uncheck().run()          # only the project file: fast
    assert at.checkbox(key="out_save").value is True
    next(b for b in at.button if b.label == "⚙️ Genera").click().run()
    assert not at.exception, _errors(at)
    saved = [p for p in out.rglob("*") if p.is_file()]
    assert [p.name for p in saved] == ["FeedLab_w2imu_1.296GHz.feedlab.json"]
    assert saved[0].parent == out / "FeedLab_w2imu_1.296GHz"
    assert any(str(saved[0].parent) in i.value and "1 file salvato in" in i.value for i in at.info)
    assert any(b.label == "📂 Apri la cartella" for b in at.button)
    # the saved project now appears in the list of «Open a project file» and opens from there
    at.run()
    assert at.selectbox(key="proj_recent").value == 0
    next(b for b in at.button if b.key == "proj_open_recent").click().run()
    assert not at.exception, _errors(at)
    assert any("Progetto aperto." in s.value for s in at.success)


def test_band_change_after_opening_a_project_redesigns_the_feed(isolated, monkeypatch):
    """A 23 cm project opened, then 6 cm chosen: the project's frequency is locked (Ivan 5/12/2026), so the change
    is refused and the project stays as it is; starting again from the procedure takes 6 cm, and the 23 cm
    dimensions never stay with the new frequency."""
    from feedlab import geometry, wizard
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at)
    over = {"C": 420.0}
    _open(at, monkeypatch, _project_file(1.296, "w2imu", wizard.dish_from_prime(3000, 0.6),
                                         "Alluminio 6082/6061 T6", wall=3.0, over=over))
    assert at.session_state["overrides"] == {"w2imu": over}
    assert any("Quote dal progetto aperto" in i.value and "1.296 GHz" in i.value for i in at.info)
    b = at.selectbox(key="band_sel")
    b.select(next(o for o in b.options if o.startswith("5760"))).run()
    assert not at.exception, _errors(at)
    ss = at.session_state
    assert ss["f_ghz"] == 1.296 and ss["overrides"] == {"w2imu": over}
    assert any("bloccata" in w.value and "5760" in w.value for w in at.warning)
    next(x for x in at.button if x.label.startswith("🧭 Ricomincia")).click().run()
    assert not at.exception, _errors(at)
    ss = at.session_state
    assert ss["f_ghz"] == 5.76 and ss["overrides"] == {} and not ss["wall"] and ss["feed_kind"] is None
    assert not any("Quote dal progetto aperto" in i.value for i in at.info)
    assert not any("bloccata" in w.value for w in at.warning)


def test_project_from_feedlab_out_of_band_is_refused(isolated, monkeypatch):
    """A FeedLab project above 3 cm (24 GHz and up) is not a FeedLab LSCX project: it is refused with a clear message."""
    from feedlab import wizard
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    from feedlab import public_projects
    data = _project_file(24.048, "w2imu", wizard.dish_from_prime(1200, 0.6), "Ottone CuZn39Pb3")
    monkeypatch.setattr(public_projects, "download", lambda path, *a, **k: data)
    monkeypatch.setattr(public_projects, "list_projects",
                        lambda *a, **k: [{"path": "projects/x.feedlab.json", "name": "x", "folder": ""}])
    at.button(key="pub_list_btn").click().run()
    at.button(key="pub_open").click().run()
    assert not at.exception, _errors(at)
    assert not any("Progetto aperto" in s.value for s in at.success)
    assert at.session_state["f_ghz"] != 24.048


def test_kb2sa_feed_rx_chain_and_measured_dish(isolated):
    """KB2SA ideas: the one-choke feed, struts and probe isolation in the coaxial tab (stored for the G/T), the dish
    measured by points, and the W2IMU Lab showing the struts and second-probe noise in Tsys."""
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, feed="kb2sa")
    assert not at.exception, _errors(at)
    assert any("non sa calcolare i choke" in w.value for w in at.warning)
    at.radio(key="coax_ports").set_value(2).run()
    at.number_input(key="rxc_iso_db").set_value(14.0).run()
    assert not at.exception, _errors(at)
    rc = at.session_state["rx_chain"]
    assert rc["iso_db"] == 14.0 and rc["struts_n"] == 4 and rc["strut_mat"] == "metal"
    assert any("Con 14 dB di isolamento" in w.value for w in at.warning)
    assert any("Ogni 0,1 dB tra la sonda" in i.value for i in at.info)
    at.radio(key="dish_known").set_value("Punti misurati").run()
    assert not at.exception, _errors(at)
    assert any("Focale" in s.value and "f/D" in s.value for s in at.success)
    next(s for s in at.selectbox if s.label == "Tipo di feed").select("w2imu").run()
    assert not at.exception, _errors(at)
    cap = " ".join(c.value for c in at.caption)
    assert "rumore della seconda sonda" in cap and "supporti del feed" in cap
    from feedlab import geometry
    geometry.COAX.update(connector="auto", ports=1)


@pytest.mark.parametrize("band", ["2320", "5760"])
def test_coax_custom_connector_fields_sketch_and_3d(isolated, band):
    """Ivan 5/12/2026: «Altra» flange with A-F fields (PTFE and pin too), the sketch, the datasheet uploader and the
    3D of the connector on the feed; switching N ↔ SMA starts from the typical values of the new connector."""
    from feedlab import geometry
    at = AppTest.from_file(str(ROOT / "feedlab_main.py"), default_timeout=600)
    at.run()
    _start(at, band)
    at.radio(key="coax_flange").set_value("custom").run()
    assert not at.exception, _errors(at)
    con = "SMA" if band == "5760" else "N"
    assert at.number_input(key="coax_cu_ptfe_diam").value == (4.1 if con == "SMA" else 7.0)
    at.number_input(key="coax_cu_pin_diam").set_value(2.5 if con == "N" else 0.9).run()
    at.selectbox(key="coax_cu_screw").set_value("M4").run()
    assert not at.exception, _errors(at)
    assert at.number_input(key="coax_cu_tap_drill").value == 3.3
    assert geometry.COAX["custom"]["pin_diam"] == (2.5 if con == "N" else 0.9)
    at.toggle(key="coax_3d_ex").set_value(True).run()
    at.radio(key="coax_fix").set_value("nut").run()
    assert not at.exception, _errors(at)
    assert geometry.COAX["fix"] == "nut"
    at.radio(key="coax_seat").set_value("saddle").run()
    assert not at.exception, _errors(at) and geometry.COAX["seat"] == "saddle"
    next(b for b in at.button if b.key == "coax_saddle_gen").click().run()
    assert not at.exception, _errors(at)
    assert at.session_state["coax_saddle_step"][:20].startswith(b"ISO-10303")
    at.checkbox(key="out_full").uncheck()
    at.checkbox(key="out_cad").check().run()
    next(b for b in at.button if b.label == "⚙️ Genera").click().run()
    assert not at.exception, _errors(at)
    assert any(n.endswith("_adattatore_sella.stp") for n in at.session_state["outputs"])
    at.radio(key="coax_seat").set_value("flat").run()
    assert not at.exception, _errors(at)
    other = "N" if con == "SMA" else "SMA"
    at.radio(key="coax_con").set_value(other).run()
    at.radio(key="coax_flange").set_value("custom").run()
    assert not at.exception, _errors(at)
    assert at.number_input(key="coax_cu_ptfe_diam").value == (4.1 if other == "SMA" else 7.0)
    geometry.COAX.update(connector="auto", ports=1, flange=None, custom=None, fix="tap", seat="shim")
