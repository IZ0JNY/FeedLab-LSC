"""Indicative CNC cost of feed + plate (costing_cnc.py, FeedLab on 3 cm) and the CNC workshops."""
import numpy as np
import pytest

from feedlab import cnc_services, costing_cnc as C

AL = "Alluminio 6061-T6 (JLCCNC, PCBWay)"


def _box(a, b, c):
    v = np.array([[x, y, z] for x in (0, a) for y in (0, b) for z in (0, c)], float)
    f = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
                  [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return v, f


def test_mesh_volume_and_area():
    vol, area = C.mesh_volume_area(*_box(10, 20, 30))
    assert vol == pytest.approx(6000) and area == pytest.approx(2 * (200 + 300 + 600))


def _parts():
    v, f = _box(40, 40, 3)
    plate = C.part_from_mesh("Piastrina λ/4", v - [20, 20, 0], f, False)
    plate.holes = {"drill": 4, "tap": 4, "cbore": 4, "ream": 0}
    v, f = _box(50, 50, 80)
    feed = C.part_from_mesh("Feed", v - [25, 25, 0], f, True)
    feed.volume_cm3 *= 0.3
    feed.holes = {"drill": 0, "tap": 4, "cbore": 0, "ream": 0}
    return [feed, plate]


def test_estimate_is_sensible():
    e1 = C.estimate(_parts(), 1, 0.1, AL)
    e10 = C.estimate(_parts(), 10, 0.1, AL)
    for lv in C.LEVELS:
        lo, mid, hi = e1.total[lv]
        assert lo < mid < hi
        for (_, r1), (_, r10) in zip(e1.parts, e10.parts):
            assert r10[lv][1] < r1[lv][1]                     # cheaper per part with the quantity
        assert e10.total[lv][1] > e1.total[lv][1]             # but the order costs more
    assert e1.total["usa"][1] > e1.total["europe"][1] > e1.total["asia"][1]
    assert 20 < e1.total["asia"][1] < 300 and 60 < e1.total["europe"][1] < 800


def test_tolerance_material_and_3d_print():
    p = _parts()
    assert C.estimate(p, 1, 0.01, AL).total["asia"][1] > C.estimate(p, 1, 0.1, AL).total["asia"][1]
    assert C.estimate(p, 1, 0.1, "Rame OFHC (Cu-ETP)").total["asia"][1] > C.estimate(p, 1, 0.1, AL).total["asia"][1]
    assert C.estimate(p, 1, 0.1, "Ottone argentato").total["europe"][1] > C.estimate(p, 1, 0.1, "Ottone CuZn39Pb3").total["europe"][1]
    assert C.estimate(p, 1, 0.1, "Stampa 3D + vernice al rame") is None
    assert C.tolerance_factor(0.1) == 1.0 and C.tolerance_factor(0.01) == pytest.approx(1.8)
    assert C.round_eur(12.4) == 12 and C.round_eur(123) == 125 and C.round_eur(1234) == 1230


def test_estimate_names_no_service():
    """Ivan: the estimate is based on the online services' prices, but never names them."""
    import inspect
    src = inspect.getsource(C).split('"""', 2)[2]          # code after the module docstring
    for name in ("JLC", "PCBWay", "Weerg"):
        assert name.lower() not in src.lower()


def test_cnc_group_of_the_workshops():
    """3 cm: the CNC workshops of the LSC list (FeedLab's list) are offered for the 10 GHz feeds."""
    for reg, _, _ in cnc_services.REGIONS:
        assert cnc_services.by_region(reg, "it", "cnc")
