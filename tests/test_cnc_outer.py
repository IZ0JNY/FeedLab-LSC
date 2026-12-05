"""Optional CNC options for the outside of every feed of revolution: simplified outer profile and outer
fillets. The inner (RF) surface never changes and the wall never gets thinner than 60% of its thickness."""
import numpy as np
import pytest

from feedlab import geometry
from feedlab.geometry import _seg_dist

KINDS = [k for k in geometry.FEED_TYPES if k not in geometry.RECT_KINDS and k not in geometry.CORRUGATED_KINDS]


def _build(kind, mode="wall", fillet=0.0):
    geometry.MOUNT.update({"wg": "WR-90", "system": "metric", "pol": "V"})
    geometry.OUTER_PROFILE.update(mode=mode, fillet=fillet)
    try:
        return geometry.build(kind, 10.368, fD=0.65, wall=1.5)
    finally:
        geometry.OUTER_PROFILE.update(mode="wall", fillet=0.0)
        geometry.MOUNT.update({"wg": None})


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("mode", ["wall", "cone1", "hull"])
@pytest.mark.parametrize("fillet", [0.0, 1.0, 5.0])
def test_inside_unchanged_and_wall_kept(kind, mode, fillet):
    g0, g1 = _build(kind), _build(kind, mode, fillet)
    n = len(g0.profile)
    inner0 = [tuple(p) for p in g0.polygons[0][:n - 1]]
    assert [tuple(p) for p in g1.polygons[0][:n - 1]] == inner0
    assert tuple(g1.polygons[0][n - 1]) == tuple(g0.polygons[0][n - 1])        # inner aperture edge stays sharp
    inner = [tuple(p) for p in g1.polygons[0][:n]]
    ft = g1.params["flange_thickness"]
    t = g1.params["wall"]
    outer = [tuple(p) for p in g1.polygons[0][n:] if p[1] > ft + 1e-6]
    d = min(_seg_dist(p, a, b) for p in outer for a, b in zip(inner[:-1], inner[1:]))
    assert d >= 0.6 * t - 1e-6


@pytest.mark.parametrize("kind", KINDS)
def test_fillet_rounds_the_outside(kind):
    g0, g1 = _build(kind), _build(kind, fillet=1.0)
    assert len(g1.polygons[0]) > len(g0.polygons[0])                          # arcs added
    assert g1.params["outer_fillet_R"] == 1.0
    assert any("raccordati R 1" in n for n in g1.notes)
    assert "outer_fillet_R" not in g0.params


def test_options_are_optional_by_default():
    assert geometry.OUTER_PROFILE == {"mode": "wall", "fillet": 0.0}
    g = geometry.build("w2imu", 10.368, fD=0.65)
    assert "outer_profile" not in g.params and "outer_fillet_R" not in g.params


def test_corrugated_unchanged_with_feed_side_screws():
    """Screws from the feed side: their heads sit above the base, around the input tube: the body stays as it is."""
    g0, g1 = _build("axial_corrugated"), _build("axial_corrugated", "hull", 2.0)
    assert [p.tolist() for p in g0.polygons] == [p.tolist() for p in g1.polygons]


@pytest.mark.parametrize("f, wg", [(10.368, "WR-90"), (24.048, "WR-42"), (122.25, "WR-8")])
def test_corrugated_body_options(f, wg):
    """Axial Corrugated (Ivan, 2026-12-04): option 1 = solid body as wide as the base, option 2 = cone from the base
    to the corrugated disc; the corrugated head and the bore never change; valid 3D solids."""
    from feedlab import mounting
    d = mounting.defaults("plate_screwed" if f < 30 else "round_guide_side", wg, f, "metric")
    d.pop("holes")
    out = {}
    for mode in ("wall", "cone1", "hull"):
        geometry.MOUNT.clear(); geometry.MOUNT.update({"wg": wg, "system": "metric", "pol": "V", **d})
        geometry.OUTER_PROFILE.update(mode=mode)
        try:
            out[mode] = geometry.build("axial_corrugated", f, fD=0.65)
        finally:
            geometry.OUTER_PROFILE.update(mode="wall")
            geometry.MOUNT.clear(); geometry.MOUNT.update({"wg": None})
    w, c1, h = out["wall"], out["cone1"], out["hull"]
    assert c1.polygons[1].tolist() == w.polygons[1].tolist() == h.polygons[1].tolist()
    assert not geometry.same_part(c1, w)
    assert c1.params.get("base_merged")
    rb = c1.params["flange_diam"] / 2
    assert max(r for r, z in c1.polygons[0]) == pytest.approx(rb)


@pytest.mark.parametrize("kind", ["open_circular", "ve4ma", "chaparral"])
def test_options_that_change_nothing_are_the_same_part(kind):
    """Coffee-can, VE4MA, Chaparral: options 1 and 2 give the same part as the constant wall, so the app hides them
    (Ivan, 2026-12-04: «3 options all 3 identical»)."""
    g0, g1, g2 = _build(kind), _build(kind, "cone1"), _build(kind, "hull")
    assert geometry.same_part(g0, g1) and geometry.same_part(g0, g2)


def test_base_thickness_ignored_when_merged_into_the_cylinder():
    """Option 1 down to the bottom: the base is the bottom of the cylinder, a typed thickness is not used."""
    from feedlab import mounting
    d = mounting.defaults("plate_screwed", "WR-42", 24.048, "metric"); d.pop("holes")
    geometry.MOUNT.clear(); geometry.MOUNT.update({"wg": "WR-42", "system": "metric", "pol": "V", **d})
    geometry.OUTER_PROFILE.update(mode="cone1"); geometry.BASE.update(shape="square", wg="WR-42", thickness=5.0)
    try:
        g = geometry.build("w2imu", 24.048, fD=0.65, wall=2.0)
    finally:
        geometry.OUTER_PROFILE.update(mode="wall"); geometry.BASE.update(shape="round", wg=None, thickness=None)
        geometry.MOUNT.clear(); geometry.MOUNT.update({"wg": None})
    assert g.params.get("base_merged") and g.params.get("base_t_ignored") == 5.0


@pytest.mark.parametrize("kind", ["w2imu", "pickett_potter", "iz0jny", "ve4ma"])
def test_filleted_3d_model_is_valid(kind):
    """The rounded outside goes into the 3D model / STEP: a valid solid, slightly different volume."""
    pytest.importorskip("cadquery")
    from feedlab import cad
    s0, s1 = cad.solid(_build(kind)).val(), cad.solid(_build(kind, "hull", 1.0)).val()
    assert s1.isValid()
    assert abs(s1.Volume() - s0.Volume()) > 1e-3


def test_options_differ_on_one_cone_feeds():
    """W2IMU has one cone: option 1 (solid cylinder) and option 2 (tapered, no recesses) used to be the same
    outline (Ivan, 2026-12-04: «option 1 or 2 changes nothing»)."""
    for kind in ("w2imu", "w2imu_oe2igl", "skobelev", "pickett_potter"):
        g1, g2 = _build(kind, "cone1"), _build(kind, "hull")
        assert g1.polygons[0].tolist() != g2.polygons[0].tolist()
        n = len(g1.profile)
        # one cylinder up to the aperture (above the neck left for the heads of the feed-side screws)
        rs = {round(r, 6) for r, z in g1.polygons[0][n:] if z > 10.0}
        assert len(rs) == 1


def test_solid_cylinder_like_iz0jny_w2imu_24ghz():
    """IZ0JNY's 24 GHz W2IMU: one Ø cylinder, base = its bottom, square plate as wide, 4 M2.5 from below in blind
    holes 12 mm deep at radius 9 on the axes."""
    pytest.importorskip("cadquery")
    from feedlab import cad
    geometry.BASE.update({"shape": "square", "wg": "WR-42", "thickness": 3.0})
    geometry.MOUNT.update({"wg": "WR-42", "system": "metric", "pol": "V", "plate_screw": "M2.5", "plate_t": 3.59,
                           "base_holes": "none", "plate_tap": True})
    try:
        geometry.OUTER_PROFILE.update(mode="cone1")
        g = geometry.build("w2imu_oe2igl", 24.048, opening_deg=79.6, wall=3.0)
        geometry.OUTER_PROFILE.update(mode="hull")
        g2 = geometry.build("w2imu_oe2igl", 24.048, opening_deg=79.6, wall=3.0)
    finally:
        geometry.OUTER_PROFILE.update(mode="wall", fillet=0.0)
        geometry.MOUNT.clear()
        geometry.MOUNT.update({"wg": None, "system": "metric", "pol": "V", "plate_screw": None, "plate_t": None})
        geometry.BASE.update({"shape": "round", "wg": None, "thickness": None})
    assert "base_square" not in g.params and g.params["flange_diam"] == pytest.approx(2 * g.outer_radius)
    holes = [h for h in g.mount.feed_holes if h.kind == "tap"]
    assert len(holes) == 4 and all(h.depth == pytest.approx(12.0) for h in holes)
    assert sorted(round(abs(h.x) + abs(h.y), 3) for h in holes) == [9.0] * 4
    assert g.params["solid_hole_depth"] == pytest.approx(12.0)
    # option 2 keeps the square base; its plate-screw holes go through the 3 mm base (thread = the base)
    assert g2.params["base_square"] == pytest.approx(22.41)
    assert g2.mount.tap_depth == pytest.approx(3.0)
    s = cad.solid(g).val()
    assert s.isValid()


@pytest.mark.parametrize("kind", ["open_circular", "ve4ma", "chaparral"])
def test_tube_on_a_wider_base_gets_body_options(kind):
    """Coffee-can, VE4MA, Chaparral: the outside is one tube on a wider base; option 1 = body as wide as the base,
    option 2 = cone from the base rim to the choke / mouth rim (Ivan, 2026-12-04: «non vedo opzioni coffee can»)."""
    gs = {}
    try:
        for m in ("wall", "cone1", "hull"):
            geometry.OUTER_PROFILE.update(mode=m, fillet=0.0)
            gs[m] = geometry.build(kind, 24.048, fD=0.7)
    finally:
        geometry.OUTER_PROFILE.update(mode="wall", fillet=0.0)
    assert not geometry.same_part(gs["wall"], gs["cone1"])
    assert not geometry.same_part(gs["wall"], gs["hull"])
    assert not geometry.same_part(gs["cone1"], gs["hull"])
    assert gs["cone1"].params.get("outer_body") == "base" and gs["cone1"].params.get("base_merged")
    fl_r = gs["wall"].params["flange_diam"] / 2
    assert max(r for r, _ in gs["cone1"].polygons[0]) == pytest.approx(fl_r)
    # the inside is untouched
    n = len(gs["wall"].profile)
    for m in ("cone1", "hull"):
        assert np.allclose(gs[m].polygons[0][:n], gs["wall"].polygons[0][:n])
