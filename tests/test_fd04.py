"""The f/D 0.4 feeds optimised with openEMS are project files (fdtd/results/feedlab/), not feed types: the list keeps
the historical feeds only, and a 0.4.28 project saved with «Feed 0.4 f/D» opens as an Axial Corrugated."""
import json
from pathlib import Path

import pytest

from feedlab import geometry, project

FILES = sorted((Path(__file__).resolve().parent.parent / "fdtd" / "results" / "feedlab").glob("*fD0.40*.feedlab.json"))


def test_no_feed_types_per_focal_length():
    assert not [k for k, v in geometry.FEED_TYPES.items() if "f/D" in v or k.startswith("fd04")]


@pytest.mark.parametrize("f", [10.368, 24.048])
def test_legacy_fd04_project_is_a_feedlab_project(f):
    """FeedLab LSC: a FeedLab 0.4.28 «Feed 0.4 f/D» project (10/24 GHz) is refused, the session stays as it was."""
    S = {}
    p = {"inputs": {"f_ghz": f, "feed_kind": "fd04", "overrides": {"d1": 5.0},
                    "dish": {"kind": "prime", "D_mm": 3000.0, "fD": 0.4}}}
    with pytest.raises(project.OutOfBandError):
        project.apply(S, p)
    assert S == {}


def test_project_files_for_fd04():
    kinds = {json.loads(p.read_text(encoding="utf-8"))["inputs"]["feed_kind"] for p in FILES}
    assert {"axial_corrugated", "chaparral", "ve4ma", "large_w2imu"} <= kinds
    assert len(FILES) >= 16


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_feedlab_project_files_are_refused(path):
    """These are FeedLab (10/24 GHz) results: FeedLab LSC refuses them clearly instead of opening a wrong design."""
    p = project.load(path.read_text(encoding="utf-8"))
    S = {}
    with pytest.raises(project.ProjectRefused):
        project.apply(S, p)
    assert S == {}
