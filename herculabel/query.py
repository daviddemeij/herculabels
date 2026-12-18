"""Load rows from a Herculabel data folder (the Hugging Face dataset, or a copy of it) with the user's own choices."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from . import catalogue as C
from .records import SCHEMA, STOS_COLUMNS


def files(root, cat: Optional[dict] = None, scroll: Optional[str] = None, zones: Optional[Iterable[str]] = None,
          exclude_held_out: bool = False, exclude_overlapping: Optional[Iterable[str]] = None,
          min_overlap_share: float = 0.0) -> list:
    """The file entries of the catalogue that pass the choices. exclude_held_out: drop zones someone holds out of their
    training (`held_out_by`) or that are the organisers' validation part (`team_split`). exclude_overlapping: drop files
    lying on the papyrus of these zones (a share of points within 4 voxels above `min_overlap_share`)."""
    cat = cat or C.load(root)
    zmap = {z["id"]: z for z in cat["zones"]}
    zones = set(zones) if zones is not None else None
    avoid = set(exclude_overlapping or [])
    out = []
    for f in cat["files"]:
        z = zmap[f["zone"]]
        if scroll and z["scroll"] != scroll:
            continue
        if zones is not None and f["zone"] not in zones:
            continue
        if exclude_held_out and (z.get("held_out_by") or z.get("team_split") == "validation"):
            continue
        if avoid and any(o["zone"] in avoid and o["share_of_points_within_4vx"] > min_overlap_share
                         for o in f.get("overlaps", [])):
            continue
        out.append(f)
    return out


def load(root, scroll: Optional[str] = None, zones: Optional[Iterable[str]] = None,
         categories: Optional[Iterable[str]] = None, prize_3d: Optional[bool] = None, exclude_held_out: bool = False,
         exclude_overlapping: Optional[Iterable[str]] = None, min_overlap_share: float = 0.0,
         documented_only: bool = False) -> pa.Table:
    """Rows of the chosen files, filtered by category and by the 3D-prize flag (None: both). documented_only: keep only
    zones whose clean model chain is documented (reserved_model_basis "documented"), not inferred."""
    root = Path(root)
    cat = C.load(root)
    if documented_only:
        ok = {z["id"] for z in cat["zones"] if (z.get("reserved_model_basis") or C.basis(z)) == "documented"}
        zones = ok if zones is None else set(zones) & ok
    tables = [pq.read_table(root / f["path"]) for f in files(root, cat, scroll, zones, exclude_held_out,
                                                              exclude_overlapping, min_overlap_share)]
    t = pa.concat_tables([x.select(SCHEMA.names).cast(SCHEMA) for x in tables]) if tables else SCHEMA.empty_table()
    if categories is not None:
        t = t.filter(pc.is_in(t.column("category"), pa.array(list(categories), pa.string())))
    if prize_3d is not None:
        t = t.filter(pc.equal(t.column("prize_3d"), prize_3d))
    return t


def to_stos(table: pa.Table, out) -> Path:
    """Write the rows in the exact schema of the team's stos labels (scroll, scribble_id, label, grown, parent_id,
    points_zyx), ready for `python -m vesuvius.ink_detection.stos.train`. Rows with the labels stos reads are written
    (ink; no_ink, verso, verso_fibre and air as negatives); `unlabelled` rows are left out."""
    t = table.filter(pc.is_in(table.column("label"), pa.array(["ink", "no_ink", "verso", "verso_fibre", "air"])))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(t.select(STOS_COLUMNS), out)
    return out
