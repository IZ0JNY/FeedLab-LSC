"""Reference openEMS results of the septum feeds, shipped with FeedLab (feedlab/data/septum_ref/<kind>.json): the
100 cells/λ verification runs of fdtd/results without the full sphere (S11, S21, far-field cuts). They are shown
in the «Feed septum», «Simulation & S11» and «3D pattern» tabs when a septum feed is chosen (Ivan, 6/12/2026).
    python tools/make_septum_ref.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "feedlab" / "data" / "septum_ref"
OUT.mkdir(parents=True, exist_ok=True)
for kind in ("ok1dfc", "w1ghz", "om6aa"):
    src = ROOT / "fdtd" / "results" / f"septum_verify_{kind}_1296_100cpl_p1_results.json"
    d = json.loads(src.read_text())
    keep = {k: v for k, v in d.items() if k not in ("sphere", "Et_re", "Et_im", "Ep_re", "Ep_im", "theta", "phis")}
    keep["source"] = src.name
    (OUT / f"{kind}.json").write_text(json.dumps(keep, separators=(",", ":")))
    print(kind, (OUT / f"{kind}.json").stat().st_size)
