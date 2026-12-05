"""Project file (.json) and project outputs (PDF, CSV, ZIP)."""
import io
import json
import zipfile

import pytest

from feedlab import geometry, project, report, wizard


@pytest.fixture
def proj_state(tmp_path, monkeypatch):
    monkeypatch.setenv("FEEDLAB_CONFIG", str(tmp_path / "cfg"))
    monkeypatch.setenv("FEEDLAB_HOME", str(tmp_path / "home"))
    dish = wizard.dish_from_prime(3000, 0.4)
    dish.surface, dish.mesh_mm, dish.wire_mm, dish.rms_mm = "mesh", 12.7, 1.0, 3.0
    S = {"f_ghz": 1.296, "dish": dish, "feed_kind": "ve4ma", "material": "Ottone CuZn39Pb3", "overrides": {},
         "fd_design": None, "coax_con": "N", "coax_ports": 2}
    geometry.COAX.update(connector="N", ports=2)
    geo = geometry.build("ve4ma", 1.296, fD=dish.fD)
    geometry.COAX.update(connector="auto", ports=1)
    return S, geo, project.build(S, geo, dish.fD)


def test_project_has_inputs_and_results(proj_state):
    S, geo, p = proj_state
    assert p["format"] == project.FORMAT and p["inputs"]["feed_kind"] == "ve4ma"
    r = p["results"]
    assert 25 < r["gain_dbi"] < 35 and 0.4 < r["eta"] < 0.9
    assert "s11_sweep" not in p                                # VE4MA: no fast S11 model (openEMS only)
    d = p["inputs"]["dish"]
    assert d["surface"] == "mesh" and d["mesh_mm"] == 12.7 and d["wire_mm"] == 1.0 and d["rms_mm"] == 3.0
    assert p["inputs"]["coax_con"] == "N" and p["inputs"]["coax_ports"] == 2
    js = project.to_json(p)
    assert project.load(js)["results"]["gain_dbi"] == r["gain_dbi"]
    with pytest.raises(ValueError):
        project.load(json.dumps({"format": "altro"}))


def test_project_apply_restores_the_design(proj_state):
    S, geo, p = proj_state
    T = {}
    project.apply(T, project.load(project.to_json(p)))
    assert T["dish"].D_mm == S["dish"].D_mm and T["feed_kind"] == "ve4ma" and T["material"] == S["material"]
    assert T["dish"].surface == "mesh" and T["dish"].mesh_mm == 12.7 and T["dish"].rms_mm == 3.0
    assert T["overrides"] == {"ve4ma": {}} and T["coax_con"] == "N" and T["coax_ports"] == 2


@pytest.mark.parametrize("kind", ["conical", "skobelev", "iz0jny", "axial_corrugated"])
def test_project_with_feed_not_in_lsc_is_refused_clearly(proj_state, kind):
    """A project saved with a feed that FeedLab LSCX does not offer: clear message, open design left untouched."""
    from feedlab import i18n
    S, geo, p = proj_state
    old = json.loads(project.to_json(p))
    old["inputs"]["feed_kind"] = kind
    T = {"feed_kind": "ve4ma", "f_ghz": 1.296}
    with pytest.raises(project.RetiredFeedError) as e:
        project.apply(T, project.load(json.dumps(old)))
    assert T == {"feed_kind": "ve4ma", "f_ghz": 1.296}
    assert "non è nella lista dei feed di FeedLab LSCX" in e.value.message("it")
    en = e.value.message("en")
    assert "not in the FeedLab LSCX feed list" in en and i18n.tr(geometry.RETIRED_FEED_TYPES[kind], "en") in en


@pytest.mark.parametrize("f", [24.048, 0.432, 11.0])
def test_project_out_of_band_is_refused_clearly(proj_state, f):
    """A FeedLab (10-134 GHz) project, or any frequency outside 1.2-6 GHz, is refused before touching the session."""
    S, geo, p = proj_state
    old = json.loads(project.to_json(p))
    old["inputs"]["f_ghz"] = f
    T = {"feed_kind": "ve4ma", "f_ghz": 1.296}
    with pytest.raises(project.OutOfBandError) as e:
        project.apply(T, project.load(json.dumps(old)))
    assert T == {"feed_kind": "ve4ma", "f_ghz": 1.296}
    assert "fuori dalle bande di FeedLab LSCX" in e.value.message("it")
    assert "outside the FeedLab LSCX bands" in e.value.message("en")


def test_all_outputs_are_valid_pdfs(proj_state, tmp_path):
    from pypdf import PdfReader
    S, geo, p = proj_state
    docs = {"sims": report.sims_pdf(p), "dish": report.dish_pdf(p), "data": report.data_pdf(p),
            "openems": report.openems_pdf(p), "feed": report.feed_pdf(p, geo, tmp_path),
            "full": report.full_pdf(p, S, geo, tmp_path)}
    pages = {k: len(PdfReader(io.BytesIO(v)).pages) for k, v in docs.items()}
    assert all(n >= 1 for n in pages.values())
    assert pages["feed"] >= 2                                     # section + drilling of the connector holes
    assert pages["full"] >= pages["sims"] + pages["dish"] + pages["feed"] + pages["data"]
    csv = report.data_csv(p)
    assert "horn_diam" in csv and "gain_dbi" in csv
    z = zipfile.ZipFile(io.BytesIO(report.zip_all({"a.pdf": docs["sims"], "b.json": project.to_json(p)})))
    assert sorted(z.namelist()) == ["a.pdf", "b.json"]


def test_autosave_keeps_the_open_design(proj_state):
    S, geo, p = proj_state
    project.save_auto(p)
    assert project.load_auto()["inputs"]["feed_kind"] == "ve4ma"


def test_project_apply_starts_from_a_clean_session(proj_state):
    """Opening a project after another one: nothing of the previous design survives (inputs missing or empty in
    the new file, dimension fields, laboratory widgets, cached drawings)."""
    S, geo, p = proj_state
    T = {"wall": 1.5, "base_t": 5.0, "fd_design": 0.33, "lab_scenario": {"elev_deg": 5.0},
         "overrides": {"chaparral": {"horn_diam": 40.0}}, "in_ve4ma_length": 3.0, "wall_in": 1.5, "base_t_in": 5.0,
         "lab_ve4ma_horn_diam": 21.0, "pdf": b"old", "lang": "it"}
    project.apply(T, project.load(project.to_json(p)))
    assert T["wall"] is None and "base_t" not in T and "fd_design" not in T and "lab_scenario" not in T
    assert T["overrides"] == {"ve4ma": {}}
    for k in ("in_ve4ma_length", "wall_in", "base_t_in", "lab_ve4ma_horn_diam", "pdf"):
        assert k not in T, k
    assert T["lang"] == "it"                                   # app settings are kept


def test_project_apply_puts_the_scenario_back_in_its_widgets(proj_state):
    S, geo, p = proj_state
    p = project.load(project.to_json(p))
    p["inputs"]["lab_scenario"] = {"elev_deg": 12.0, "nf_db": 0.6, "line_loss_db": 0.2, "rms_mm": 0.3, "zenith_db": 0.2}
    T = {}
    project.apply(T, p)
    assert T["lab_sc_elev"] == 12 and T["lab_sc_nf"] == 0.6
