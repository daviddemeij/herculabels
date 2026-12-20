"""Load rows from a HercuLabels data folder (the Hugging Face dataset, or a copy of it) with the user's own choices."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, Optional

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from . import catalogue as C
from . import reviews as W
from . import versions as V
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
         documented_only: bool = False, one_per_place: bool = False,
         prefer: Optional[Iterable[str]] = None, versions: Optional[Dict[str, int]] = None, seen: bool = False,
         reviewers: Optional[Iterable[str]] = None, by_construction: bool = False) -> pa.Table:
    """Rows of the chosen files, filtered by category and by the 3D-prize flag (None: both). documented_only: keep only
    zones whose clean model chain is documented (reserved_model_basis "documented"), not inferred. one_per_place: where
    several sources annotate the same papyrus, keep one (the zones in `prefer` first; see `one_per_place`).
    versions: annotation id -> version to read (the latest elsewhere); every row carries `annotation`,
    `annotation_version` and `geometry_version` (see `versions_read`). seen: keep only annotations with a review at the
    version read and, in them, only the ink points on pieces judged ink_seen (the latest verdict per piece among
    `reviewers`, all reviewers by default); a polyline cut by an unseen piece becomes several rows; no_ink rows stay.
    by_construction: with seen, also keep pieces marked by_construction (labels a reader was trained on, never checked
    by eye: their shapes may be blobs)."""
    root = Path(root)
    cat = C.load(root)
    if documented_only:
        ok = {z["id"] for z in cat["zones"] if (z.get("reserved_model_basis") or C.basis(z)) == "documented"}
        zones = ok if zones is None else set(zones) & ok
    vs = V.load(root)
    aid_of = V.ids(cat)
    pins = dict(versions or {})
    for aid, n in pins.items():
        V.entry(vs, aid, n)                              # KeyError for an unknown annotation or version
    tables = []
    for f in files(root, cat, scroll, zones, exclude_held_out, exclude_overlapping, min_overlap_share):
        aid = aid_of[f["path"]]
        e = V.entry(vs, aid, pins.get(aid))
        x = pq.read_table(root / e["files"]["rows"]["path"]).select(SCHEMA.names).cast(SCHEMA)
        if seen:
            x = _seen_only(root, vs, aid, e, x, reviewers, by_construction)
            if x is None:
                continue
        n = x.num_rows
        x = x.append_column("annotation", pa.array([aid] * n, pa.string()))
        x = x.append_column("annotation_version", pa.array([e["version"]] * n, pa.int32()))
        x = x.append_column("geometry_version", pa.array([e.get("geometry_version")] * n, pa.int32()))
        tables.append(x)
    t = pa.concat_tables(tables) if tables else _with_version_columns(SCHEMA.empty_table())
    if categories is not None:
        t = t.filter(pc.is_in(t.column("category"), pa.array(list(categories), pa.string())))
    if prize_3d is not None:
        t = t.filter(pc.equal(t.column("prize_3d"), prize_3d))
    if one_per_place:
        t = _keep_one_per_place(t, prefer)
    return t


def _with_version_columns(t: pa.Table) -> pa.Table:
    return (t.append_column("annotation", pa.array([], pa.string()))
             .append_column("annotation_version", pa.array([], pa.int32()))
             .append_column("geometry_version", pa.array([], pa.int32())))


def _seen_only(root: Path, vs: dict, aid: str, e: dict, t: pa.Table, reviewers,
               by_construction: bool = False) -> Optional[pa.Table]:
    """The rows of one annotation with ink kept only on pieces seen; None when it has no review at this version."""
    import numpy as np
    lines = W.read(root, vs, aid, e["version"])
    if not lines or "pieces" not in e["files"]:
        return None
    good = W.seen_pieces(lines, reviewers, by_construction)
    pcs = pq.read_table(root / e["files"]["pieces"]["path"])
    keep_pt = {}
    for r, k, p in zip(pcs.column("row").to_pylist(), pcs.column("point").to_pylist(), pcs.column("piece").to_pylist()):
        keep_pt.setdefault(r, {})[k] = p in good
    out = []
    cols = t.to_pylist()
    for i, row in enumerate(cols):
        if row["label"] != "ink":
            out.append(row)
            continue
        flags = keep_pt.get(i, {})
        ok = np.array([flags.get(k, False) for k in range(len(row["points_zyx"]))], bool)
        edges = np.flatnonzero(np.diff(np.concatenate([[0], ok.astype(np.int8), [0]])))
        for a, b in zip(edges[::2], edges[1::2]):
            out.append(dict(row, points_zyx=row["points_zyx"][a:b],
                            normals_zyx=row["normals_zyx"][a:b] if row["normals_zyx"] else row["normals_zyx"]))
    return pa.Table.from_pylist(out, schema=SCHEMA)


def versions_read(table: pa.Table) -> Dict[str, int]:
    """Annotation id -> version, for every annotation present in loaded rows: what a training records."""
    out = {}
    for a, n in zip(table.column("annotation").to_pylist(), table.column("annotation_version").to_pylist()):
        out[a] = n
    return dict(sorted(out.items()))


# Default preference where several sources annotate the same papyrus: ink drawn on a fine scan, where the letters are
# legible, first; then what a person drew or read on the 9 um scan; what a program placed last. `prefer` overrides it.
CATEGORY_ORDER = ("fine_scan_transfer", "hand_strokes", "read_letters", "model_assisted_strokes", "raw_winner_map",
                  "model_labels")


def one_per_place(table: pa.Table, prefer: Optional[Iterable[str]] = None, near_vx: float = 4.0,
                  max_share: float = 0.5) -> pa.Table:
    """One annotation per place. Sources (zones) are taken in order: the zones named in `prefer` first, in that order,
    then the others by CATEGORY_ORDER of their rows and by zone id. A row is dropped when more than `max_share` of its
    points lie near the points of a source already kept on the same scroll ("near": in the same or a neighbouring cube of
    `near_vx` voxels, so within about near_vx to 2 near_vx). Rows of the same source never remove each other."""
    import numpy as np
    if table.num_rows == 0:
        return table
    prefer = list(prefer or [])
    zones = table.column("zone").to_pylist()
    cats = table.column("category").to_pylist()
    scrolls = table.column("scroll").to_pylist()
    pts = table.column("points_zyx").to_pylist()
    rank_cat = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    best = {}
    for z, c in zip(zones, cats):
        best[z] = min(best.get(z, len(rank_cat)), rank_cat.get(c, len(rank_cat)))
    order = sorted(set(zones), key=lambda z: (prefer.index(z) if z in prefer else len(prefer), best[z], z))
    keep = np.zeros(table.num_rows, bool)
    occupied = {}                                        # scroll -> sorted cube keys already kept
    shifts = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
    key = lambda q: ((q[:, 0] + 2) << 42) | ((q[:, 1] + 2) << 21) | (q[:, 2] + 2)   # cubes >= -1 after a shift
    zone_rows = {}
    for i, z in enumerate(zones):
        zone_rows.setdefault(z, []).append(i)
    for z in order:
        for scroll in sorted({scrolls[i] for i in zone_rows[z]}):
            rows = [i for i in zone_rows[z] if scrolls[i] == scroll]
            arrs = [np.asarray(pts[i], float).reshape(-1, 3) for i in rows]
            owner = np.concatenate([np.full(len(a), k) for k, a in enumerate(arrs)]) if arrs else np.zeros(0, int)
            p = np.concatenate(arrs) if arrs else np.zeros((0, 3))
            ok = np.isfinite(p).all(1)
            p, owner = p[ok], owner[ok]
            if not len(p):
                continue
            cubes = np.floor(p / near_vx).astype(np.int64)
            occ = occupied.get(scroll)
            near = np.zeros(len(p), bool)
            if occ is not None and len(occ):
                for sh in shifts:
                    near |= np.isin(key(cubes + np.array(sh)), occ, assume_unique=False)
            n = np.bincount(owner, minlength=len(rows))
            share = np.bincount(owner, weights=near, minlength=len(rows)) / np.maximum(n, 1)
            kept = (n > 0) & (share <= max_share)
            for k, i in enumerate(rows):
                keep[i] = kept[k]
            mine = key(cubes[kept[owner]])
            occupied[scroll] = np.union1d(occ if occ is not None else np.zeros(0, np.int64), mine)
    return table.filter(pa.array(keep))


_keep_one_per_place = one_per_place


def to_stos(table: pa.Table, out) -> Path:
    """Write the rows in the exact schema of the team's stos labels (scroll, scribble_id, label, grown, parent_id,
    points_zyx), ready for `python -m vesuvius.ink_detection.stos.train`. Rows with the labels stos reads are written
    (ink; no_ink, verso, verso_fibre and air as negatives); `unlabelled` rows are left out."""
    t = table.filter(pc.is_in(table.column("label"), pa.array(["ink", "no_ink", "verso", "verso_fibre", "air"])))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(t.select(STOS_COLUMNS), out)
    return out
