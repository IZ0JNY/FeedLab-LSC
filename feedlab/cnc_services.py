# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""FeedLab LSCX: online workshops suggested next to the cost estimate (links only: FeedLab sends nothing).

The LSC feeds are mostly sheet metal (laser-cut blanks, bent or rolled) plus tubes faced on the lathe, so the list
has three groups: laser cutting and bending of sheet, CNC turning and milling (tubes, flanges), 3D printing.
Every service takes the files online and computes the price at the upload, or at least quotes online (Ivan,
2026-12-04: only online services, Asia / Europe / USA; Italy is inside Europe). Checked on 2026-12-05 on each
site; the sites change: update the list when a link dies. Rolling and seam welding are rarely priced instantly:
the caption says so.
"""
from __future__ import annotations

REGIONS = [("asia", "Asia", "Asia"), ("eu", "Europa", "Europe"), ("na", "USA", "USA")]

# what the workshop does: (key, Italian title, English title)
PROCESSES = [
    ("sheet", "Taglio laser e piegatura della lamiera (fondo, anelli, cono, setti)",
     "Laser cutting and bending of sheet (backshort, rings, cone, septa)"),
    ("cnc", "Tornitura e fresatura CNC (tubi, flange)", "CNC turning and milling (tubes, flanges)"),
    ("print", "Stampa 3D (da metallizzare dopo)", "3D printing (to be metallised afterwards)"),
]

# (name, url, city, country IT, country EN, region, process, marketplace = network of many workshops)
SHEET = [
    ("Laserhub", "https://laserhub.com/", "Stuttgart", "Germania", "Germany", "eu", "sheet", True),
    ("247TailorSteel", "https://www.247tailorsteel.com/en", "Varsseveld", "Paesi Bassi", "Netherlands", "eu", "sheet", False),
    ("LaserBoost", "https://www.laserboost.com/", "Madrid", "Spagna", "Spain", "eu", "sheet", False),
    ("Fractory", "https://fractory.com/", "Manchester", "Regno Unito", "United Kingdom", "eu", "sheet", True),
    ("Laserbend3D", "https://laserbend3d.it/", "Torre Annunziata (NA)", "Italia", "Italy", "eu", "sheet", False),
    ("LaserMio", "https://www.lasermio.com/", "Montecchio Maggiore (VI)", "Italia", "Italy", "eu", "sheet", False),
    ("Xometry Europe", "https://xometry.eu/en/laser-cutting/", "Hohenbrunn (München)", "Germania", "Germany", "eu", "sheet", True),
    ("Protolabs Network", "https://www.hubs.com/sheet-metal-fabrication/", "Amsterdam", "Paesi Bassi", "Netherlands", "eu", "sheet", True),
    ("SendCutSend", "https://sendcutsend.com/", "Reno (NV)", "USA", "USA", "na", "sheet", False),
    ("OSH Cut", "https://oshcut.com/", "Spanish Fork (UT)", "USA", "USA", "na", "sheet", False),
    ("Xometry", "https://www.xometry.com/manufacturing/capabilities/sheet-metal-fabrication", "Maryland", "USA", "USA", "na", "sheet", True),
    ("Protolabs", "https://www.protolabs.com/services/sheet-metal-fabrication/", "Maple Plain (MN)", "USA", "USA", "na", "sheet", False),
    ("RapidDirect", "https://www.rapiddirect.com/services/sheet-metal-fabrication/", "Shenzhen", "Cina", "China", "asia", "sheet", False),
    ("JLCCNC", "https://jlccnc.com/sheet-metal-fabrication", "Shenzhen", "Cina", "China", "asia", "sheet", False),
    ("PCBWay", "https://www.pcbway.com/rapid-prototyping/sheet-metal/", "Hangzhou", "Cina", "China", "asia", "sheet", False),
    ("meviy (MISUMI)", "https://meviy-eu.com/sheet-metal-fabrication/manufacturing/", "Tokyo", "Giappone", "Japan", "asia", "sheet", False),
]

# CNC machining: the same list as FeedLab (checked 2026-12-04)
CNC = [
    ("Weerg", "https://www.weerg.com/", "Gaggio di Marcon (VE)", "Italia", "Italy", "eu", "cnc", False),
    ("Xometry Europe", "https://xometry.eu/en/", "Hohenbrunn (München)", "Germania", "Germany", "eu", "cnc", True),
    ("Protolabs", "https://www.protolabs.com/it-it/servizi/lavorazione-cnc/", "Putzbrunn (München)", "Germania", "Germany", "eu", "cnc", False),
    ("Protolabs Network", "https://www.hubs.com/cnc-machining-service", "Amsterdam", "Paesi Bassi", "Netherlands", "eu", "cnc", True),
    ("Laserhub", "https://laserhub.com/cnc/fraesteile/", "Stuttgart", "Germania", "Germany", "eu", "cnc", True),
    ("InstaWerk", "https://instawerk.com/", "Stuttgart", "Germania", "Germany", "eu", "cnc", True),
    ("MakerVerse", "https://www.makerverse.com/", "Berlin", "Germania", "Germany", "eu", "cnc", True),
    ("Craftcloud", "https://craftcloud3d.com/en/lp/cnc-machining-services", "München", "Germania", "Germany", "eu", "cnc", True),
    ("PartQuote", "https://partquote.eu/en", "", "Paesi Bassi", "Netherlands", "eu", "cnc", False),
    ("Prodimode", "https://prodimode.com/cnc-machining-in-portugal-porto/", "Porto", "Portogallo", "Portugal", "eu", "cnc", False),
    ("Fractory", "https://fractory.com/", "Manchester", "Regno Unito", "United Kingdom", "eu", "cnc", True),
    ("Xometry", "https://www.xometry.com/manufacturing/cnc-machining-service", "Maryland", "USA", "USA", "na", "cnc", True),
    ("Protolabs", "https://www.protolabs.com/", "Maple Plain (MN)", "USA", "USA", "na", "cnc", False),
    ("Fictiv", "https://www.fictiv.com/capabilities/cnc-machining-services", "California", "USA", "USA", "na", "cnc", True),
    ("SendCutSend", "https://sendcutsend.com/services/cnc-machining/", "Reno (NV)", "USA", "USA", "na", "cnc", False),
    ("eMachineShop", "https://www.emachineshop.com/cnc-machining-services/", "Mahwah (NJ)", "USA", "USA", "na", "cnc", False),
    ("PartsBadger", "https://parts-badger.com/", "Cedarburg (WI)", "USA", "USA", "na", "cnc", False),
    ("Quickparts", "https://quickparts.com/", "", "USA", "USA", "na", "cnc", False),
    ("Prototek", "https://prototek.com/", "Contoocook (NH)", "USA", "USA", "na", "cnc", False),
    ("JLCCNC", "https://jlccnc.com/", "Shenzhen", "Cina", "China", "asia", "cnc", False),
    ("PCBWay", "https://www.pcbway.com/rapid-prototyping/CNC-machining/", "Hangzhou", "Cina", "China", "asia", "cnc", False),
    ("RapidDirect", "https://www.rapiddirect.com/services/cnc-machining/", "Shenzhen", "Cina", "China", "asia", "cnc", False),
    ("meviy (MISUMI)", "https://meviy.misumi-ec.com/en_gb-gb/pages/products/cnc-milling", "Tokyo", "Giappone", "Japan", "asia", "cnc", False),
]

PRINT = [
    ("Weerg", "https://www.weerg.com/", "Gaggio di Marcon (VE)", "Italia", "Italy", "eu", "print", False),
    ("Craftcloud", "https://craftcloud3d.com/", "München", "Germania", "Germany", "eu", "print", True),
    ("Xometry", "https://www.xometry.com/", "Maryland", "USA", "USA", "na", "print", True),
    ("JLC3DP", "https://jlc3dp.com/", "Shenzhen", "Cina", "China", "asia", "print", False),
]

SERVICES = SHEET + CNC + PRINT


def by_region(region: str, lang: str = "it", process: str | None = None) -> list[tuple]:
    """Services of a region (and of a process), sorted by country (in the shown language) and then by name."""
    return sorted((s for s in SERVICES if s[5] == region and (process is None or s[6] == process)),
                  key=lambda s: ((s[4] if lang == "en" else s[3]).lower(), s[0].lower()))


def line(s: tuple, lang: str = "it") -> str:
    """Markdown line: «[Name](url) — City, Country» (+ «network of workshops» for the marketplaces)."""
    name, url, city, c_it, c_en, _reg, _proc, market = s
    country = c_en if lang == "en" else c_it
    where = f"{city}, {country}" if city else country
    tag = (" · " + ("network of workshops" if lang == "en" else "rete di officine")) if market else ""
    return f"[{name}]({url}) — {where}{tag}"
