"""FeedLab LSCX: cost estimate of the sheet + tube feeds (costing.py) and the online workshops (cnc_services.py)."""
import pytest

from feedlab import cnc_services, costing as C, geometry

AL, CU, AG, PR = "Alluminio 6082/6061 T6", "Rame OFHC (Cu-ETP)", "Ottone argentato", "Stampa 3D + vernice al rame"


@pytest.mark.parametrize("kind", list(geometry.FEED_TYPES))
def test_parts_and_prices_follow_size_and_material(kind, tmp_path):
    big, small = geometry.build(kind, 1.296, fD=0.4), geometry.build(kind, 5.76, fD=0.4)
    parts, joints = C.parts_of(big)
    assert any(p.process == "laser" for p in parts) and joints          # backshort always laser-cut
    assert parts[0].holes.get("tap", 0) >= 4                            # connector flange screws in the guide
    for lv in C.LEVELS:
        e_big, e_small = C.estimate(big, 1, AL).total[lv][1], C.estimate(small, 1, AL).total[lv][1]
        assert e_big > 1.5 * e_small                                    # 23 cm costs much more than 6 cm
        assert C.estimate(big, 1, CU).total[lv][1] > e_big              # copper > aluminium
        assert C.estimate(big, 10, AL).total[lv][1] < e_big             # 10 pieces: cheaper each
    assert C.estimate(big, 1, AL).total["asia"][1] < C.estimate(big, 1, AL).total["europe"][1]
    lo, mid, hi = C.estimate(big, 1, AL).total["europe"]
    assert lo < mid < hi and 80 < mid < 3000
    assert C.estimate(big, 1, AL).diy['europe'] < mid               # cut parts only: cheaper
    # plating adds a row, a 3D print has one row only
    assert any(r[1] == "plating" for r in C.estimate(big, 1, AG).rows)
    pr = C.estimate(big, 1, PR)
    assert [r[1] for r in pr.rows] == ["print"] and pr.rows[0][3] >= 2   # 23 cm: printed in pieces
    # files for the laser shop
    dxf = C.blanks_dxf(big).decode("ascii").split("\n")
    assert dxf[:2] == ["0", "SECTION"] and dxf[-3:-1] == ["0", "EOF"] and len(dxf) % 2 == 1
    assert dxf.count("CIRCLE") >= 1 and dxf.count("TEXT") == 2 * len(C.flat_blanks(big))
    csv = C.cut_list_csv(big, AL).decode("utf-8-sig").splitlines()
    assert len(csv) == len(parts) + 1


def test_w2imu_cone_and_wide_cylinders_are_sheet():
    g = geometry.build("w2imu", 1.296, fD=0.4)
    procs = [p.process for p in C.parts_of(g)[0]]
    assert procs[:3] == ["tube", "cone", "rolled"]                      # Ø 180 tube, cone, Ø 290 rolled
    blanks = C.flat_blanks(g)
    assert len(blanks) == 3                                             # cone, cylinder, backshort (not the tube)


def test_chaparral_has_three_rings():
    g = geometry.build("chaparral", 2.304, fD=0.4)
    names = [p.name for p in C.parts_of(g)[0]]
    assert sum("fondo (lamiera)" in n for n in names) == 3


def test_workshops():
    s = cnc_services.SERVICES
    assert len({(x[0], x[5], x[6]) for x in s}) == len(s)                     # no duplicates within a process
    assert all(x[1].startswith("https://") for x in s)
    assert [r for r, _, _ in cnc_services.REGIONS] == ["asia", "eu", "na"]
    for proc, _, _ in cnc_services.PROCESSES:
        for reg, _, _ in cnc_services.REGIONS:
            assert cnc_services.by_region(reg, "it", proc), (proc, reg)
    assert any(x[3] == "Italia" for x in cnc_services.by_region("eu", "it", "sheet"))
    assert "Italy" in cnc_services.line(cnc_services.SHEET[4], "en")
