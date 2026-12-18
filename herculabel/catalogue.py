"""The catalogue: scrolls and their scans, zones (one source on one scroll), provenance categories, and the 3D Ink
Detection Prize rule. It is read from catalogue.json (shipped with the data and with this package)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent


def load(path=None) -> dict:
    """The catalogue: `path` (a catalogue.json, or a data folder holding one), else the copy shipped with the package."""
    p = Path(path) if path is not None else HERE / "catalogue.json"
    if p.is_dir():
        p = p / "catalogue.json"
    return json.loads(p.read_text())


def zone(cat: dict, zid: str) -> dict:
    for z in cat["zones"]:
        if z["id"] == zid:
            return z
    raise KeyError(f"unknown zone {zid!r}")


def reserved_floor(cat: dict, scroll: str) -> Optional[int]:
    """First slice of the reserved top third of a Grand Prize volume, floor(2Z/3); None off the Grand Prize list."""
    v = cat["volumes"][scroll]
    if not v["gp"]:
        return None
    if v["z_size"] is None:
        raise ValueError(f"{scroll}: Grand Prize volume with no recorded z size")
    return (2 * int(v["z_size"])) // 3


def prize_guard_z(cat: dict, scroll: str, margin: Optional[int] = None) -> Optional[int]:
    """Every point allowed for the 3D prize on this scroll lies strictly below this slice; None: no limit."""
    f = reserved_floor(cat, scroll)
    m = cat.get("prize_guard_margin_vx", 512) if margin is None else margin
    return None if f is None else f - int(m)
