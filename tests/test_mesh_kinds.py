"""Kinds of dish mesh (Ivan, 5/12/2026): equivalent square grid for Otoshi's formula and the 3D sketch."""
import math

import pytest

from feedlab import mesh3d, reflector
from feedlab.wizard import Dish


def test_square_is_unchanged():
    assert reflector.mesh_equivalent("square", 12.7, None, 1.0) == (12.7, 1.0)


def test_equivalents_on_the_safe_side():
    lam = 231.3
    sq = reflector.mesh_leakage(12.7, 1.0, lam)
    g, d = reflector.mesh_equivalent("hex", 12.7, None, 1.0)       # wider than the square of the same width
    assert g == pytest.approx(12.7 * 2 / math.sqrt(3)) and reflector.mesh_leakage(g, d, lam) > sq
    g, d = reflector.mesh_equivalent("expanded", 12.7 * math.sqrt(2), 12.7 * math.sqrt(2), 2.0)
    assert g == pytest.approx(12.7) and d == 1.0                   # a square grid turned by 45°
    g, d = reflector.mesh_equivalent("perforated", 8.0, 5.0)
    assert (g, d) == (8.0, 1.5)
    with pytest.raises(ValueError):
        reflector.mesh_equivalent("perforated", 5.0, 6.0)


@pytest.mark.parametrize("kind,a", [("square", (12.7, None, 1.0)), ("hex", (13.0, None, 0.8)),
                                    ("expanded", (25.0, 12.0, 1.5)), ("perforated", (8.0, 5.0, None))])
def test_3d_has_quotes(kind, a):
    fig = mesh3d.figure(kind, *a)
    letters = {n.text.replace("<b>", "").replace("</b>", "") for n in fig.layout.scene.annotations}
    assert letters == {"A"} | ({"B"} if a[1] else set()) | ({"d"} if a[2] else set())
    assert fig.data[0].type == "mesh3d" and len(fig.data[0].i) > 100


def test_project_keeps_the_kind():
    from feedlab import project
    d = Dish("prime", 3000.0, 0.4, surface="mesh", mesh_mm=8.0, wire_mm=1.5, mesh_kind="perforated",
             mesh_dims={"A": 8.0, "B": 5.0})
    S = {}
    project.apply(S, {"inputs": {"f_ghz": 1.296, "feed_kind": "w2imu", "dish": {
        "kind": d.kind, "D_mm": d.D_mm, "fD": d.fD, "surface": d.surface, "mesh_mm": d.mesh_mm, "wire_mm": d.wire_mm,
        "mesh_kind": d.mesh_kind, "mesh_dims": d.mesh_dims}}})
    assert S["dish"].mesh_kind == "perforated" and S["dish"].mesh_dims == {"B": 5.0, "A": 8.0}
