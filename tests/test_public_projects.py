import json
from pathlib import Path

from feedlab import project, public_projects as pub

ROOT = Path(__file__).resolve().parents[1]


def test_list_and_download_with_fake_github():
    tree = {"tree": [{"type": "blob", "path": "projects/fD0.40/a_10GHz.feedlab.json"},
                     {"type": "blob", "path": "projects/fD0.40/a_10GHz.pdf"},
                     {"type": "blob", "path": "projects/x.feedlab.json"},
                     {"type": "blob", "path": "fdtd/results/feedlab/a.feedlab.json"}]}
    got = pub.list_projects(fetch=lambda url, t: json.dumps(tree).encode())
    assert [p["path"] for p in got] == ["projects/fD0.40/a_10GHz.feedlab.json", "projects/x.feedlab.json"]
    assert got[0]["folder"] == "fD0.40" and got[0]["pdf"].endswith("projects/fD0.40/a_10GHz.pdf") and got[0]["step"] is None
    assert got[1]["folder"] == ""
    assert pub.download("projects/x.feedlab.json", fetch=lambda url, t: url.encode()).decode().startswith(
        "https://raw.githubusercontent.com/IZ0JNY/FeedLab-LSC/main/projects/")


def test_repository_projects_are_complete_and_load():
    js = sorted((ROOT / "projects").rglob("*.feedlab.json"))
    assert len(js) >= 16
    for p in js:
        stem = str(p)[: -len(".feedlab.json")]
        assert Path(stem + ".pdf").is_file() and Path(stem + ".step").is_file(), p.name
        assert project.load(p.read_bytes())["inputs"]["fd_design"] == 0.4
