"""Reviews: a reviewer's verdict on each 0.5 mm piece of a drawn annotation, kept as a layer beside the author's rows,
never as an edit of them.

A piece is a stroke of the canvas's `ink.png` (8-connected paint) cut by a grid of 58 pixels (about 0.5 mm at
9.36 um), numbered as the review plates number them. Verdicts: `ink_seen` (the stroke was seen and validated by eye as
ink: on the reading the reviewer used, or, where no reading is stored, on the drawn shape itself; the `reading` field of
each line says which) and `read_only` (the stroke is read or drawn, but the eye does not validate it as ink: it does not
show on the reading, or it is a blob rather than a pen stroke). Several reviewers coexist;
every batch of verdicts is a new version of the annotation.

Files, per annotation (paths beside its rows): `reviews/<rows path>.reviews.csv` (one line per piece per reviewer:
annotation, version, canvas, stroke, piece, y0, x0, y1, x1, verdict, reason, reviewer, reading, date) and
`reviews/<rows path>.pieces.parquet` (row, point, piece: the piece each ink point of the rows falls on; 0 none) and,
per version, `reviews/<rows path>.v<n>.read_only.png` (white on the paint of the pieces whose latest verdict is
read_only, the size of ink.png) with `reviews/<rows path>.v<n>.summary.json` (reviewers, pieces per verdict).
`query.load(root, seen=True)` keeps the reviewed annotations and, in them, only the ink points on pieces seen."""
from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np

from . import versions as V

PIECE_PX = 58
VERDICTS = ("ink_seen", "read_only")
COLUMNS = ["annotation", "version", "canvas", "stroke", "piece", "y0", "x0", "y1", "x1", "verdict", "reason",
           "reviewer", "reading", "date"]
SNAP_PX = 3.0        # an ink point counts on the nearest painted pixel within this distance


def pieces(ink: np.ndarray, cell: int = PIECE_PX) -> Tuple[np.ndarray, List[dict]]:
    """Label image of the pieces (0 off the paint) and, per piece: piece, stroke, box (y0, x0, y1, x1; end
    exclusive), pixels."""
    from scipy import ndimage as ndi
    ink = np.asarray(ink, bool)
    lab, _ = ndi.label(ink, structure=np.ones((3, 3), bool))
    yy, xx = np.indices(lab.shape)
    key = np.where(lab > 0, lab.astype(np.int64) * 10**8 + (yy // cell) * 10**4 + xx // cell, 0)
    u, inv = np.unique(key, return_inverse=True)
    plab = inv.reshape(lab.shape).astype(np.int32)
    if u[0] != 0:
        plab += 1
    out = []
    for i, sl in enumerate(ndi.find_objects(plab), 1):
        if sl is None:
            continue
        out.append({"piece": i, "stroke": int(u[i if u[0] == 0 else i - 1] // 10**8), "y0": sl[0].start,
                    "x0": sl[1].start, "y1": sl[0].stop, "x1": sl[1].stop,
                    "pixels": int((plab[sl] == i).sum())})
    return plab, out


def canvas_yx(surface, zyx, max_vx: float = 4.0) -> Tuple[np.ndarray, np.ndarray]:
    """Canvas position (y, x) of scan points lying on or near a tifxyz surface: the nearest grid point, then
    Gauss-Newton on the bilinear patch (the point's offset along the normal drops out). ok: the point is within
    `max_vx` voxels of the surface and on valid grid cells."""
    from scipy.spatial import cKDTree
    zyx = np.asarray(zyx, np.float64).reshape(-1, 3)
    S, valid = surface.zyx, surface.valid
    h, w = valid.shape
    vi, vj = np.nonzero(valid)
    _, k = cKDTree(S[vi, vj]).query(zyx)
    g = np.column_stack([vi[k], vj[k]]).astype(np.float64)

    def patch(g):
        i0 = np.clip(np.floor(g[:, 0]).astype(np.int64), 0, h - 2)
        j0 = np.clip(np.floor(g[:, 1]).astype(np.int64), 0, w - 2)
        fy, fx = (g[:, 0] - i0)[:, None], (g[:, 1] - j0)[:, None]
        a, b, c, d = S[i0, j0], S[i0, j0 + 1], S[i0 + 1, j0], S[i0 + 1, j0 + 1]
        p = (1 - fy) * (1 - fx) * a + (1 - fy) * fx * b + fy * (1 - fx) * c + fy * fx * d
        di = (1 - fx) * (c - a) + fx * (d - b)
        dj = (1 - fy) * (b - a) + fy * (d - c)
        ok = valid[i0, j0] & valid[i0, j0 + 1] & valid[i0 + 1, j0] & valid[i0 + 1, j0 + 1]
        return p, di, dj, ok

    for _ in range(8):
        p, di, dj, _ok = patch(g)
        r = zyx - p
        a11, a12, a22 = (di * di).sum(1), (di * dj).sum(1), (dj * dj).sum(1)
        b1, b2 = (di * r).sum(1), (dj * r).sum(1)
        det = a11 * a22 - a12 * a12
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        step = np.column_stack([(a22 * b1 - a12 * b2) / det, (a11 * b2 - a12 * b1) / det])
        g = np.column_stack([np.clip(g[:, 0] + np.clip(step[:, 0], -2, 2), 0, h - 1),
                             np.clip(g[:, 1] + np.clip(step[:, 1], -2, 2), 0, w - 1)])
    p, _, _, ok = patch(g)
    ok &= np.linalg.norm(zyx - p, axis=1) <= max_vx
    return g / surface.scale, ok


def point_pieces(plab: np.ndarray, yx: np.ndarray, ok: np.ndarray, snap_px: float = SNAP_PX) -> np.ndarray:
    """The piece under each canvas point (nearest painted pixel within snap_px); 0 where none."""
    from scipy import ndimage as ndi
    out = np.zeros(len(yx), np.int32)
    if not len(yx) or not plab.any():
        return out
    ys, xs = np.nonzero(plab)
    pad = int(np.ceil(snap_px)) + 1
    y0, x0 = max(ys.min() - pad, 0), max(xs.min() - pad, 0)
    y1, x1 = min(ys.max() + pad + 1, plab.shape[0]), min(xs.max() + pad + 1, plab.shape[1])
    sub = plab[y0:y1, x0:x1]
    dist, (iy, ix) = ndi.distance_transform_edt(sub == 0, return_indices=True)
    py = np.rint(yx[:, 0]).astype(np.int64) - y0
    px = np.rint(yx[:, 1]).astype(np.int64) - x0
    inside = ok & (py >= 0) & (px >= 0) & (py < sub.shape[0]) & (px < sub.shape[1])
    q = np.flatnonzero(inside)
    near = dist[py[q], px[q]] <= snap_px
    q = q[near]
    out[q] = sub[iy[py[q], px[q]], ix[py[q], px[q]]]
    return out


def _paths(rows_rel: str) -> Tuple[str, str]:
    base = rows_rel[:-len(".parquet")]
    if base.startswith("versions/"):                     # an archived rows file: its canonical place
        base = base.split("/", 3)[3]
    return f"reviews/{base}.reviews.csv", f"reviews/{base}.pieces.parquet"


def _read_verdicts(path, plist: List[dict], canvas: str) -> List[dict]:
    by_piece = {p["piece"]: p for p in plist}
    out, bad = [], []
    with open(path, newline="", encoding="utf-8") as fh:
        given = list(csv.DictReader(fh))
    for k, r in enumerate(given, 2):
        v = (r.get("verdict") or "").strip()
        if not v:
            continue
        if v not in VERDICTS:
            bad.append(f"line {k}: verdict {v!r}, expected one of {VERDICTS}")
            continue
        p = by_piece.get(int(r["piece"]))
        got = tuple(int(r[c]) for c in ("stroke", "y0", "x0", "y1", "x1"))
        if p is None or got != (p["stroke"], p["y0"], p["x0"], p["y1"], p["x1"]):
            bad.append(f"line {k}: piece {r['piece']} {got} is not a piece of this canvas's ink.png"
                       + (f" (expected {(p['stroke'], p['y0'], p['x0'], p['y1'], p['x1'])})" if p else ""))
            continue
        if r.get("canvas") and r["canvas"] != canvas:
            bad.append(f"line {k}: canvas {r['canvas']!r}, expected {canvas!r}")
            continue
        out.append({"stroke": got[0], "piece": p["piece"], "y0": got[1], "x0": got[2], "y1": got[3], "x1": got[4],
                    "verdict": v, "reason": (r.get("reason") or "").strip()})
    if bad:
        raise ValueError(f"{path}: " + "; ".join(bad[:10]) + (f" (+{len(bad) - 10} more)" if len(bad) > 10 else ""))
    return out


def ingest(root, vs: dict, aid: str, verdicts_csv, reviewer: str, reading: str, date: str, commit: str,
           by: Optional[str] = None, strokes: Optional[Dict[int, Tuple[str, str]]] = None) -> int:
    """Add one reviewer's verdicts on an annotation drawn on a canvas: checked against the pieces of its ink.png,
    appended to its reviews file, the pieces of its ink points measured if not yet, and a new version. Nothing is
    written when a line is wrong."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    from PIL import Image
    from . import canvas as K
    Image.MAX_IMAGE_PIXELS = None
    root = Path(root)
    e = V.entry(vs, aid)
    if "canvas_2d" not in e["files"]:
        raise ValueError(f"{aid}: no 2D canvas, so no pieces to review")
    folder = root / e["files"]["canvas_2d"]["path"]
    ink = np.asarray(Image.open(folder / "ink.png"))
    ink = (ink[..., 0] if ink.ndim == 3 else ink) > 0
    plab, plist = pieces(ink)
    if strokes is not None:
        lines = _stroke_lines(strokes, plist, plab, verdicts_csv)
    else:
        lines = _read_verdicts(verdicts_csv, plist, folder.name)
    if not lines:
        raise ValueError(f"{verdicts_csv}: no verdict")
    n = e["version"] + 1
    rev_rel, pcs_rel = _paths(e["files"]["rows"]["path"])
    add = {"reviews": rev_rel}
    if "pieces" not in e["files"]:
        rows = pq.read_table(root / e["files"]["rows"]["path"], columns=["label", "points_zyx"])
        surface = K.load_tifxyz(folder / "surface")
        rr, pp, pts = [], [], []
        for i, (lab, p) in enumerate(zip(rows.column("label").to_pylist(), rows.column("points_zyx").to_pylist())):
            if lab == "ink" and p:
                rr += [i] * len(p)
                pp += list(range(len(p)))
                pts += p
        yx, ok = canvas_yx(surface, np.asarray(pts, np.float64).reshape(-1, 3))
        piece = point_pieces(plab, yx, ok)
        (root / pcs_rel).parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.table({"row": pa.array(rr, pa.int32()), "point": pa.array(pp, pa.int32()),
                                 "piece": pa.array(piece, pa.int32())}), root / pcs_rel)
        add["pieces"] = pcs_rel
    path = root / rev_rel
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        for r in lines:
            w.writerow(dict(r, annotation=aid, version=n, canvas=folder.name, reviewer=reviewer, reading=reading,
                            date=date))
    import json
    base = rev_rel[:-len(".reviews.csv")]
    earlier = read(root, vs, aid) if "reviews" in e["files"] else []
    stamped = earlier + [dict(r, version=str(n), reviewer=reviewer, date=date) for r in lines]
    last = latest_verdicts(stamped)
    ro = sorted(k for k, v in last.items() if v == "read_only")
    mask_rel, summary_rel = f"{base}.v{n}.read_only.png", f"{base}.v{n}.summary.json"
    Image.fromarray((np.isin(plab, ro) * 255).astype(np.uint8)).save(root / mask_rel)
    counts = {v: sum(x == v for x in last.values()) for v in VERDICTS}
    counts["not_reviewed"] = len(plist) - len(last)
    (root / summary_rel).write_text(json.dumps({
        "annotation": aid, "annotation_version": n, "canvas": folder.name,
        "reviewers": sorted({r["reviewer"] for r in stamped}), "pieces": counts,
        "rule": "per piece, the latest verdict among all reviewers up to this version",
        "read_only_mask": "white on the paint of the pieces whose latest verdict is read_only, same size as ink.png"},
        indent=1))
    add.update(read_only_mask=mask_rel, review_summary=summary_rel)
    return V.bump(root, vs, aid, "review", by=by or reviewer, date=date, commit=commit,
                  note=f"{len(lines)} piece verdicts by {reviewer} on {reading}", add=add)


def _stroke_lines(strokes: Dict[int, Tuple[str, str, int]], plist: List[dict], plab: np.ndarray, src) -> List[dict]:
    """Per-piece lines from per-stroke verdicts {stroke: (verdict, reason, paint pixels)}: every stroke of the canvas
    judged, none other, and each stroke's paint count equal to the canvas's (the numbering is the same)."""
    paint: Dict[int, int] = {}
    for p in plist:
        paint[p["stroke"]] = paint.get(p["stroke"], 0) + p["pixels"]
    bad = []
    if set(strokes) != set(paint):
        bad.append(f"strokes judged {len(strokes)}, strokes on the canvas {len(paint)} "
                   f"(missing {sorted(set(paint) - set(strokes))[:5]}, unknown {sorted(set(strokes) - set(paint))[:5]})")
    for k, (v, _, px) in strokes.items():
        if v not in VERDICTS:
            bad.append(f"stroke {k}: verdict {v!r}, expected one of {VERDICTS}")
        elif k in paint and px != paint[k]:
            bad.append(f"stroke {k}: {px} paint pixels given, {paint[k]} on the canvas")
    if bad:
        raise ValueError(f"{src}: " + "; ".join(bad[:10]))
    return [dict({k: p[k] for k in ("stroke", "piece", "y0", "x0", "y1", "x1")}, verdict=strokes[p["stroke"]][0],
                 reason=strokes[p["stroke"]][1]) for p in plist]


def ingest_strokes(root, vs: dict, aid: str, table, reviewer: str, reading: str, date: str, commit: str) -> int:
    """A review given per stroke: `table` is a tab-separated file with columns canvas, stroke, paint_px, verdict, reason
    (other columns ignored); the lines of this annotation's canvas are used, each piece takes its stroke's verdict."""
    e = V.entry(vs, aid)
    canvas = Path(e["files"].get("canvas_2d", {}).get("path", "")).name
    with open(table, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh, delimiter="\t") if r["canvas"] == canvas]
    if not rows:
        raise ValueError(f"{table}: no stroke of canvas {canvas!r}")
    strokes = {int(r["stroke"]): (r["verdict"].strip(), r["reason"].strip(), int(r["paint_px"])) for r in rows}
    return ingest(root, vs, aid, table, reviewer, reading, date, commit, strokes=strokes)


def read(root, vs: dict, aid: str, version: Optional[int] = None) -> List[dict]:
    """The review lines of an annotation as of a version (the latest by default)."""
    e = V.entry(vs, aid, version)
    f = e["files"].get("reviews")
    if not f:
        return []
    text = (Path(root) / f["path"]).read_text(encoding="utf-8")
    return [r for r in csv.DictReader(io.StringIO(text)) if int(r["version"]) <= e["version"]]


def seen_pieces(lines: Iterable[dict], reviewers: Optional[Iterable[str]] = None) -> set:
    """Pieces judged ink_seen: per piece, the latest verdict (by date, then version) among the chosen reviewers."""
    return {k for k, v in latest_verdicts(lines, reviewers).items() if v == "ink_seen"}


def latest_verdicts(lines: Iterable[dict], reviewers: Optional[Iterable[str]] = None) -> Dict[int, str]:
    """Piece -> its latest verdict (by date, then version) among the chosen reviewers (all by default)."""
    keep = set(reviewers) if reviewers is not None else None
    last: Dict[int, Tuple[str, int, str]] = {}
    for r in lines:
        if keep is not None and r["reviewer"] not in keep:
            continue
        k = int(r["piece"])
        stamp = (r["date"], int(r["version"]), r["verdict"])
        if k not in last or stamp[:2] >= last[k][:2]:
            last[k] = stamp
    return {k: s[2] for k, s in last.items()}


def main(argv=None) -> int:
    """python -m herculabel.reviews ROOT ANNOTATION VERDICTS.csv --reviewer WHO --reading WHAT --date D --commit C
    Adds one reviewer's verdicts (columns canvas, stroke, piece, y0, x0, y1, x1, verdict, reason; other columns
    ignored; empty verdict: piece not reviewed) as a new version of the annotation."""
    import argparse
    import json
    import sys
    a = argparse.ArgumentParser(description=main.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("root"); a.add_argument("annotation"); a.add_argument("verdicts", help="a csv per piece, or with "
                                                                         "--strokes a tsv per stroke")
    a.add_argument("--strokes", action="store_true", help="verdicts per stroke (canvas, stroke, paint_px, verdict, "
                                                          "reason): every piece takes its stroke's verdict")
    for k in ("reviewer", "reading", "date", "commit"):
        a.add_argument("--" + k, required=True)
    o = a.parse_args(sys.argv[1:] if argv is None else argv)
    vs = V.load(o.root)
    n = (ingest_strokes if o.strokes else ingest)(o.root, vs, o.annotation, o.verdicts, o.reviewer, o.reading, o.date,
                                                  o.commit)
    lines = [r for r in read(o.root, vs, o.annotation) if int(r["version"]) == n]
    print(json.dumps({"annotation": o.annotation, "version": n, "verdicts": len(lines),
                      "ink_seen": sum(r["verdict"] == "ink_seen" for r in lines)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
