"""Coaxial input (Ivan, 5/12/2026): the connector dimensions read from its datasheet or drawing (PDF text, OCR),
the dimensioned sketch A-F for N and SMA, the user's PTFE and pin in the design, and the 3D view of the connector
mounted on the feed."""
import io

import pytest

from feedlab import coax3d, coax_drawing, datasheet as ds, geometry, probe

TELE_N = "N straight jack, 4-hole flange\nDimensions in mm\n25,4\n18,25\n4x Ø3,3\nØ 7\nM3\nØ15,8 5/8-24UNEF"
PASTERNACK_SMA = ("SMA Female 4 Hole Flange\nDIMENSIONS: INCHES [MM]\n.500 [12.70] SQ\n.340 [8.64]\n"
                  "4X Ø.102 [2.59] THRU\nØ.161 [4.09] PTFE\nØ.050 [1.27] CONTACT\n1/4-36 UNS-2A")
LABELLED_N = "25-371-2-B3 N female 4 hole flange\nFlange 17.5 x 17.5\nhole spacing 12.7\n4 x Ø 3.2\nPTFE Ø 6.5"


def _v(found):
    return {k: f.value for k, f in found.items()}


def test_metric_drawing_numbers_only():
    f = ds.extract(TELE_N, "N")
    assert _v(f) == {"flange": 25.4, "spacing": 18.25, "fix_hole": 3.3, "ptfe_diam": 7.0, "screw": "M3"}
    assert not f["flange"].sure and f["fix_hole"].sure and f["screw"].sure       # pair from the geometry: to check
    assert ds.check(f) == []


def test_inch_mm_drawing_keeps_the_mm():
    f = _v(ds.extract(PASTERNACK_SMA, "SMA"))
    assert f["flange"] == 12.7 and f["spacing"] == 8.64 and f["fix_hole"] == 2.59
    assert f["ptfe_diam"] == 4.09 and f["pin_diam"] == 1.27


def test_inch_only_drawing_is_converted():
    f = _v(ds.extract("SMA flange jack DIMENSIONS ARE IN INCHES\n.500 SQ\n.340 TYP\nØ.102 4 PL\nPin Ø.036", "SMA"))
    assert f["flange"] == pytest.approx(12.7) and f["spacing"] == pytest.approx(8.636)
    assert f["fix_hole"] == pytest.approx(2.591) and f["pin_diam"] == pytest.approx(0.914)


def test_words_next_to_the_numbers():
    f = ds.extract(LABELLED_N, "N")
    assert _v(f) == {"flange": 17.5, "spacing": 12.7, "fix_hole": 3.2, "ptfe_diam": 6.5, "screw": "M3"}
    assert all(f[k].sure for k in ("flange", "spacing", "fix_hole", "ptfe_diam"))


def test_nothing_is_invented():
    assert ds.extract("Telegärtner J01021A0202 N jack, see drawing", "N") == {}


def test_ocr_reads_diameter_as_zero():
    assert ds._ocr_fix("4x 03,3  07,0 PTFE 0,5") == "4x Ø3,3  Ø7,0 PTFE 0,5"


def _pdf(lines, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.axis("off")
    for k, t in enumerate(lines):
        ax.text(0.05 + 0.5 * (k % 2), 0.85 - 0.25 * (k // 2), t, fontsize=18)
    fig.savefig(path)
    plt.close(fig)
    return path.read_bytes()


def test_pdf_text_layer(tmp_path):
    data = _pdf(["Flange 17.5", "hole spacing 12.7", "4 x Ø 3.2", "PTFE Ø 6.5", "M3"], tmp_path / "d.pdf")
    found, method, _ = ds.read(data, "d.pdf", "N")
    assert method == "pdf" and _v(found)["flange"] == 17.5 and _v(found)["fix_hole"] == 3.2


@pytest.mark.skipif(not ds.ocr_available(), reason="RapidOCR not installed")
def test_picture_with_ocr(tmp_path):
    data = _pdf(["25,4 SQ", "18,25", "4x Ø3,3", "Ø7,0 PTFE", "M3", "Ø3,04"], tmp_path / "d.png")
    found, method, _ = ds.read(data, "d.png", "N")
    f = _v(found)
    assert method == "ocr" and f["flange"] == 25.4 and f["spacing"] == 18.25 and f["fix_hole"] == 3.3
    assert f["ptfe_diam"] == 7.0 and f["screw"] == "M3"


def test_custom_ptfe_and_pin_go_into_the_design():
    cu = {"flange": 20.0, "spacing": 14.0, "fix_hole": 3.0, "tap_drill": 2.5, "screw": "M3", "ptfe_diam": 6.0,
          "pin_diam": 2.0}
    lau = probe.design(2.32, 98.0, "N", flange=probe.CUSTOM, custom=cu)
    assert (lau.con.ptfe_diam, lau.con.pin_diam, lau.con.spacing) == (6.0, 2.0, 14.0)
    assert probe.holes(lau)[0]["centre_diam"] == 6.0
    bad = probe.design(2.32, 98.0, "N", flange=probe.CUSTOM, custom={**cu, "pin_diam": 6.5})
    assert any("pin più grosso" in w for w in bad.warnings)
    assert probe.design(2.32, 98.0, "N").con.ptfe_diam == 7.0                  # listed flange: the standard N


@pytest.mark.parametrize("con", ["N", "SMA"])
def test_sketch_and_3d(con):
    png = coax_drawing.png(con, probe.CONNECTORS[con])
    assert png[:4] == b"\x89PNG" and len(png) > 20000
    geometry.COAX.update(connector=con, ports=2, flange=None, custom=None)
    try:
        g = geometry.build("w2imu", 2.32 if con == "N" else 5.76, fD=0.4)
    finally:
        geometry.COAX.update(connector="auto", ports=1)
    for ex, nuts in ((0.0, False), (20.0, True)):
        fig = coax3d.figure(g.coax, g.coax_holes, 0.0, None, ex, nuts)
        names = {t.name for t in fig.data}
        assert {"Flangia del connettore", "Sonda (tondino saldato al pin)", "Piastra di fondo (backshort)"} <= names
        assert ("Dadi (all'interno della guida)" in names) == nuts
        rod = next(t for t in fig.data if t.name.startswith("Sonda"))
        assert min(rod.x) == pytest.approx(g.coax.guide_diam / 2 - g.coax.probe_len + ex, abs=0.01)


@pytest.mark.parametrize("con,variant", [("N", "25.4"), ("N", "17.5"), ("SMA", "12.7")])
def test_listed_flanges_have_the_right_screw(con, variant):
    """Ivan 5/12/2026 «fai i fori con le viti giuste?»: the screw passes the flange holes and the tap drill is the
    one of that screw, for every connector listed."""
    fl = probe.FLANGES[con][variant]
    assert probe.screw_check(fl) == []
    assert fl.tap_drill == probe.SCREW_DRILLS[fl.screw][1]


def test_wrong_screw_and_drill_are_flagged():
    w = probe.screw_check(probe.Flange(12.7, 8.64, 2.59, 1.2, "M2.5"), wall=1.0)
    assert any("non passa" in x and "usa M2" in x for x in w)
    assert any("preforo" in x for x in w) and any("filetti" in x for x in w)


@pytest.mark.parametrize("fix", ["tap", "nut"])
def test_fixing_holes_threaded_or_through(fix):
    """Threaded: tap drill of the screw; through: clearance hole of the screw. Same Ø in the holes used by the
    STEP/STL (cad.coax_holes) and the PDF drawing."""
    lau = probe.design(2.32, 98.0, "N", fix=fix)
    h = probe.holes(lau)[0]
    assert h["fix_mode"] == fix and h["screw"] == "M3"
    assert h["drill"] == (2.5 if fix == "tap" else 3.4)
    geometry.COAX.update(connector="N", ports=1, flange=None, custom=None, fix=fix)
    try:
        g = geometry.build("w2imu", 2.32, fD=0.4)
    finally:
        geometry.COAX.update(connector="auto", ports=1, fix="tap")
    assert g.coax_holes[0]["drill"] == h["drill"]
    from feedlab import drawing
    lines = drawing._fix_lines(lambda s: s, g.coax.con, g.coax_holes[0])
    assert ("preforo Ø 2.50" in lines[0]) == (fix == "tap") and ("Ø 3.4 mm, vite M3" in lines[0]) == (fix == "nut")


def _build(seat, wall=None, fix="tap"):
    geometry.COAX.update(connector="N", ports=1, flange=None, custom=None, fix=fix, seat=seat)
    try:
        return geometry.build("w2imu", 2.32, fD=0.4, **({"wall": wall} if wall else {}))
    finally:
        geometry.COAX.update(connector="auto", ports=1, fix="tap", seat="shim")


def test_seat_saddle_and_flat_numbers():
    """Ivan 5/12/2026: flat flange on the round tube. Saddle: 1.5 mm at the centre, + the sagitta at the edges,
    longer screws; spot face: wall left = wall − sagitta, flagged when below 1 mm or cut through."""
    for wall, ok in ((1.5, False), (2.5, False), (3.0, True)):
        lau = probe.design(2.32, 98.2, "N", wall=wall, seat="flat")
        si = probe.seat_info(lau)
        assert si["wall_left"] == pytest.approx(wall - si["gap"])
        assert (not any("zona spianata" in w for w in lau.warnings)) == ok
    sh, sa = (probe.seat_info(probe.design(2.32, 98.2, "N", wall=2.5, seat=s, fix="nut")) for s in ("shim", "saddle"))
    assert sa["saddle_centre"] == 1.5 and sa["saddle_edge"] == pytest.approx(1.5 + sa["gap"])
    assert sa["flange_x"] == pytest.approx(sa["R_out"] + 1.5) and sa["screw_need"] == pytest.approx(sh["screw_need"] + 1.5)
    assert sa["screw_len"] >= sa["screw_need"] and sa["probe_extra"] == 1.5


def test_seat_in_3d_step_and_pdf():
    from feedlab import cad, drawing
    g = _build("saddle", fix="nut")
    s = cad.saddle_solid(g).val()
    assert s.isValid() and s.BoundingBox().xlen == pytest.approx(25.4, abs=0.01)
    names = {t.name for t in coax3d.figure(g.coax, g.coax_holes).data}
    assert "Adattatore a sella" in names
    assert "Adattatore a sella" in drawing._seat_lines(lambda x: x, g.coax)[0]
    flat, shim = _build("flat", wall=3.0), _build("shim", wall=3.0)
    v_flat, v_shim = cad.solid(flat).val().Volume(), cad.solid(shim).val().Volume()
    assert v_flat < v_shim - 50                                          # the spot face takes material away
    tube = next(t for t in coax3d.figure(flat.coax, flat.coax_holes).data if t.name.startswith("Guida"))
    import numpy as np
    x, y, z = np.asarray(tube.x), np.asarray(tube.y), np.asarray(tube.z)
    hz, hf = flat.coax_holes[0]["z"], flat.coax.con.flange / 2 - 1
    win = (np.abs(z - hz) < hf) & (np.abs(y) < hf) & (x > flat.coax.guide_diam / 2 + 0.1)
    assert win.sum() > 20 and np.allclose(x[win], probe.seat_info(flat.coax)["flange_x"])   # flat outer surface
    assert "Zona spianata" in drawing._seat_lines(lambda x: x, flat.coax)[0]


def test_saddle_alone_3d():
    g = _build("saddle", fix="nut")
    fig = coax3d.saddle_figure(g)
    assert len(fig.data) == 2 and len(fig.data[0].i) > 100 and fig.data[1].opacity < 1   # saddle + piece of tube
    texts = [a.text for a in fig.layout.scene.annotations]
    assert "1.5 mm" in texts and "Ø 7.0" in texts and "4 × Ø 3.4" in texts and any(t.startswith("R ") for t in texts)
