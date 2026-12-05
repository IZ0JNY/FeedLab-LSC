# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Dimensions of a panel connector (N or SMA, square 4-hole flange) read from its datasheet or mechanical drawing.

Ivan, 5/12/2026: in the «Ingresso coassiale» tab the user loads the PDF or a picture of the drawing and FeedLab
fills in the dimensions; the user checks them and can change every field. Everything works offline:

1. PDF with text (most makers' datasheets): the text layer is read with pypdf;
2. scanned PDF, PDF whose numbers are drawn as curves, or a picture (PNG/JPG): OCR with RapidOCR (ONNX models in
   the package, no internet) when it is installed; the PDF pages are rendered with pypdfium2, or their embedded
   pictures are used;
3. the numbers are read with rules: words next to them (flange, spacing, PTFE, pin, 4x Ø …), dual units
   (inch [mm] or mm [inch]), and the geometry of a 4-hole flange (holes spacing ≈ 0.68-0.75 × flange side).

Nothing found is never guessed silently: each value says how it was found, and what is missing stays to the user.
"""
from __future__ import annotations

import io
import math
import re
from dataclasses import dataclass

KEYS = ("flange", "spacing", "fix_hole", "ptfe_diam", "pin_diam", "screw")

# plausible values (mm) for each connector
RANGES = {
    "N": {"flange": (14.0, 32.0), "spacing": (9.0, 25.0), "fix_hole": (2.0, 4.6), "ptfe_diam": (4.0, 9.5),
          "pin_diam": (0.8, 3.3)},
    "SMA": {"flange": (8.5, 16.5), "spacing": (5.5, 13.0), "fix_hole": (1.6, 3.6), "ptfe_diam": (2.5, 5.5),
            "pin_diam": (0.35, 1.4)},
}
RATIO = (0.62, 0.78)          # holes spacing / flange side of the square 4-hole panel flanges seen (0.68-0.73)

# words that name a dimension (English, Italian, German, French, as found on the makers' drawings)
WORDS = {
    "flange": r"flange|flangia|flansch|bride|square|\bsq\b|quadr",
    "spacing": r"spacing|interasse|lochabstand|entraxe|hole\s*cent|centers|centres|\bc\s*[-/]\s*c\b|\bbcd\b|pitch",
    "fix_hole": r"mounting\s*hole|fixing\s*hole|thru|through|clearance|\b4\s*[x×-]|\b4\s*holes|\b4\s*fori|bohrung",
    "ptfe_diam": r"ptfe|teflon|dielectric|dielettrico|insulator|isolator|isolant|dielektrikum",
    "pin_diam": r"\bpin\b|contact|contatto|kontakt|centre\s*cond|center\s*cond|inner\s*cond|innenleiter",
}
DIA = r"(?:Ø|ø|⌀|∅|\bdia\.?|\bdiam\.?|\bD\s*=)"


@dataclass
class Found:
    value: float | str
    how: str                  # how it was found (Italian, translated by the app)
    sure: bool                # True: next to its word; False: from the geometry or the range only


@dataclass
class Number:
    v: float                  # mm
    pos: int
    before: str
    after: str
    dia: bool                 # Ø in front of it
    four: bool                # 4x / 4- / 4 holes in front of it


# ------------------------------------------------------------------ text
def _ocr_fix(t: str) -> str:
    """OCR reads Ø as 0 (or O): «4x 03,3» → «4x Ø3,3». Only before a digit, where a real number cannot start."""
    return re.sub(r"(?<![\d.,])[0O](?=\d[.,]\d)", "Ø", t)


def ocr_available() -> bool:
    try:
        import rapidocr_onnxruntime  # noqa: F401
        return True
    except Exception:
        return False


_OCR = None


def ocr_image(img) -> str:
    """Text of a picture (path, bytes or numpy array) with RapidOCR; '' when it is not installed."""
    global _OCR
    try:
        from rapidocr_onnxruntime import RapidOCR
    except Exception:
        return ""
    if _OCR is None:
        _OCR = RapidOCR()
    if isinstance(img, (bytes, bytearray)):
        import numpy as np
        from PIL import Image
        im = Image.open(io.BytesIO(img)).convert("RGB")
        if max(im.size) < 1600:                          # small pictures: enlarge, the numbers get readable
            k = 1600 / max(im.size)
            im = im.resize((int(im.width * k), int(im.height * k)))
        img = np.asarray(im)
    res, _ = _OCR(img)
    return "\n".join(r[1] for r in (res or []))


def _pdf_pages_as_images(data: bytes, dpi: int = 200, max_pages: int = 4):
    """PNG bytes of the first pages: rendered with pypdfium2, or else the pictures embedded in the pages."""
    out = []
    try:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(data)
        for i in range(min(len(doc), max_pages)):
            im = doc[i].render(scale=dpi / 72).to_pil()
            b = io.BytesIO()
            im.save(b, "PNG")
            out.append(b.getvalue())
        return out
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        for page in PdfReader(io.BytesIO(data)).pages[:max_pages]:
            for im in page.images:
                out.append(im.data)
    except Exception:
        pass
    return out


def text_of(data: bytes, name: str = "") -> tuple[str, str]:
    """(text, method) of a datasheet: 'pdf' (text layer), 'ocr', or 'none' when nothing could be read."""
    is_pdf = data[:5] == b"%PDF-" or name.lower().endswith(".pdf")
    text = ""
    if is_pdf:
        try:
            from pypdf import PdfReader
            text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages[:8])
        except Exception:
            text = ""
        if len(re.findall(r"\d", text)) >= 12:
            return text, "pdf"
        imgs = _pdf_pages_as_images(data)
    else:
        imgs = [data]
    ocr = "\n".join(filter(None, (ocr_image(b) for b in imgs))) if ocr_available() else ""
    if ocr.strip():
        return (text + "\n" + _ocr_fix(ocr)).strip(), "ocr"
    return text, ("pdf" if text.strip() else "none")


# ------------------------------------------------------------------ numbers
_NUM = re.compile(r"(?<![A-WYZa-wyz0-9_.])(\d{0,3}(?:[.,]\d+)|\d{1,3})(?![\d])")


def _f(s: str) -> float:
    return float(s.replace(",", "."))


def numbers(text: str) -> list[Number]:
    """All numbers in mm. With dual units «.500 [12.70]» or «12,70 (.500)» the mm one is kept: the pair is
    recognised because one is 25.4 times the other. A drawing «in inches» without the mm keeps its inch values
    converted (numbers like .340 with a leading point are inches on US drawings)."""
    t = text.replace(" ", " ").replace("\xa0", " ")
    inch_doc = bool(re.search(r"inch|\bin\.\s*\[|dimensions?\s+(?:are\s+)?in\s+in", t, re.I)) and not \
        re.search(r"(?:dimensions?|maße|quote|cotes)[^\n]{0,30}\bmm\b", t, re.I)
    raw = [(m.start(), m.end(), m.group(1)) for m in _NUM.finditer(t)]
    out, skip = [], set()
    for i, (a, b, s) in enumerate(raw):
        if i in skip:
            continue
        v = _f(s)
        if v <= 0:
            continue
        # the next number in brackets: a dual unit?
        if i + 1 < len(raw):
            a2, b2, s2 = raw[i + 1]
            gap = t[b:a2]
            if re.fullmatch(r"\s*[\[(]\s*", gap):
                v2 = _f(s2)
                if v2 > 0 and abs(v * 25.4 - v2) <= 0.02 * v2 + 0.02:      # inch [mm]
                    v, skip = v2, skip | {i + 1}
                elif v2 > 0 and abs(v2 * 25.4 - v) <= 0.02 * v + 0.02:    # mm [inch]
                    skip = skip | {i + 1}
                elif inch_doc and s.startswith(".") and v < 2:
                    v *= 25.4
            elif inch_doc and s.startswith(".") and v < 2:
                v *= 25.4
        elif inch_doc and s.startswith(".") and v < 2:
            v *= 25.4
        before, after = t[max(0, a - 40):a], t[b:b + 25]
        dia = bool(re.search(DIA + r"\s*$", before, re.I))
        four = bool(re.search(r"(?:\b4\s*[x×X-]\s*|\b4\s*(?:holes?|fori|bohrungen)\s*)" + DIA + r"?\s*$", before, re.I)) or \
            bool(re.match(r"\s*(?:\[[^\]]*\]\s*)?(?:thru|typ\.?\s*4|\(4\)|x\s*4|4\s*pl|4\s*places)", after, re.I))
        out.append(Number(round(v, 3), a, before, after, dia, four))
    return out


def _labelled(nums: list[Number], key: str, lo: float, hi: float) -> Number | None:
    """The first number in range that has the word of `key` just before it (same line) or just after it."""
    w = re.compile(WORDS[key], re.I)
    for n in nums:
        if lo <= n.v <= hi:
            line_before = n.before.split("\n")[-1]
            if w.search(line_before[-28:]) or w.search(n.after.split("\n")[0][:18]):
                return n
    return None


def _screw(text: str) -> str | None:
    m = re.search(r"\b(?:#\s*)?(4-40|2-56)\b", text)
    if m:
        return f"{m.group(1)} UNC"
    m = re.search(r"\bM\s?(2[.,]5|2|3|4)(?![\d.,])", text)
    if m:
        return "M" + m.group(1).replace(",", ".")
    return None


def extract(text: str, connector: str = "N") -> dict[str, Found]:
    """Dimensions found in the text of a datasheet; keys of KEYS, missing when not found."""
    rg = RANGES.get(connector, RANGES["N"])
    nums = numbers(text)
    found: dict[str, Found] = {}

    def put(k, n, how, sure):
        found[k] = Found(n.v if isinstance(n, Number) else n, how, sure)

    # 1. a word next to the number
    for k in ("flange", "spacing", "ptfe_diam", "pin_diam"):
        n = _labelled(nums, k, *rg[k])
        if n is not None:
            put(k, n, "scritto accanto alla quota", True)
    # 2. the 4 fixing holes: «4x Ø3.3», «Ø .102 THRU 4 PL»
    holes = [n for n in nums if n.four and rg["fix_hole"][0] <= n.v <= rg["fix_hole"][1]]
    if holes:
        put("fix_hole", holes[0], "foro con «4x» o «4 fori»", True)
    else:
        n = _labelled(nums, "fix_hole", *rg["fix_hole"])
        if n is not None:
            put("fix_hole", n, "scritto accanto alla quota", True)
    # 3. flange side and holes spacing from the geometry: a pair with spacing ≈ 0.7 × side
    if "flange" not in found or "spacing" not in found:
        vals = sorted({n.v for n in nums if not n.dia})
        best = None
        for a in vals:
            if not rg["flange"][0] <= a <= rg["flange"][1]:
                continue
            if "flange" in found and abs(a - float(found["flange"].value)) > 1e-6:
                continue
            for b in vals:
                if not rg["spacing"][0] <= b <= rg["spacing"][1]:
                    continue
                if "spacing" in found and abs(b - float(found["spacing"].value)) > 1e-6:
                    continue
                r = b / a
                if RATIO[0] <= r <= RATIO[1]:
                    score = -abs(r - 0.71) - 0.3 * (sum(n.v == a for n in nums) + sum(n.v == b for n in nums) < 3)
                    if best is None or score > best[0]:
                        best = (score, a, b)
        if best is not None:
            if "flange" not in found:
                put("flange", best[1], "coppia lato/interasse tipica di una flangia a 4 fori", False)
            if "spacing" not in found:
                put("spacing", best[2], "coppia lato/interasse tipica di una flangia a 4 fori", False)
    # 4. diameters (Ø) in the range of the PTFE and of the pin, not the fixing holes
    hole_v = float(found["fix_hole"].value) if "fix_hole" in found else None
    dias = [n for n in nums if n.dia and n.v != hole_v]
    for k in ("ptfe_diam", "pin_diam"):
        if k in found:
            continue
        lo, hi = rg[k]
        if k == "pin_diam" and "ptfe_diam" in found:
            hi = min(hi, float(found["ptfe_diam"].value) - 0.5)
        c = [n for n in dias if lo <= n.v <= hi and not n.four]
        if k == "ptfe_diam":
            c = [n for n in c if n.v > (float(found["pin_diam"].value) + 0.5 if "pin_diam" in found else 0)]
        if c:
            pick = max(c, key=lambda n: n.v) if k == "ptfe_diam" else min(c, key=lambda n: abs(n.v - (1.27 if connector == "SMA" else 3.04)))
            put(k, pick, "diametro Ø nel campo tipico, da verificare", False)
    s = _screw(text)
    if s:
        put("screw", s, "filettatura scritta sul disegno", True)
    elif "fix_hole" in found:
        s = guess_screw(float(found["fix_hole"].value))
        if s:
            put("screw", s, "vite che passa nel foro di fissaggio", False)
    return found


def guess_screw(fix_hole: float) -> str | None:
    """The biggest metric screw that passes the clearance hole (≥ 0.15 mm of play)."""
    best = None
    for name, d in (("M2", 2.0), ("M2.5", 2.5), ("M3", 3.0), ("M4", 4.0)):
        if fix_hole >= d + 0.15:
            best = name
    return best


def read(data: bytes, name: str = "", connector: str = "N") -> tuple[dict[str, Found], str, str]:
    """Datasheet bytes → (found values, method, text read)."""
    text, method = text_of(data, name)
    return extract(text, connector), method, text


def check(found: dict[str, Found]) -> list[str]:
    """Consistency of what was found (holes inside the flange, pin inside the PTFE)."""
    out = []
    g = {k: float(v.value) for k, v in found.items() if k != "screw"}
    if "flange" in g and "spacing" in g and "fix_hole" in g and g["spacing"] / 2 + g["fix_hole"] / 2 > g["flange"] / 2:
        out.append("i fori di fissaggio escono dalla flangia: controlla lato e interasse")
    if "pin_diam" in g and "ptfe_diam" in g and g["pin_diam"] >= g["ptfe_diam"]:
        out.append("il pin risulta più grosso del PTFE: controlla i due diametri")
    if "spacing" in g and "ptfe_diam" in g and "fix_hole" in g and \
            g["spacing"] / math.sqrt(2) - g["fix_hole"] / 2 < g["ptfe_diam"] / 2:
        out.append("i fori di fissaggio toccano il foro centrale: controlla le quote")
    return out
