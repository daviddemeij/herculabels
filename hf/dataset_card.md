---
license: cc-by-nc-4.0
pretty_name: Herculabel
tags:
- vesuvius-challenge
- herculaneum
- ink-detection
- computed-tomography
- 3d
size_categories:
- 100K<n<1M
---

# Herculabel

Every published Herculaneum ink annotation, on the 8.64 / 9.36 µm prize scans, in 3D and 2D.

- `3d/<series>/<scroll>/<zone>/<canvas>.parquet`: one row per polyline, in level-0 voxels of the native scan. The
  columns are those of the stos labels plus `volume`, `normals_zyx`, `canvas`, `category`, `zone`, `prize_3d`,
  `prize_3d_reason` and `ink_depth_vx`. A `manifest.json` per zone gives provenance and counts.
- `2d/<series>/<scroll>/<zone>/<canvas>/`: the canvas masks (`ink`, `vouched`, `untaught_wide`, taught points,
  `assumed` where relevant), the tifxyz surface, and `record.json` with the measured pixel size and the 2D ↔ 3D check.
- `pictures/<zone>/<canvas>/`: the CT under every annotated zone (depth stack, ink and blank layers, scan cut, depth
  profile), read by the viewer.
- `geometry/<series>/<scroll>/<zone>/<canvas>.geometry.parquet`: per sampled point, the faces and thickness of the
  annotated sheet and the neighbouring sheets along the normal (gap, packed or not, pitch), keyed by `row` and `point`.
- `catalogue.json`: zones, scans, categories, files with sha256, row counts, overlaps between zones, 3D-prize evidence.

Code, format, the rules behind `prize_3d`, and a usage example: https://github.com/dreamskid/herculabel

## Load

```python
from huggingface_hub import snapshot_download
root = snapshot_download("Dreamskid/herculabel", repo_type="dataset", allow_patterns=["catalogue.json", "3d/9.36um/PHerc0814/**"])
from herculabel import query
rows = query.load(root, scroll="PHerc0814", prize_3d=True)
```

## Licence and credits

CC BY-NC 4.0. The data derive from the Vesuvius Challenge open data and from the sources named per zone in
`catalogue.json`, each under its own licence. Credit the authors of each zone you use.
