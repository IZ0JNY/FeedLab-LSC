"""FeedLab LSCX: one working elevation for the whole app (Ivan, 2026-12-05: «come visualizziamo nel 3D l'elevazione?
Per permettere di modificarla»). It lives in the project's scenario (lab_scenario["elev_deg"], saved with the
project) and every widget that shows it (the 3D dish + feed slider, the Laboratory scenario, the dish inputs of
the openEMS results) follows it: each widget is set from it just before it is drawn and writes it back when the
user moves it (on_change), so moving one moves all."""
from __future__ import annotations

DEFAULT_DEG = 30.0


def get(S) -> float:
    sc = S.get("lab_scenario") or {}
    try:
        return float(min(max(float(sc.get("elev_deg", DEFAULT_DEG)), 0.0), 90.0))
    except (TypeError, ValueError):
        return DEFAULT_DEG


def put(S, value: float) -> None:
    sc = dict(S.get("lab_scenario") or {})
    sc["elev_deg"] = float(min(max(float(value), 0.0), 90.0))
    S["lab_scenario"] = sc


def prime(S, key: str, lo: int = 0, hi: int = 90) -> None:
    """Before drawing the widget `key`: give it the working elevation (whole degrees, within its range)."""
    v = int(round(min(max(get(S), lo), hi)))
    if S.get(key) != v:
        S[key] = v


def changed(S, key: str) -> None:
    """on_change of a widget that shows the elevation: it becomes the working elevation."""
    if S.get(key) is not None:
        put(S, S[key])

