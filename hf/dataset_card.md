---
license: cc-by-nc-4.0
pretty_name: HercuLabels
tags:
- vesuvius-challenge
- herculaneum
- ink-detection
- computed-tomography
- 3d
size_categories:
- 100K<n<1M
---

# HercuLabels

<!-- RELEASE -->**Version 2026.12.20.1** · latest change: [a01a29d](https://github.com/dreamskid/herculabels/commit/a01a29d) Reviews removed from the library; PHerc. 0358 H87 and H91 on the outward face; sheet geometry joined to loaded rows; one per place sheet by sheet; tifxyz holes at 0, 0, 0; junction pairs no longer traced; scipy a core dependency<!-- /RELEASE -->

Every published Herculaneum ink annotation, on the 8.64 / 9.36 µm prize scans, in 3D and 2D.

- `3d/<series>/<scroll>/<zone>/<canvas>.parquet`: one row per polyline, in level-0 voxels of the native scan. The
  columns are those of the stos labels plus `volume`, `normals_zyx`, `canvas`, `category`, `zone`, `prize_3d`,
  `prize_3d_reason` and `ink_depth_vx`. A `manifest.json` per zone gives provenance and counts.
- `2d/<series>/<scroll>/<zone>/<canvas>/`: the canvas masks (`ink`, `vouched`, `untaught_wide`, taught points,
  `assumed` where relevant; on a Grand Prize scroll `prize_3d.png`, the pixels a 3D-prize selection may take), the
  tifxyz surface, and `record.json` with the measured pixel size and the 2D ↔ 3D check.
- `pictures/<zone>/<canvas>/`: the CT under every annotated zone (depth stack, ink and blank layers, scan cut, depth
  profile), read by the viewer.
- `geometry/<series>/<scroll>/<zone>/<canvas>.geometry.parquet`: per point, keyed by `row` and `point`, the written
  face of the annotated sheet read once per stroke (`face_offset`, voxels along the normal; `face_basis` 1 measured,
  0 the trace itself where packed papyrus shows no edge), its back face and thickness, the neighbouring sheets along
  the normal (gap, packed or not, pitch), and what lies against the written face (`packing`: air, packed, or
  undecided where the measure does not hold); `<canvas>.packing.parquet` gives one class per row.
- `2d/.../<canvas>/geometry/`: the same on the canvas lattice (`face_offset.tif`, `face_basis.png`, `packing.png`,
  faces, gaps and contrast as rasters).
- `catalogue.json`: zones, scans, categories, files with sha256, row counts, overlaps between zones, 3D-prize evidence.

## Sheet geometry by scroll

On the ink points measured point by point. Face measured: the written face is read on the stroke (else the trace).
Against the ink: what lies against the written face. Behind the sheet: air or a neighbouring sheet behind it.

<!-- GEOMETRY -->
| Scroll | Ink points | Face measured | Air against the ink | Packed | Undecided | Air behind the sheet | Packed behind |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc. 0009B | 102,463 | 58 % | 7 % | 1 % | 93 % | 39 % | 55 % |
| PHerc. 0139 | 336,921 | 88 % | 42 % | 0 % | 58 % | 43 % | 23 % |
| PHerc. 0306B | 16,211 | 54 % | 9 % | 0 % | 91 % | 55 % | 35 % |
| PHerc. 0343 | 2,301 | 65 % | 7 % | 0 % | 93 % | 42 % | 50 % |
| PHerc. 0358 | 7,476 | 71 % | 27 % | 0 % | 73 % | 57 % | 36 % |
| PHerc. 0500P2 | 20,646 | 52 % | 15 % | 1 % | 84 % | 55 % | 11 % |
| PHerc. 0814 | 163,107 | 50 % | 7 % | 0 % | 92 % | 52 % | 43 % |
| PHerc. 0841 | 164,640 | 47 % | 5 % | 0 % | 95 % | 55 % | 40 % |
| PHerc. 0846A | 66,582 | 38 % | 0 % | 1 % | 99 % | 9 % | 81 % |
| PHerc. 0846B | 12,373 | 39 % | 1 % | 1 % | 98 % | 23 % | 69 % |
| PHerc. 1447 | 7,260 | 56 % | 8 % | 0 % | 91 % | 59 % | 31 % |
<!-- /GEOMETRY -->

## By scroll

<!-- SCROLLS -->
| Scroll | Scan | Sources | Canvases | Rows | Allowed for the 3D prize |
| :--- | :--- | :--- | ---: | ---: | ---: |
| PHerc. 0009B | 20250521125136, 8.64 µm | Jeff Chen, David Chen; Priyank Aranke (Studio training data); Vesuvius Challenge annotation team (label set 20260918); Vesuvius Challenge team (stos labels) | 56 | 27,967 | 21,965 |
| PHerc. 0139 | 20250728140407, 9.36 µm | Jeff Chen, David Chen; Vesuvius Challenge annotation team; Vesuvius Challenge annotation team (label set 20260918); Vesuvius Challenge team (stos labels) | 12 | 6,370 | 5,276 |
| PHerc. 0306B | 20250521133212, 8.64 µm | David de Meij, Nicolas Brown, Nataliia Bazaka; Jeff Chen, David Chen; Liam Warner, Nicola Bodill | 8 | 13,732 | 202 |
| PHerc. 0343 | 20250521140437, 8.64 µm | Erwin Nieuwlaar (zone, letter boxes, surface); Jeff Chen, David Chen (strokes) | 1 | 1,023 | 0 |
| PHerc. 0358 | 20250821151737, 9.36 µm | Jules Deret, Thibault Wagret, Luc Pommeret; Yohann Tschudi | 3 | 1,292 | 367 |
| PHerc. 0500P2 | 20250820143440, 9.36 µm | Jeff Chen, David Chen; Vesuvius Challenge annotation team (label set 20260918); Vesuvius Challenge team (stos labels) | 5 | 6,068 | 2,135 |
| PHerc. 0814 | 20250804134230, 9.36 µm | Jeff Chen, David Chen; Priyank Aranke (Studio training data); Vesuvius Challenge annotation team (label set 20260918); Vesuvius Challenge team (stos labels) | 69 | 44,864 | 43,967 |
| PHerc. 0841 | 20250821151531, 9.37 µm | Jeff Chen, David Chen; Priyank Aranke (Studio training data); Vesuvius Challenge annotation team (label set 20260918) | 75 | 54,657 | 53,075 |
| PHerc. 0846A | 20250728152254, 9.36 µm | Jeff Chen, David Chen; Jonathan8520 | 18 | 25,657 | 0 |
| PHerc. 0846B | 20250804142305, 9.36 µm | Brian Koenders; Jeff Chen, David Chen | 3 | 2,606 | 1,724 |
| PHerc. 1447 | 20250521151220, 8.64 µm | Youssef Nader | 2 | 2,100 | 2,100 |
<!-- /SCROLLS -->

The zones of each scroll, with their categories, licences and who holds them out: the README of the code repository.

Code, format, the rules behind `prize_3d`, and a usage example: https://github.com/dreamskid/herculabels

## Load

```python
from huggingface_hub import snapshot_download
root = snapshot_download("Dreamskid/herculabels", repo_type="dataset",
                         allow_patterns=["catalogue.json", "versions.json", "3d/9.36um/PHerc0814/**",
                                         "geometry/3d/9.36um/PHerc0814/**"])
from herculabel import query
rows = query.load(root, scroll="PHerc0814", prize_3d=True)
```

Each annotation has a version (`versions.json`; rows carry `annotation`, `annotation_version`, `geometry_version`);
old versions stay readable under `versions/`, and `query.load(root, versions={"<annotation>": n})` pins one. `query.with_geometry(root, rows)` joins the written face per point. Details in the repository's README.

## Licence and credits

CC BY-NC 4.0. The data derive from the Vesuvius Challenge open data and from the sources named per zone in
`catalogue.json`, each under its own licence. Credit the authors of each zone you use.
