"""«Sostieni FeedLab LSCX»: PayPal donation box and buttons (free amount + sponsor tiers named after feed metals).

Used by the Credits window and by tools/release_notes_donate.py (which loads this file directly, so it must
import only the standard library). The PayPal account is DEFAULT_ACCOUNT; the FEEDLAB_PAYPAL environment variable
or feedlab/paypal.txt (written by the release build from the PAYPAL_ACCOUNT repository variable) override it.
"""
from __future__ import annotations

import html
import os
from pathlib import Path
from urllib.parse import urlencode

# (Italian label, English label, colour, amount in EUR — shown on the buttons since 1.1.0; None = free amount)
TIERS = [("Alluminio", "Aluminium", "#8a949c", 5),
         ("Ottone", "Brass", "#b5952f", 10),
         ("Rame", "Copper", "#b87333", 20),
         ("Argento", "Silver", "#7d8a99", 50),
         ("Oro", "Gold", "#c9a227", 100),
         ("Platino", "Platinum", "#5f6b78", None)]      # for whoever wants to give more
TEXT_IT = ("FeedLab LSCX è il frutto di centinaia di ore di progettazione e sviluppo. Se lo usi e lo apprezzi, "
           "considera una piccola donazione per il suo continuo sviluppo. FeedLab LSCX te ne sarà grato!")
TEXT_EN = ("FeedLab LSCX is the result of hundreds of hours of design and development. If you use it and find it "
           "useful, please consider a small donation towards its continued development. FeedLab LSCX will be grateful!")
# the big button of the Credits box: PayPal page without an amount (Ivan, 1.1.0)
BUTTON_IT = "Dona con PayPal"
BUTTON_EN = "Donate with PayPal"
FREE_LEVEL_IT = "Offerta libera"
FREE_LEVEL_EN = "Any amount"
TITLE_IT = "Sostieni FeedLab LSCX"
TITLE_EN = "Support FeedLab LSCX"
TIERS_IT = "Scegli il livello, poi premi il pulsante:"
TIERS_EN = "Choose a level, then press the button:"


# list of the sponsors, kept only on GitHub (Ivan, 1.0.1): updated without releasing a new version
SPONSORS_URL = "https://github.com/IZ0JNY/FeedLab-LSC/blob/main/SPONSORS.md"


# Ivan's PayPal account (Ivan, 2026-12-05: the box must show up without setting anything on GitHub). FEEDLAB_PAYPAL
# or feedlab/paypal.txt (written by the build from the PAYPAL_ACCOUNT repository variable) still override it.
DEFAULT_ACCOUNT = "ivan.decesaris@gmail.com"


def account() -> str:
    acc = os.environ.get("FEEDLAB_PAYPAL", "").strip()
    if not acc:
        try:
            acc = Path(__file__).with_name("paypal.txt").read_text(encoding="utf-8").strip()
        except OSError:
            acc = ""
    return acc or DEFAULT_ACCOUNT


def url(amount: int | None, acc: str | None = None) -> str:
    acc = account() if acc is None else acc
    if not acc:
        return ""
    q = {"business": acc, "amount": amount, "currency_code": "EUR", "item_name": "FeedLab LSCX"}
    return "https://www.paypal.com/donate/?" + urlencode({k: v for k, v in q.items() if v is not None})


def tier_label(it: str, en: str, amount: int | None, lang: str = "it") -> str:
    """«Alluminio 5 €» / «Aluminium €5»; Platinum: free amount (amounts shown since 1.1.0, Ivan)."""
    if lang == "en":
        return f"{en} €{amount}" if amount else f"{en} (any amount)"
    return f"{it} {amount} €" if amount else f"{it} (importo libero)"


def buttons_html(lang: str = "it", acc: str | None = None, free: bool = True) -> str:
    """One row of small buttons with their amounts; '' without a PayPal account. free=False leaves out the
    free-amount tier (Platinum), already covered by the big button of the Credits box (Ivan, 1.1.0)."""
    acc = account() if acc is None else acc
    if not acc:
        return ""
    style = ("display:inline-block;margin:0 4px 4px 0;padding:1px 9px;border-radius:4px;color:#fff;"
             "font-size:0.8rem;line-height:1.6;text-decoration:none;white-space:nowrap;background:")
    return "".join(f'<a href="{html.escape(url(a, acc))}" target="_blank" rel="noopener" style="{style}{c}">'
                   f'☕ {html.escape(tier_label(it, en, a, lang))}</a>' for it, en, c, a in TIERS if free or a)


# metal colours of the little feeds drawn on the levels (body, edge)
METAL = {"Alluminio": ("#c3cad1", "#6f7983"), "Ottone": ("#d9b44a", "#8a6a14"), "Rame": ("#cd7a42", "#7a3d14"),
         "Argento": ("#e6eaee", "#8a96a2"), "Oro": ("#f2c531", "#a07400"), "Platino": ("#a9b2bc", "#4f5a66")}


def levels(lang: str = "it") -> list[tuple[str, str, str, int | None]]:
    """Choices of the Credits box, one coloured feed each: (Italian metal, metal name, amount text, amount).
    Platinum is the free amount (Ivan, 1.1.0) and is the default."""
    free = FREE_LEVEL_EN.lower() if lang == "en" else FREE_LEVEL_IT.lower()
    return [(it, en if lang == "en" else it, (f"€{a}" if lang == "en" else f"{a} €") if a else free, a)
            for it, en, _c, a in TIERS]


def button_label(name: str, amount: str, lang: str = "it") -> str:
    """«💳 Dona con PayPal (Oro, 100 €)» — the big button shows the chosen level."""
    return f"💳 {BUTTON_EN if lang == 'en' else BUTTON_IT} ({name}, {amount})"


def feed_svg(metal: str, selected: bool = False, size: int = 64) -> str:
    """Little horn feed (flare, waveguide neck, flange) in the metal of the level; plain fills only (the
    Streamlit markdown sanitizer drops SVG gradients)."""
    body, edge = METAL[metal]
    ring = (f'<rect x="1.5" y="1.5" width="61" height="61" rx="10" fill="none" stroke="#0070ba" stroke-width="3"/>'
            if selected else "")
    sh = 'fill="#000" opacity="0.18"'          # shaded left half, for a metallic look
    hl = 'fill="#fff" opacity="0.35"'          # highlight stripe
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 64 64">{ring}'
            f'<path d="M9 9 H55 L40 35 H24 Z" fill="{body}" stroke="{edge}" stroke-width="1.5"/>'
            f'<path d="M9 9 H22 L28 35 H24 Z" {sh}/><path d="M36 9 H42 L35 35 H33 Z" {hl}/>'
            f'<ellipse cx="32" cy="9" rx="23" ry="3.5" fill="#33383d" stroke="{edge}" stroke-width="1.2"/>'
            f'<rect x="25" y="35" width="14" height="13" fill="{body}" stroke="{edge}" stroke-width="1.5"/>'
            f'<rect x="25" y="35" width="4" height="13" {sh}/>'
            f'<rect x="16" y="48" width="32" height="7" rx="1.5" fill="{body}" stroke="{edge}" stroke-width="1.5"/>'
            f'<rect x="16" y="48" width="8" height="7" {sh}/></svg>')


BOX_CSS = """<style>
.st-key-{key} {{max-width:820px;border:2px solid #0070ba;border-radius:10px;background:#eef6fc;padding:10px 16px 6px 16px;}}
.st-key-{key} p {{color:#1c2b36;}}
.st-key-{key} a[data-testid="stBaseLinkButton-primary"] {{background:#0070ba;border-color:#0070ba;color:#fff;
  border-radius:22px;padding:6px 22px;font-weight:700;box-shadow:0 2px 5px rgba(0,0,0,.25);}}
.st-key-{key} a[data-testid="stBaseLinkButton-primary"] p {{color:#fff;font-size:1.05rem;font-weight:700;}}
.st-key-{key} button {{padding:2px 4px;min-height:0;}}
.st-key-{key} button p {{font-size:0.8rem;white-space:nowrap;}}
.st-key-{key} button[data-testid="stBaseButton-primary"] {{background:#0070ba;border-color:#0070ba;}}
.st-key-{key} button[data-testid="stBaseButton-primary"] p {{color:#fff;}}
.st-key-{key} .feedlab-feed {{text-align:center;}}
.st-key-{key} .feedlab-feed div {{font-size:0.8rem;color:#1c2b36;line-height:1.2;margin-top:2px;white-space:nowrap;}}
</style>"""
