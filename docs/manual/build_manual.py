"""Build the user manuals (PDF, Italian and English) from the Markdown sources in this folder.

    python docs/manual/build_manual.py [it en]

Cover (HTML, 3D renders of FeedLab's feeds in img/cover/, docs/manual/tools/make_cover.py) + contents with page
numbers + body (Markdown → HTML with python-markdown), printed to PDF by headless Chromium (Playwright for Node)
and joined with pypdf. Screenshots in img/<lang>/ (docs/manual/tools/make_screens.py). The version is read from
feedlab.__version__
(FEEDLAB_MANUAL_VERSION=x.y.z overrides it, to build the manual of a release before the version bump).
"""
from __future__ import annotations

import html as _html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from feedlab import __version__  # noqa: E402

__version__ = os.environ.get("FEEDLAB_MANUAL_VERSION") or __version__   # build the manual of the coming release
from feedlab.i18n import MANUALS  # noqa: E402

SOURCES = {"it": "manuale_it.md", "en": "user_manual_en.md"}
TITLES = {"it": "Manuale d’uso", "en": "User Manual"}
# the short guide (Italian): python docs/manual/build_manual.py rapida
QUICK = {"src": "guida_rapida_it.md", "title": "Guida rapida", "pdf": "FeedLab-LSCX_Guida_rapida_IT.pdf"}

COVER_TXT = {
    "it": dict(kicker="Progettazione di feed per parabole a 23, 13, 9, 6 e 3 cm",
               title="Manuale d’uso", band="1,2 – 10,5 GHz",
               lead="Dalla parabola al feed finito: parabola piena o a rete, scelta e progetto del feed, ingresso "
                    "coassiale N o SMA, disegni PDF, STEP e STL, prezzo e officine, feed e parabola insieme in "
                    "openEMS e CST, G/T in funzione dell’elevazione col metodo ANTC.",
               hero="KB2SA, un choke profondo · 1296 MHz · sezione a quarto dal modello 3D di FeedLab LSCX",
               plate="Fori del connettore N: quote dalla scheda Ingresso coassiale",
               names=["W2IMU · 13 cm", "VE4MA · 23 cm", "Chaparral · 9 cm", "KB2SA · 6 cm"],
               thumbs=["w2imu", "lsc_ve4ma", "lsc_chaparral", "kb2sa"], hero_img="hero_kb2sa", plate_img="connector_drawing",
               version="Versione", author="Software progettato da Ivan De Cesaris, IZ0JNY",
               license="Software libero GNU GPL v3 · github.com/IZ0JNY/FeedLab-LSC",
               toc="Indice", page="pag."),
    "en": dict(kicker="Microwave feed / illuminator design laboratory",
               title="User Manual", band="10 – 134 GHz",
               lead="From the dish to the finished part: feed choice, design, simulation, tolerances, λ/4 matching "
                    "plate, assembly, PDF drawings, STEP and STL, full-wave check with openEMS and comparison with "
                    "measurements.",
               hero="W2IMU dual-mode · 10.368 GHz · quarter section from FeedLab's 3D model",
               plate="W2IMU λ/4 WR-90 plate: dimensions in mm from FeedLab's PDF drawing",
               names=["Axial Corrugated", "VE4MA (choke)", "Chaparral", "Skobelev", "Pickett-Potter"],
               version="Version", author="Software designed by Ivan De Cesaris, IZ0JNY",
               license="Free software GNU GPL v3 · github.com/IZ0JNY/FeedLab-LSC",
               toc="Contents", page="p."),
}

NAVY, NAVY2, GOLD, MIST, STEEL = "#12324f", "#0a1f33", "#f2a900", "#e8eef4", "#7f95ab"

LOGO_SVG = f"""<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
<rect x="4" y="4" width="92" height="92" rx="20" fill="{NAVY}" stroke="{STEEL}" stroke-width="1.2"/>
<path d="M{16 + 1.25 * 0.38 ** 2 * 100:.2f},12 Q-3,50 {16 + 1.25 * 0.38 ** 2 * 100:.2f},88 L{16 + 1.25 * 0.38 ** 2 * 100 + 5:.2f},88
 Q19,50 {16 + 1.25 * 0.38 ** 2 * 100 + 5:.2f},12 Z" fill="{MIST}"/>
<line x1="37" y1="13" x2="78" y2="50" stroke="{STEEL}" stroke-width="1.6"/>
<line x1="37" y1="87" x2="78" y2="50" stroke="{STEEL}" stroke-width="1.6"/>
<polygon points="66,39 66,61 80,54.5 80,45.5" fill="{GOLD}"/>
<rect x="80" y="47" width="7" height="6" fill="{GOLD}"/>
</svg>"""


def _polar_bg() -> str:
    """Faint polar grid and two radiation lobes: the background motif of the cover."""
    import math
    cx, cy = 560, 470
    parts = []
    for r in (90, 180, 270, 360, 450, 540):
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#ffffff" stroke-opacity="0.07" stroke-width="1.2"/>')
    for a in range(0, 360, 15):
        x, y = cx + 560 * math.cos(math.radians(a)), cy + 560 * math.sin(math.radians(a))
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#ffffff" stroke-opacity="0.045" stroke-width="1"/>')
    for q, op in ((2.2, 0.20), (5.0, 0.12)):          # cos^q feed patterns, pointing up
        pts = []
        for i in range(0, 181):
            th = math.radians(i - 90)
            r = 520 * max(math.cos(th), 0) ** q
            pts.append(f"{cx + r * math.sin(th):.1f},{cy - r * math.cos(th):.1f}")
        parts.append(f'<polygon points="{" ".join(pts)}" fill="{GOLD}" fill-opacity="{op / 3:.3f}" stroke="{GOLD}" '
                     f'stroke-opacity="{op:.2f}" stroke-width="2"/>')
    return f'<svg class="bg" viewBox="0 0 1120 1000" xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>'


def cover_html(lang: str, quick: bool = False) -> str:
    t = dict(COVER_TXT[lang])
    if quick:
        t["title"] = QUICK["title"]
    img = (HERE / "img" / "cover").as_uri()
    thumbs = "".join(f'<figure><div class="tb"><img src="{img}/{f}.png"></div><figcaption>{n}</figcaption></figure>'
                     for f, n in zip(t.get("thumbs", ["corrugated", "ve4ma", "chaparral", "skobelev", "pickett"]),
                                     t["names"]))
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{ width: 210mm; height: 297mm; overflow: hidden; font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif;
  color: #fff; background: radial-gradient(ellipse at 70% 38%, #1c4a72 0%, {NAVY} 45%, {NAVY2} 100%); position: relative; }}
.bg {{ position: absolute; left: 0; top: 18mm; width: 210mm; height: 188mm; }}
.top {{ position: absolute; left: 16mm; right: 16mm; top: 16mm; display: flex; align-items: center; gap: 6mm; }}
.logo {{ width: 27mm; height: 27mm; flex: none; }}
.brand {{ font-size: 50pt; font-weight: 700; letter-spacing: -1px; line-height: 1; }}
.brand span {{ color: {GOLD}; }}
.kicker {{ font-size: 11pt; color: {MIST}; margin-top: 2mm; letter-spacing: .3px; }}
.rule {{ position: absolute; left: 16mm; top: 50mm; width: 60mm; height: 1.4mm; background: {GOLD}; border-radius: 1mm; }}
.title {{ position: absolute; left: 16mm; top: 58mm; width: 88mm; }}
.title h1 {{ font-size: 34pt; margin: 0; font-weight: 700; line-height: 1.05; }}
.title .band {{ font-size: 18pt; color: {GOLD}; font-weight: 600; margin-top: 3mm; }}
.title p {{ font-size: 10.5pt; line-height: 1.5; color: {MIST}; margin-top: 7mm; }}
.hero {{ position: absolute; right: 10mm; top: 60mm; height: 128mm; width: 92mm; display: flex; justify-content: center; }}
.hero img {{ max-width: 100%; max-height: 100%; object-fit: contain; align-self: center; filter: drop-shadow(0 6mm 7mm rgba(0,0,0,.55)); }}
.herocap {{ position: absolute; right: 12mm; top: 194mm; width: 98mm; text-align: center; font-size: 8pt; color: {STEEL}; }}
.ver {{ position: absolute; left: 16mm; top: 122mm; }}
.ver .pill {{ display: inline-block; border: 1px solid {GOLD}; color: {GOLD}; padding: 1.6mm 4mm; border-radius: 10mm;
  font-size: 11pt; font-weight: 600; }}
.plate {{ position: absolute; left: 16mm; top: 134mm; width: 70mm; height: 63mm; background: #fff; border-radius: 2mm;
  border-top: 1.2mm solid {GOLD}; padding: 2.5mm; transform: rotate(-2deg); box-shadow: 0 3mm 6mm rgba(0,0,0,.5); }}
.plate img {{ width: 100%; height: 100%; object-fit: contain; }}
.platecap {{ position: absolute; left: 16mm; top: 199mm; width: 74mm; font-size: 7.5pt; color: {STEEL}; }}
.strip {{ position: absolute; left: 12mm; right: 12mm; top: 210mm; display: flex; gap: 3.5mm; }}
.strip figure {{ margin: 0; flex: 1; }}
.strip .tb {{ height: 40mm; border-radius: 3mm; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12);
  display: flex; align-items: center; justify-content: center; padding: 3mm; }}
.strip img {{ max-height: 100%; max-width: 100%; filter: drop-shadow(0 2mm 2mm rgba(0,0,0,.45)); }}
.strip figcaption {{ text-align: center; font-size: 8pt; color: {MIST}; margin-top: 2mm; }}
.foot {{ position: absolute; left: 0; right: 0; bottom: 0; height: 30mm; background: rgba(0,0,0,.28);
  border-top: 1.2mm solid {GOLD}; padding: 7mm 16mm 0 16mm; display: flex; justify-content: space-between; }}
.foot .a {{ font-size: 11pt; font-weight: 600; }}
.foot .b {{ font-size: 8.5pt; color: {STEEL}; margin-top: 1.5mm; }}
.foot .r {{ text-align: right; }}
</style></head><body>
{_polar_bg()}
<div class="top"><div class="logo">{LOGO_SVG}</div>
<div><div class="brand">Feed<span>Lab</span> LSC</div><div class="kicker">{t['kicker']}</div></div></div>
<div class="rule"></div>
<div class="title"><h1>{t['title']}</h1><div class="band">{t['band']}</div><p>{t['lead']}</p></div>
<div class="ver"><span class="pill">{t['version']} {__version__}</span></div>
<div class="hero"><img src="{img}/{t.get('hero_img', 'hero_w2imu')}.png"></div>
<div class="herocap">{t['hero']}</div>
<div class="plate"><img src="{img}/{t.get('plate_img', 'plate_drawing')}.png"></div>
<div class="platecap">{t['plate']}</div>
<div class="strip">{thumbs}</div>
<div class="foot"><div><div class="a">{t['author']}</div><div class="b">{t['license']}</div></div>
<div class="r"><div class="a">FeedLab LSCX {__version__}</div><div class="b">© 2026 IZ0JNY</div></div></div>
</body></html>"""


CSS = f"""
@page {{ size: A4; margin: 17mm 16mm 18mm 16mm; }}
body {{ font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif; font-size: 10.2pt; line-height: 1.48; color: #1d2430; }}
a {{ color: {NAVY}; text-decoration: none; }}
h1 {{ display: none; }}
h2 {{ font-size: 19pt; color: #fff; background: {NAVY}; margin: 0 0 10pt 0; padding: 9pt 12pt 8pt 12pt;
     border-left: 7pt solid {GOLD}; border-radius: 2pt; page-break-before: always; page-break-after: avoid; }}
h3 {{ font-size: 12.5pt; color: {NAVY}; margin: 15pt 0 5pt 0; padding-bottom: 2pt; border-bottom: 1.3px solid {GOLD};
     page-break-after: avoid; }}
h4 {{ font-size: 10.8pt; color: #2b4a66; margin: 11pt 0 3pt 0; page-break-after: avoid; }}
p, li {{ orphans: 3; widows: 3; }}
figure {{ margin: 7pt 0 11pt 0; page-break-inside: avoid; text-align: center; }}
figure img {{ max-width: 100%; max-height: 98mm; border: 1px solid #c9d3dd; border-radius: 3pt;
             box-shadow: 0 1.5pt 4pt rgba(18,50,79,.18); }}
figcaption {{ font-size: 8.6pt; color: #5b6b7b; margin-top: 3pt; font-style: italic; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 11pt 0; font-size: 9pt; }}
tr {{ page-break-inside: avoid; }}
th, td {{ border: 1px solid #d5dde5; padding: 3.5pt 6pt; vertical-align: top; text-align: left; }}
th {{ background: {NAVY}; color: #fff; font-weight: 600; }}
tr:nth-child(even) td {{ background: #f4f7fa; }}
code {{ font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 9pt; background: #eef2f6; padding: 0 2pt;
       border-radius: 2pt; }}
pre {{ background: #eef2f6; padding: 6pt 8pt; border-radius: 3pt; border-left: 3pt solid {STEEL}; }}
pre code {{ background: none; padding: 0; }}
blockquote {{ margin: 8pt 0; padding: 6pt 10pt; background: #fff8e6; border-left: 4pt solid {GOLD}; border-radius: 2pt;
             page-break-inside: avoid; }}
blockquote p {{ margin: 3pt 0; }}
hr {{ display: none; }}
.toc h2 {{ page-break-before: avoid; }}
.toc ol {{ list-style: none; padding: 0; margin: 0; }}
.toc li {{ display: flex; align-items: baseline; padding: 3.2pt 0; font-size: 10.6pt; }}
.toc li.l3 {{ padding: 1pt 0 1pt 16pt; font-size: 9.2pt; color: #3d4d5d; }}
.toc li.l2 {{ font-weight: 600; color: {NAVY}; margin-top: 3pt; }}
.toc .dots {{ flex: 1; border-bottom: 1px dotted #9fb0c0; margin: 0 4pt; transform: translateY(-3pt); }}
.toc .pg {{ min-width: 14pt; text-align: right; }}
.intro {{ font-size: 10.6pt; }}
.feat {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6pt 10pt; margin: 8pt 0; }}
"""

PRINT_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const jobs = JSON.parse(require('fs').readFileSync(process.argv[2]));
  const b = await chromium.launch();
  for (const j of jobs) {
    const p = await b.newPage();
    await p.goto('file://' + j.html, { waitUntil: 'load' });
    await p.waitForTimeout(400);
    const opt = { path: j.pdf, format: 'A4', printBackground: true };
    if (j.cover) Object.assign(opt, { margin: { top: 0, bottom: 0, left: 0, right: 0 }, pageRanges: '1' });
    else Object.assign(opt, { displayHeaderFooter: true, headerTemplate: '<div></div>',
      footerTemplate: `<div style="font-size:7.5pt;width:100%;padding:0 16mm;display:flex;justify-content:space-between;color:#7f95ab;font-family:DejaVu Sans,Arial"><span>${j.title}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>`,
      margin: { top: '15mm', bottom: '17mm', left: '15mm', right: '15mm' } });
    await p.pdf(opt);
    await p.close();
  }
  await b.close();
})();
"""


def _normalise(md: str) -> str:
    """python-markdown needs a blank line before a list and 4-space indentation for nested lists."""
    out, prev = [], ""
    for line in md.split("\n"):
        m = re.match(r"^( {2,3})([-*]|\d+\.) ", line)
        if m:
            line = "    " + line.lstrip(" ")
        is_item = bool(re.match(r"^\s*([-*]|\d+\.) ", line))
        prev_item = bool(re.match(r"^\s*([-*]|\d+\.) ", prev))
        if is_item and prev.strip() and not prev_item and not prev.startswith("    "):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def _slug(text: str, used: set) -> str:
    s = re.sub(r"[^\w]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-") or "s"
    base, i = s, 2
    while s in used:
        s, i = f"{base}-{i}", i + 1
    used.add(s)
    return s


def body_html(lang: str, quick: bool = False) -> tuple[str, list]:
    src = (HERE / (QUICK["src"] if quick else SOURCES[lang])).read_text(encoding="utf-8")
    src = src.replace("{VERSION}", __version__).replace("{IMG}", (HERE / "img" / lang).as_uri())
    src = re.sub(r"(?ms)^##+ (Indice|Contents)\s*\n.*?(?=^## )", "", src)       # the PDF builds its own contents
    body = markdown.markdown(_normalise(src), extensions=["tables", "fenced_code", "attr_list"])
    body = re.sub(r'<p>\s*<img alt="([^"]*)" src="([^"]+)"\s*/?>\s*</p>',
                  r'<figure><img src="\2" alt="\1"><figcaption>\1</figcaption></figure>', body)
    heads, used = [], set()

    def anchor(m):
        lvl, text = int(m.group(1)), m.group(2)
        sid = _slug(text, used)
        if lvl in (2, 3):
            heads.append((lvl, sid, re.sub(r"<[^>]+>", "", _html.unescape(text))))
        return f'<h{lvl} id="{sid}">{text}</h{lvl}>'
    body = re.sub(r"<h([234])>(.*?)</h\1>", anchor, body)
    return body, heads


def toc_html(lang: str, heads: list, pages: dict) -> str:
    t = COVER_TXT[lang]
    rows = []
    for lvl, sid, text in heads:
        pg = pages.get(sid, "")
        rows.append(f'<li class="l{lvl}"><a href="#{sid}">{_html.escape(text)}</a><span class="dots"></span>'
                    f'<span class="pg">{pg}</span></li>')
    return f'<section class="toc"><h2 style="page-break-before:avoid">{t["toc"]}</h2><ol>{"".join(rows)}</ol></section>'


def _page_of_headings(pdf: Path, heads: list, skip: int) -> dict:
    """Body page (1-based, as in the footer) where each heading starts: text search page by page."""
    from pypdf import PdfReader
    norm = lambda s: re.sub(r"[\W_]+", "", s).lower()  # noqa: E731
    pages = [norm(pg.extract_text() or "") for pg in PdfReader(str(pdf)).pages]
    found, start = {}, skip
    for lvl, sid, text in heads:
        key = norm(text)[:40]
        for i in range(start, len(pages)):
            if key in pages[i]:
                found[sid] = i + 1
                start = i
                break
    return found


def build(lang: str, quick: bool = False) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="feedlab_manual_"))
    title = f"FeedLab LSCX {__version__} — {QUICK['title'] if quick else TITLES[lang]}"
    body, heads = body_html(lang, quick)
    # chapters run on, no forced page break: no half-empty pages before a chapter (Ivan, 5/12/2026)
    extra = "h2 { page-break-before: auto; margin-top: 18pt; }" if lang == "it" else ""
    head = f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>{CSS}{extra}</style></head><body>'
    (tmp / "cover.html").write_text(cover_html(lang, quick), encoding="utf-8")
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    js = tmp / "print.js"
    js.write_text(PRINT_JS)

    def render(jobs):
        jf = tmp / "jobs.json"
        jf.write_text(json.dumps(jobs))
        subprocess.run(["node", str(js), str(jf)], check=True, env={**os.environ, "NODE_PATH": npm_root})

    def body_pdf(pages):
        (tmp / "body.html").write_text(head + toc_html(lang, heads, pages) + body + "</body></html>", encoding="utf-8")
        render([{"html": str(tmp / "body.html"), "pdf": str(tmp / "body.pdf"), "title": title, "cover": False}])

    render([{"html": str(tmp / "cover.html"), "pdf": str(tmp / "cover.pdf"), "title": title, "cover": True}])
    body_pdf({})                                       # pass 1: where do the headings fall?
    from pypdf import PdfReader, PdfWriter
    n_toc = 1
    first = PdfReader(str(tmp / "body.pdf"))
    for i, pg in enumerate(first.pages):                # contents pages = before the first chapter
        if heads and re.sub(r"[\W_]+", "", heads[0][2]).lower()[:30] in re.sub(r"[\W_]+", "", pg.extract_text() or "").lower() and i > 0:
            n_toc = i
            break
    pages = _page_of_headings(tmp / "body.pdf", heads, n_toc)
    body_pdf(pages)                                    # pass 2: same layout, page numbers filled in
    w = PdfWriter()
    for f in ("cover.pdf", "body.pdf"):
        for pg in PdfReader(str(tmp / f)).pages:
            w.add_page(pg)
    w.add_metadata({"/Title": title, "/Author": "Ivan De Cesaris IZ0JNY", "/Subject": "FeedLab LSCX"})
    out = HERE / (QUICK["pdf"] if quick else MANUALS[lang])
    with open(out, "wb") as fh:
        w.write(fh)
    return out


if __name__ == "__main__":
    for lang in sys.argv[1:] or list(SOURCES):
        if lang == "rapida":
            print(build("it", quick=True))
        elif (HERE / SOURCES[lang]).exists():
            print(build(lang))
