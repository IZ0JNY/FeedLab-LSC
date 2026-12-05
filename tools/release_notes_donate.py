"""Add the «buy me a coffee» PayPal buttons (sponsor tiers) at the end of release notes.

Tiers and texts come from feedlab/donate.py (loaded by path: the release runner has no numpy). The PayPal
account is donate.DEFAULT_ACCOUNT, or the PAYPAL_ACCOUNT environment variable (repository variable) when set. Running it again replaces the section instead of adding a second one.
Usage: python3 tools/release_notes_donate.py NOTES.md > notes.md
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from urllib.parse import quote

_spec = importlib.util.spec_from_file_location("feedlab_donate", Path(__file__).resolve().parent.parent / "feedlab" / "donate.py")
donate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(donate)

MARK = "<!-- feedlab-donate -->"


def badges(account: str) -> str:
    """One row of small bilingual buttons with the amount: «Alluminio · Aluminium 5 €» … «Platino · Platinum»"""
    out = []
    for it, en, colour, amount in donate.TIERS:
        label = f"{it} · {en} {amount} €" if amount else f"{it} · {en}"
        img = f"https://img.shields.io/badge/{quote(label, safe='')}-{colour.lstrip('#')}?logo=paypal&logoColor=white"
        out.append(f"[![Sponsor {label}]({img})]({donate.url(amount, account)})")
    return " ".join(out)


def donate_section(account: str) -> str:
    return (f"{MARK}\n---\n\n### 💙 Sostieni FeedLab LSCX / Support FeedLab LSCX\n\n"
            f"{donate.TEXT_IT}  \n*{donate.TEXT_EN}*\n\n{badges(account)}\n")


def with_donate(notes: str, account: str) -> str:
    """Notes with the donation section after the newest version (the notes hold the whole history)."""
    if MARK in notes:                             # remove a section added before
        head, _sep, rest = notes.partition(MARK)
        nxt = rest.find("\n## ")
        notes = head.rstrip() + ("\n\n" + rest[nxt + 1:] if nxt >= 0 else "")
    notes = notes.rstrip()
    if not account:
        return notes + "\n"
    nxt = notes.find("\n## ", 1)
    if nxt < 0:
        return notes + "\n\n" + donate_section(account)
    newest = notes[:nxt].rstrip()
    if newest.endswith("---"):
        newest = newest[:-3].rstrip()
    return newest + "\n\n" + donate_section(account) + "\n---\n" + notes[nxt:]


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    sys.stdout.write(with_donate(text, os.environ.get("PAYPAL_ACCOUNT", "").strip() or donate.DEFAULT_ACCOUNT))
