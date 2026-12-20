# For coding agents

- Data root: a local copy of the Hugging Face dataset `Dreamskid/herculabels` (`snapshot_download(..., repo_type="dataset")`).
- Index: `catalogue.json` (zones, scans, categories, files with sha256, row counts, overlaps, written side, sheet
  geometry summary). Read it before loading rows.
- Sort: `herculabel.query.load(root, scroll=..., zones=..., categories=..., prize_3d=..., exclude_held_out=...,
  one_per_place=..., prefer=..., documented_only=...)`. Each row says why it is or is not allowed for the 3D Ink Prize
  (`prize_3d_reason`).
- 3D: `points_zyx` and `normals_zyx` in level-0 voxels of the scan named by `volume`; train with stos through
  `herculabel.query.to_stos(rows, path)`.
- 2D: `2d/<res>/<scroll>/<zone>/<canvas>/` holds `ink.png`, `vouched.png` (1-bit, as the source stores them) and
  `surface/` (tifxyz).
- Depth: `ink_depth_vx`, where the ink shows on the CT along `normals_zyx`; null where no plane stands out.
- Written side: `written_side` per file in the catalogue (+1 along the normal, -1 against, null undecided); per point
  in `written_side/<path>.side.parquet` (`exit_vote`, `local_written_side`), one list per row.
- Sheet geometry per point: `geometry/<path>.geometry.parquet` (join on `row`, `point`): both faces, thickness,
  neighbouring sheets, gaps; summary in `catalogue.json` files[].sheet_geometry. Read `written_face` only where
  `annotated_sheet == 1 and ambiguous_sheet == 0`.
- Air or packed against the written face: `packing` per point (0 undecided, 1 air, 2 packed); per row in
  `geometry/<path>.packing.parquet` (class and share of each); per canvas in `2d/.../geometry/packing.png` (255 not
  measured) and `lattice.json` (mm² per class). Undecided is not a third physical state: it marks where the measure
  does not hold. `written_gap` and `written_contrast` let you draw another cut.
- Versions: `versions.json` (per annotation: every version, what changed, when, by whom, at which commit, its files).
  `query.load(root, versions={"<annotation>": n})` pins one; rows carry `annotation`, `annotation_version`,
  `geometry_version`; record `query.versions_read(rows)` with any training. Old versions are under `versions/`.
- Reviews: `reviews/<rows path>.reviews.csv`, one verdict per 0.5 mm piece (`ink_seen` or `read_only`) and reviewer;
  `query.load(root, seen=True, reviewers=None)` keeps reviewed annotations, with their ink only on pieces seen.
  Seen = validated by eye (on a reading, or on the drawn shape where none is stored: see each line's `reading`).
- Never treat `halo` (unlabelled) as a negative.
- `prize_3d` is computed from the catalogue; recompute with `herculabel.records.with_prize_flags` after editing zones.
- 3D prize in 2D: `prize_3d.png` on each canvas of a Grand Prize scroll; take paint only where it is white.
- Contributions: a 2D canvas -> rows with `herculabel.canvas.convert_canvas(ink, vouched, surface_folder, catalogue,
  scroll, canvas, zone, category)`, pictures with `python -m herculabel.picture`; `herculabel.contribute.prepare(
  catalogue, rows)` and `herculabel.catalogue.catalogue_problems(catalogue)` must return no problems.
