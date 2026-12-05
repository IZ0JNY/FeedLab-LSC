"""«Ready for production» check of the feed + plate assembly (production.py)."""
import dataclasses

import pytest

from feedlab import geometry, mounting, plate, production as P


@pytest.fixture(autouse=True)
def _no_mount():
    yield
    geometry.MOUNT.clear()
    geometry.MOUNT.update(wg=None, system="metric", pol="V", plate_screw=None, plate_t=None)


def _build(kind, f, wg, scheme, system="metric", **over):
    d = mounting.defaults(scheme, wg, f, system)
    d.update(over)
    geometry.MOUNT.clear()
    g0 = geometry.build(kind, f, fD=0.7)
    plv = plate.design_plate(f, wg, 2 * g0.r_input, "V", None, True, holes=system, plate_screw=d["plate_screw"],
                             base_holes=d["base_holes"], thread=d["thread"], cbore=d["cbore"], pins=d["pins"],
                             plate_tap=d["plate_tap"], plate_head=d["plate_head"])
    geometry.MOUNT.update({"wg": wg, "system": system, "pol": "V", "plate_screw": d["plate_screw"],
                           "plate_t": plv.body_t, "base_holes": d["base_holes"], "thread": d["thread"],
                           "cbore": d["cbore"], "pins": d["pins"], "plate_head": d["plate_head"],
                           "plate_tap": d["plate_tap"], "guide_t": over.get("guide_t")})
    return plv, geometry.build(kind, f, fD=0.7)


@pytest.mark.parametrize("kind,f,wg,scheme", [("w2imu", 10.368, "WR-75", "plate_screwed"),
                                              ("w2imu", 10.368, "WR-90", "guide_side"),
                                              ("w2imu", 24.048, "WR-42", "guide_side"),
                                              ("pickett_potter", 47.088, "WR-22", "round_guide_side"),
                                              ("w2imu", 76.032, "WR-12", "round_guide_side")])
def test_good_assemblies_are_ready(kind, f, wg, scheme):
    items = P.check(*_build(kind, f, wg, scheme))
    assert [i.key for i in items] == list(P.TITLES)
    assert P.verdict(items) == "ok", [(i.key, i.problems) for i in items if i.problems]
    assert all(i.checked for i in items)                   # every point says what it verified


def test_no_exact_length_takes_a_washer():
    """WR-42 waveguide screwed into a 3.6 mm plate, 4.6 mm flange: no 4-40 length fits exactly; 5/16" with a #4
    washer does: since the second 1.1.0 build one washer is a normal assembly note among the checks, not a warning
    (Ivan 2026-12-05, tutorial without warnings); a 1 mm plate has no solution at all."""
    items = {i.key: i for i in P.check(*_build("w2imu", 24.048, "WR-42", "plate_screwed", "imperial"))}
    assert not any("rondella" in p[1] for p in items["length"].problems)
    assert any("rondella" in c and '5/16"' in c for c in items["length"].checked)
    from feedlab import flanges
    assert flanges.guide_screw_length("4-40 UNC", 4.6, 1.0, 0.0, "imperial") is None      # not even with a washer


def test_moved_hole_and_small_clearance_are_found():
    plv, g = _build("w2imu", 24.048, "WR-42", "guide_side")
    h = g.mount.feed_holes[0]
    g.mount.feed_holes[0] = dataclasses.replace(h, x=h.x + 0.2)
    items = {i.key: i for i in P.check(plv, g)}
    assert items["align"].status == "fail"
    plv, g = _build("w2imu", 24.048, "WR-42", "guide_side")
    plv.mount.plate_holes[:] = [dataclasses.replace(h, dia=3.0) if h.kind == "clear" else h for h in plv.mount.plate_holes]
    items = {i.key: i for i in P.check(plv, g)}
    assert items["clear"].status == "fail"


def test_shallow_counterbore_head_sticks_out():
    plv, g = _build("w2imu", 10.368, "WR-75", "plate_screwed")
    plv.mount.plate_holes[:] = [dataclasses.replace(h, cb_depth=1.0) if h.kind == "cbore" else h for h in plv.mount.plate_holes]
    assert {i.key: i for i in P.check(plv, g)}["heads"].status == "fail"


def test_units_both_ways():
    assert P.length(3.2) == '3.20 mm (0.126")'
    assert P.length(3.2, inch_first=True) == '0.126" (3.20 mm)'


def test_english_texts_have_no_italian():
    from feedlab import i18n
    plv, g = _build("w2imu", 24.048, "WR-42", "plate_screwed", "imperial")
    items = P.check(plv, g, lambda s: i18n.tr(s, "en"))
    words = (" della ", " nella ", " viti ", " foro ", " fori ", " lamatura", " piastrina", " spessore", " filetto")
    for it in items:
        for t in [i18n.tr(it.title, "en")] + it.checked + [x for p in it.problems for x in p[1:]]:
            assert not any(w in f" {t} " for w in words), t


@pytest.mark.parametrize("kind,f,wg,scheme", [("skobelev", 24.048, "WR-42", "plate_screwed"),
                                              ("pickett_potter", 24.048, "WR-42", "plate_screwed"),
                                              ("ve4ma", 47.088, "WR-22", "round_guide_side"),
                                              ("chaparral", 47.088, "WR-22", "round_guide_side")])
@pytest.mark.parametrize("system", ["metric", "imperial"])
def test_recommended_scheme_never_red(kind, f, wg, scheme, system):
    """1.0.4: the recommended scheme is never «not ready» — thin 24 GHz plates take M2 Phillips pan heads and one
    or two washers make up a missing length; at 47 GHz with metric screws the fix offers M2 (Ivan) and with M2 the
    assembly is ready."""
    plv, g = _build(kind, f, wg, scheme, system)
    if f > 40 and system == "metric":
        items = {i.key: i for i in P.check(plv, g)}
        if items["length"].status == "fail":
            assert "M2 ×" in items["length"].problems[0][2]
            assert items["length"].problems[0][2].startswith("scegli lo schema «Viti dal lato del feed")
            plv, g = _build(kind, f, wg, scheme, system, thread="M2")
    items = P.check(plv, g)
    assert P.verdict(items) != "fail", [(i.key, i.problems) for i in items if i.problems]


def test_thin_plate_gets_m2_phillips_pan_heads():
    """Ivan, 2026-12-03: thin 24 GHz plates take M2 Phillips pan heads (ISO 7045) in a counterbore, base too."""
    plv, g = _build("skobelev", 24.048, "WR-42", "plate_screwed")
    assert plv.mount.plate_head == "pan" and plv.mount.plate_screw == "M2" and g.mount.plate_screw == "M2"
    assert any("ISO 7045" in h.callout for h in plv.mount.plate_holes)
    plv, g = _build("skobelev", 24.048, "WR-42", "plate_screwed", "imperial")
    assert plv.mount.plate_head == "pan" and plv.mount.plate_screw == "2-56 UNC"
    plv, g = _build("iz0jny", 24.048, "WR-42", "plate_screwed")
    assert plv.mount.plate_head == "allen"                       # IZ0JNY plate: socket heads as before
