# For coding agents

- Data root: a local copy of the Hugging Face dataset `Dreamskid/herculabel` (`snapshot_download(..., repo_type="dataset")`).
- Index: `catalogue.json` (zones, scans, categories, files with sha256, row counts, overlaps). Read it before loading rows.
- Load: `herculabel.query.load(root, scroll=..., zones=..., categories=..., prize_3d=..., exclude_held_out=...)`.
- Train with stos: `herculabel.query.to_stos(rows, path)`.
- Never treat `halo` (unlabelled) as a negative. Never assume a written side: read the zone's convention.
- `prize_3d` is computed from the catalogue; recompute with `herculabel.records.with_prize_flags` after editing zones.
- Contributions: `herculabel.contribute.prepare(catalogue, rows)` must return no problems.
- Sheet geometry per point: `geometry/<path>.geometry.parquet` (join on `row`, `point`); summary in `catalogue.json` files[].sheet_geometry.
