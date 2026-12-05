"""3D renders of FeedLab feeds for the manual cover: docs/manual/img/cover/*.png

    python docs/manual/tools/make_cover.py

Builds each feed with FeedLab's own geometry and CAD (the same solids as the STEP/STL export), cuts a quarter
away to show the inside and renders it with Plotly in headless Chromium (Playwright for Node), transparent
background.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from feedlab import cad, geometry  # noqa: E402

OUT = ROOT / "docs" / "manual" / "img" / "cover"

BRASS, SILVER, COPPER, ALU = "#d4a82a", "#d9dde3", "#c8734a", "#b9c2cc"
# name, kind, f GHz, f/D, colour, camera eye, cut
FEEDS = [
    ("hero_kb2sa", "kb2sa", 1.296, 0.35, ALU, (1.25, 1.45, 0.75), True, 2200, 2200),
    ("w2imu", "w2imu", 2.320, 0.60, BRASS, (1.2, 1.5, 0.75), True, 1200, 1200),
    ("lsc_ve4ma", "ve4ma", 1.296, 0.40, SILVER, (1.0, 1.3, 1.5), True, 1200, 1200),
    ("lsc_chaparral", "chaparral", 3.400, 0.32, ALU, (1.0, 1.3, 1.5), True, 1200, 1200),
    ("kb2sa", "kb2sa", 5.760, 0.35, COPPER, (1.0, 1.3, 1.5), True, 1200, 1200),
]

JS = r"""
const { chromium } = require('playwright');
(async () => {
  const jobs = JSON.parse(require('fs').readFileSync(process.argv[2]));
  const b = await chromium.launch();
  for (const j of jobs) {
    const p = await b.newPage({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: 1 });
    await p.goto('file://' + j.html, { waitUntil: 'load' });
    await p.waitForTimeout(2500);
    await p.screenshot({ path: j.png, omitBackground: true });
    await p.close();
  }
  await b.close();
})();
"""


def figure(kind, f, fD, colour, eye, cut, w, h):
    if kind == "diagonal_horn":
        geo = geometry.build_diagonal(f, fD)
    else:
        geo = geometry.build(kind, f, fD=fD)
    v, t = cad.mesh(geo, cut=cut and kind != "diagonal_horn")
    v = v - v.mean(axis=0)
    fig = go.Figure(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=t[:, 0], j=t[:, 1], k=t[:, 2], color=colour,
                              flatshading=False,
                              lighting=dict(ambient=0.38, diffuse=0.85, specular=0.9, roughness=0.25, fresnel=0.4,
                                            facenormalsepsilon=0, vertexnormalsepsilon=0),
                              lightposition=dict(x=1500, y=2500, z=3000)))
    n = (eye[0] ** 2 + eye[1] ** 2 + eye[2] ** 2) ** 0.5
    eye = tuple(e * 2.9 / n for e in eye)            # whole feed in frame
    ax = dict(visible=False, showbackground=False)
    fig.update_layout(width=w, height=h, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      scene=dict(aspectmode="data", xaxis=ax, yaxis=ax, zaxis=ax, bgcolor="rgba(0,0,0,0)",
                                 camera=dict(eye=dict(x=eye[0], y=eye[1], z=eye[2]), up=dict(x=0, y=0, z=1))),
                      showlegend=False)
    return fig


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="feedlab_cover_"))
    jobs = []
    for name, kind, f, fD, col, eye, cut, w, h in FEEDS:
        html = tmp / f"{name}.html"
        figure(kind, f, fD, col, eye, cut, w, h).write_html(str(html), include_plotlyjs=True, full_html=True,
                                                             config={"displayModeBar": False})
        jobs.append({"html": str(html), "png": str(OUT / f"{name}.png"), "w": w, "h": h})
    jf = tmp / "jobs.json"
    jf.write_text(json.dumps(jobs))
    js = tmp / "render.js"
    js.write_text(JS)
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["node", str(js), str(jf)], check=True, env={**os.environ, "NODE_PATH": npm_root})
    from PIL import Image                               # trim the transparent margin
    for j in jobs:
        im = Image.open(j["png"])
        im.crop(im.getbbox()).save(j["png"])
        print(j["png"], im.getbbox())
    connector_drawing()   # the English cover still uses the FeedLab renders (hero_w2imu, corrugated…)


def connector_drawing():
    """The N connector holes drawing (front view of the flange, dimensions A-E) as the 🔌 Ingresso coassiale tab
    shows it, cropped from the manual's screenshot s19_coax_custom (taken at 1.5x, sidebar cropped away)."""
    from PIL import Image
    shot = ROOT / "docs" / "manual" / "img" / "it" / "s19_coax_custom.jpg"
    im = Image.open(shot).convert("RGB")
    im.crop((240, 750, 610, 1310)).save(OUT / "connector_drawing.png")


def plate_drawing(tmp: Path):
    """The λ/4 plate drawing of the hero feed (W2IMU, WR-90, 10.368 GHz) as FeedLab prints it, cropped to the
    dimensioned front view (no text, so the same image serves both languages)."""
    from PIL import Image
    from feedlab import plate
    d = 2 * geometry.build("w2imu_oe2igl", 10.368, fD=0.70).r_input
    p = plate.design_plate(10.368, "WR-90", d, "V", holes="metric", cbore=True)
    pdf = plate.drawing_pdf(p, tmp / "plate.pdf", "Ottone")
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(pdf), str(tmp / "plate")], check=True)
    im = Image.open(tmp / "plate.png").convert("RGB")
    W, H = im.size                                    # A4 landscape: front view at 21–58 % x, 24–71 % y
    im = im.crop((int(W * 0.212), int(H * 0.245), int(W * 0.58), int(H * 0.712)))
    im.save(OUT / "plate_drawing.png")
    print(OUT / "plate_drawing.png", im.size)


if __name__ == "__main__":
    main()
