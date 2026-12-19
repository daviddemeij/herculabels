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


def is_grand_prize(cat: dict, scroll: str) -> bool:
    """On the Grand Prize list: either the volume says so or the catalogue's list names the scroll (a volume entry can
    never take a listed scroll off the list)."""
    v = cat["volumes"].get(scroll, {})
    return bool(v.get("gp")) or scroll in cat.get("grand_prize_scrolls", [])


def basis(z: dict):
    """How a zone's reserved_model "no" stands: "documented", or "inferred" when its evidence marks a reasoned step
    with [inferred]; None when the zone is not "no"."""
    if z.get("reserved_model") != "no":
        return None
    return "inferred" if "[inferred" in (z.get("reserved_model_evidence") or "") else "documented"


def reserved_floor(cat: dict, scroll: str) -> Optional[int]:
    """First slice of the reserved top third of a Grand Prize volume, floor(2Z/3); None off the Grand Prize list."""
    v = cat["volumes"][scroll]
    if not is_grand_prize(cat, scroll):
        return None
    if v["z_size"] is None:
        raise ValueError(f"{scroll}: Grand Prize volume with no recorded z size")
    return (2 * int(v["z_size"])) // 3


def prize_guard_z(cat: dict, scroll: str, margin: Optional[int] = None) -> Optional[int]:
    """Every point allowed for the 3D prize on this scroll lies strictly below this slice; None: no limit."""
    f = reserved_floor(cat, scroll)
    m = cat.get("prize_guard_margin_vx", 512) if margin is None else margin
    return None if f is None else f - int(m)


RESERVED_MODEL = ("no", "not recorded", "yes")


def catalogue_problems(cat: dict) -> list:
    """What a zone of the catalogue lacks for the library to state its facts: one line per problem, empty when the
    catalogue is complete. Run on every pull request that changes catalogue.json."""
    out, seen = [], set()
    cats = set(cat["categories"])
    for z in cat["zones"]:
        zid = z.get("id") or "?"
        if zid in seen:
            out.append(f"{zid}: the id is used twice")
        seen.add(zid)
        if z.get("scroll") not in cat["volumes"]:
            out.append(f"{zid}: scroll {z.get('scroll')!r} has no catalogued scan (catalogue 'volumes')")
        if not str(z.get("winners") or "").strip():
            out.append(f"{zid}: no authors ('winners'): the library names who made every label")
        if not z.get("categories") or set(z["categories"]) - cats:
            out.append(f"{zid}: categories {z.get('categories')} must be among {sorted(cats)}")
        if not str(z.get("licence") or "").strip():
            out.append(f"{zid}: no licence")
        if not z.get("urls"):
            out.append(f"{zid}: no urls: where the labels were published")
        if z.get("reserved_model") not in RESERVED_MODEL:
            out.append(f"{zid}: reserved_model must be one of {RESERVED_MODEL}, with its evidence")
        elif z["reserved_model"] != "not recorded" and not str(z.get("reserved_model_evidence") or "").strip():
            out.append(f"{zid}: reserved_model {z['reserved_model']!r} needs its evidence")
    return out
