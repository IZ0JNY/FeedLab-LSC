"""STEP model -> openEMS (openems_step): a small feed + dish drawn with CadQuery, exported as STEP and read back."""
import json

import numpy as np
import pytest

cq = pytest.importorskip("cadquery")
pytest.importorskip("shapely")

from feedlab import openems_step  # noqa: E402


def _model(path):
    """Square guide closed at the back (+z), coax port along +x, flare to round, paraboloid D 600 f 210 below."""
    guide = (cq.Workplane("XY").rect(54, 54).extrude(150).faces("<Z").shell(-2)       # open towards -z, back at +z
             .translate((0, 0, 0)))
    pin = cq.Workplane("YZ").circle(1.5).extrude(40).translate((10, 0, 120))           # probe + pin, x 10..50
    tube = cq.Workplane("YZ").circle(5.0).circle(3.5).extrude(23).translate((27, 0, 120))   # outer x 27..50
    outer = cq.Workplane("XY").rect(54, 54).workplane(offset=-30).circle(37).loft()
    inner = cq.Workplane("XY").workplane(offset=0.01).rect(50, 50).workplane(offset=-30.02).circle(35).loft()
    flare = outer.cut(inner)
    F, R = 210.0, 300.0
    r = np.linspace(0, R, 40)
    zv = -400.0
    prof = [(float(x), zv + float(x) ** 2 / (4 * F)) for x in r]
    back = [(float(x), z - 2.0) for x, z in prof[::-1]]
    dish = (cq.Workplane("XZ").moveTo(*prof[0]).spline(prof[1:], includeCurrent=True).lineTo(*back[0])
            .spline(back[1:], includeCurrent=True).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    asm = cq.Assembly()
    for n, s in (("Guide", guide), ("Pin", pin), ("Outer", tube), ("Flare", flare), ("Dish", dish)):
        asm.add(s, name=n)
    asm.save(str(path), "STEP")
    return path


def test_import_small_model(tmp_path):
    p = _model(tmp_path / "small.step")
    G = openems_step.import_step(p, 5.76, cells_per_lambda=30, air_cells_per_lambda=10, slab_mm=3.0)
    rep = [b for _, b in G["report"]]
    assert any("rod" in b for b in rep) and any("tube" in b for b in rep)
    assert len(G["ports"]) == 1 and G["ports"][0]["axis"] == 0
    assert abs(G["ports"][0]["r_pin"] - 1.5) < 0.01 and abs(G["ports"][0]["r_in"] - 3.5) < 0.01
    # dish below the feed, opening to +z -> the model is turned 180° about y, focus in front of the feed
    assert G["params"]["rotated_180_y"]
    assert G["dish"]["D"] == pytest.approx(600, abs=1) and G["dish"]["f"] == pytest.approx(210, abs=0.5)
    assert G["dish"]["z_focus"] == pytest.approx(400 - 210, abs=0.5)
    s = openems_step.make_script(G, tmp_path / "run", openems_step.default_config(G, cells_per_lambda=30))
    compile(s.read_text(), str(s), "exec")
    cfg = json.loads((tmp_path / "run" / "feed.json").read_text())["config"]
    assert cfg["dish"]["D"] == G["dish"]["D"] and cfg["septum"]
    z = openems_step.scripts_zip(G, openems_step.default_config(G, cells_per_lambda=30))
    assert z[:2] == b"PK"
