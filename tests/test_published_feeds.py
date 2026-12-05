"""Axial Corrugated Feedhorn CT1DMK, parametric calculation OE2IGL, v1.4 spreadsheet, as a FeedLab feed type."""
import pytest

from feedlab import geometry, wizard


def test_axial_corrugated_matches_spreadsheet_47ghz():
    g = geometry.build("axial_corrugated", 47.088, opening_deg=137)
    p = g.params
    assert p["pitch"] == pytest.approx(2.7, abs=0.05)
    assert p["w"] == pytest.approx(1.875, abs=0.05)
    assert p["d1"] == pytest.approx(3.125, abs=0.05)
    assert 80 < p["eta_guide_pct"] < 87
    assert g.mount is None


def test_wizard_offers_only_lsc_feeds():
    """FeedLab LSCX: the axial corrugated (and every other FeedLab feed) is not in the list or in the wizard."""
    assert "axial_corrugated" not in geometry.FEED_TYPES and "axial_corrugated" in geometry.RETIRED_FEED_TYPES
    for f in (1.296, 2.32, 3.4, 5.76):
        for d in (wizard.dish_from_prime(3000, 0.4), wizard.dish_from_prime(2400, 0.6),
                  wizard.dish_from_offset_fD(1200, 720, 0.0)):
            kinds = [x.kind for x in wizard.recommend(d, f, quick_sim=False)]
            assert kinds and set(kinds) <= {"w2imu", "ve4ma", "chaparral", "kb2sa"}, (f, d, kinds)
    deep = [x.kind for x in wizard.recommend(wizard.dish_from_prime(3000, 0.4), 1.296, quick_sim=False)]
    assert {"ve4ma", "chaparral"} <= set(deep)


def test_axial_corrugated_circular_guide_section_and_base():
    """The head is turned together with a circular guide section (L_guide, default 1 λ) and its base; L_guide = 0
    gives the head alone, as before."""
    g0 = geometry.build("axial_corrugated", 10.368, opening_deg=137, L_guide=0)
    g1 = geometry.build("axial_corrugated", 10.368, opening_deg=137, L_guide=40)
    assert len(g0.polygons) == 1 and g0.params["L_guide"] == 0
    assert len(g1.polygons) == 2 and g1.params["L_guide"] == pytest.approx(40)
    assert g1.length == pytest.approx(g0.length + 40)
    assert g1.profile[0] == (0.0, g0.profile[0][1]) and "flange_diam" in g1.params
    try:
        geometry.BASE.update({"shape": "square", "wg": "WR-90"})
        geometry.MOUNT.update({"wg": "WR-90", "system": "metric", "pol": "V"})
        g2 = geometry.build("axial_corrugated", 10.368, opening_deg=137, L_guide=40)
        assert g2.params["base_square"] == pytest.approx(41.40) and g2.mount is not None
    finally:
        geometry.BASE.update({"shape": "round", "wg": None})
        geometry.MOUNT.update({"wg": None})


def test_short_title_band_and_no_feedhorn():
    from feedlab import geometry
    t = geometry.short_title(geometry.RETIRED_FEED_TYPES["w2imu_oe2igl"], 24.048)
    assert t == "W2IMU Dual-Mode, parametric calculation OE2IGL 24 GHz"
    assert geometry.band_label(10.368) == "10" and geometry.band_label(75.976) == "76"
    assert geometry.band_label(134.928) == "134" and geometry.band_label(5.76) == "5.7"
    assert geometry.band_label(1.296) == "1.2" and geometry.band_label(2.304) == "2.3" and geometry.band_label(3.4) == "3.4"
