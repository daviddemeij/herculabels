# Herculabel

Every published Herculaneum ink annotation, on the 8.64 / 9.36 µm prize scans, in 3D and 2D.

The annotations come from the First Letters winners, the organisers' label sets, the Studio training data and
community releases. Each one is copied, not linked, and brought into the level-0 voxel frame of the native scan the
3D Ink Detection Prize is judged on. All of them share one row format that the team's 3D trainer (`stos`) reads as it
is. Each point records what kind of evidence it is, which way its sheet faces, where the ink sits in depth, and
whether it may be used for the 3D prize. The library itself assigns no training or evaluation role. It states the
facts that let each user choose.

- Data: [huggingface.co/datasets/Dreamskid/herculabel](https://huggingface.co/datasets/Dreamskid/herculabel)
- Viewer, one page per annotated canvas: [huggingface.co/spaces/Dreamskid/herculabel-viewer](https://huggingface.co/spaces/Dreamskid/herculabel-viewer)
- Catalogue (zones, files, checksums, provenance): [`herculabel/catalogue.json`](herculabel/catalogue.json)

## What is in it

<!-- ZONES -->
| Scroll | Zone | Source | Categories | Canvases | Rows | Allowed for the 3D prize | Held out by | Licence |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| PHerc0009B | `organisers_fine_pherc0009b_heldout` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 2 | 1,251 | 1,251 | the segment excluded from reader-v2-labels, so never seen by Reader v2 / V3 / V4, Argus V2 / V3 and Rectina m4 (hf.co/datasets/domenicor046/reader-v2-labels, its segment list, checked 2026-12-15) | CC BY-NC 4.0 |
| PHerc0009B | `stos_pherc0009b` | Vesuvius Challenge team (stos labels) | fine_scan_transfer | 1 | 64 | 64 | segment 20250919125754 excluded from reader-v2-labels, so never seen by Reader v2 / V3 / V4, Argus V2 / V3 and Rectina m4 (hf.co/datasets/domenicor046/reader-v2-labels, its segment list, checked 2026-12-15) | MIT |
| PHerc0009B | `studio_pherc0009b` | Priyank Aranke (Studio training data) | model_assisted_strokes, halo, depth_negatives, surface | 49 | 20,650 | 20,650 |  | CC BY-NC 4.0 |
| PHerc0139 | `organisers_fine_pherc0139` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 3 | 1,001 | 1,001 |  | CC BY-NC 4.0 |
| PHerc0139 | `organisers_fine_pherc0139_validation` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 1 | 53 | 53 | organisers' validation part | CC BY-NC 4.0 |
| PHerc0139 | `organisers_pherc0139` | Vesuvius Challenge annotation team | hand_strokes, halo, depth_negatives, surface | 5 | 2,286 | 2,286 |  | CC BY-NC 4.0 |
| PHerc0139 | `stos_pherc0139` | Vesuvius Challenge team (stos labels) | fine_scan_transfer | 1 | 1,936 | 1,936 |  | MIT |
| PHerc0306B | `pherc0306b_warner_bodill_machine_labels` | Liam Warner, Nicola Bodill | model_labels | 4 | 11,479 | 0 |  | CC BY-NC 4.0 |
| PHerc0343 | `pherc0343_nieuwlaar` | Erwin Nieuwlaar | hand_strokes, read_letters, halo, depth_negatives, surface | 1 | 1,023 | 0 |  | MIT |
| PHerc0500P2 | `organisers_fine_pherc0500p2_validation` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 1 | 2,110 | 2,110 | organisers' validation part | CC BY-NC 4.0 |
| PHerc0500P2 | `stos_pherc0500p2` | Vesuvius Challenge team (stos labels) | fine_scan_transfer | 1 | 25 | 25 |  | MIT |
| PHerc0814 | `organisers_fine_pherc0814` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 1 | 378 | 378 |  | CC BY-NC 4.0 |
| PHerc0814 | `organisers_fine_pherc0814_validation` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 1 | 153 | 153 | organisers' validation part | CC BY-NC 4.0 |
| PHerc0814 | `stos_pherc0814` | Vesuvius Challenge team (stos labels) | fine_scan_transfer | 1 | 107 | 107 |  | MIT |
| PHerc0814 | `studio_pherc0814` | Priyank Aranke (Studio training data) | model_assisted_strokes, halo, depth_negatives, surface | 65 | 43,329 | 43,329 |  | CC BY-NC 4.0 |
| PHerc0841 | `organisers_fine_pherc0841_validation` | Vesuvius Challenge annotation team (label set 20260918) | fine_scan_transfer | 3 | 1,958 | 1,958 | organisers' validation part | CC BY-NC 4.0 |
| PHerc0841 | `studio_pherc0841` | Priyank Aranke (Studio training data) | model_assisted_strokes, halo, depth_negatives, surface | 70 | 51,117 | 51,117 |  | CC BY-NC 4.0 |
| PHerc0846A | `jonathan8520_pherc0846a_prize_sheet` | Jonathan8520 | model_labels | 1 | 936 | 0 |  | CC BY-NC 4.0 (labels; tools MIT) |
| PHerc0846A | `jonathan8520_pherc0846a_prize_sheet_eval` | Jonathan8520 | model_labels | 1 | 284 | 0 | Jonathan8520 | CC BY-NC 4.0 (labels; tools MIT) |
| PHerc0846A | `pherc0846a_chen` | Jeff Chen, David Chen | hand_strokes, halo, depth_negatives, surface | 15 | 21,886 | 0 |  | MIT |
| PHerc0846A | `pherc0846a_chen_prize_sheet` | Jeff Chen, David Chen | hand_strokes, surface | 1 | 2,551 | 0 | Jeff Chen, David Chen | MIT |
| PHerc0846B | `chen_pherc0846b_hand` | Jeff Chen, David Chen | hand_strokes, halo, depth_negatives, surface | 2 | 882 | 0 |  | MIT |
| PHerc0846B | `pherc0846b_koenders` | Brian Koenders | raw_winner_map, surface | 1 | 1,724 | 1,724 |  | not stated; published under the First Letters open-source rule |
| PHerc1447 | `nader_pherc1447_w058` | Youssef Nader | hand_strokes, halo, depth_negatives, surface | 1 | 1,147 | 1,147 |  | CC BY-NC 4.0 |
| PHerc1447 | `nader_pherc1447_w060` | Youssef Nader | hand_strokes, surface | 1 | 953 | 953 |  | CC BY-NC 4.0 |
| **all** | | | | **233** | **169,283** | **130,242** | | |
<!-- /ZONES -->

Published annotations not converted yet, with links:

<!-- NOT_BUILT -->
- `organisers_fine_pherc0009b` (PHerc0009B): empty: no labels of this part were published; the organisers' 2D labels drawn on the fine scan, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0009B/segments/
- `organisers_fine_pherc0009b_validation` (PHerc0009B): empty: no labels of this part were published; the pixels the organisers' label files mark for validation, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0009B/segments/
- `organisers_fine_pherc0139_heldout` (PHerc0139): empty: no labels of this part were published; the organisers' labels of a segment the public readers hold out, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0139/segments/
- `pherc0211_aranke` (PHerc0211): not_located; segment ID and z not published in the post; outputs on the winner's Drive folder https://github.com/priyankaranke/vesuvius-studio-multiscroll-cpt https://scrollprize.substack.com/p/first-letters-emerge-from-pherc-211
- `pherc0306b_warner_bodill` (PHerc0306B): to_fetch; papyrologist traces https://huggingface.co/datasets/Prodigle/pherc0306b-first-letters
- `pherc0358_siteB_X5c` (PHerc0358): to_fetch; region siteB X5c; spans z 8,434-11,229 across the reserved floor 9,829 https://github.com/l-pommeret/PHerc0358-first-letters
- `organisers_fine_pherc0500p2` (PHerc0500P2): empty: no labels of this part were published; the organisers' 2D labels drawn on the fine scan, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0500P2/segments/
- `organisers_fine_pherc0500p2_heldout` (PHerc0500P2): empty: no labels of this part were published; the organisers' labels of a segment the public readers hold out, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0500P2/segments/
- `organisers_fine_pherc0814_heldout` (PHerc0814): empty: no labels of this part were published; the organisers' labels of a segment the public readers hold out, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0814/segments/
- `organisers_fine_pherc0841` (PHerc0841): empty: no labels of this part were published; the organisers' 2D labels drawn on the fine scan, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0841/segments/
- `organisers_fine_pherc0841_heldout` (PHerc0841): empty: no labels of this part were published; the organisers' labels of a segment the public readers hold out, carried to 9 um https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0841/segments/
<!-- /NOT_BUILT -->

## Row format (`3d/`)

`3d/<series>/<scroll>/<zone>/<canvas>.parquet` holds one row per polyline. The series is `8.64um` (116 keV) or
`9.36um` (113 keV). The schema is the stos label schema plus the library's columns:

| Column | Meaning |
| :--- | :--- |
| `scroll`, `scribble_id`, `label`, `grown`, `parent_id`, `points_zyx` | as in stos; `points_zyx` in level-0 voxels |
| `volume` | the native scan the points are in (bucket volume id) |
| `normals_zyx` | the unit normal of the annotated surface at each point; empty for scribbles drawn in a volume |
| `canvas` | the surface the annotator drew on (for 3D scribbles: the volume they were drawn in) |
| `category` | the kind of evidence (table below) |
| `zone` | one source on one scroll (catalogue entry) |
| `prize_3d`, `prize_3d_reason` | allowed for the 3D Ink Detection Prize, and why not |
| `ink_depth_vx` | where the ink shows on the CT along `normals_zyx`, in voxels; null where no plane stands out |

`scribble_id` is not a row key: one stroke can span several rows.

## Provenance categories

| Category | Evidence | Labels |
| :--- | :--- | :--- |
| `hand_strokes` | strokes drawn by a person, and the blank that person vouched for | ink, no_ink |
| `model_assisted_strokes` | strokes painted with a model's help and approved by a person | ink, no_ink |
| `model_labels` | ink and blank placed by a program from a model's map, no person in the loop | ink, no_ink |
| `read_letters` | a winner's ink map kept only inside letters the papyrologists read | ink |
| `raw_winner_map` | a winner's ink map over the whole surface, at the reader's own decision (p ≥ 0.5) | ink |
| `fine_scan_transfer` | labels drawn on a 2.2-2.4 µm scan, carried to the native scan through the team's registration | ink, no_ink, verso, verso_fibre, air |
| `halo` | the band around a drawn stroke that nobody labelled; never a negative | unlabelled |
| `depth_negatives` | papyrus behind and air in front of the written face | no_ink, air |
| `surface` | the traced surface itself | none |

## 3D Ink Detection Prize

A row is allowed (`prize_3d = true`) when both of these hold:

- no point reaches `floor(2Z/3) − 512` on one of the 13 Grand Prize volumes (Z read from the bucket);
- the model behind the labels is established as never trained on a reserved third. The evidence is quoted per zone
  in `reserved_model_evidence`.

A row that is not allowed stays in the library, with the reason. The prize rules are on
[scrollprize.org/prizes](https://scrollprize.org/prizes). Read them yourself: the flag records the evidence found,
not a ruling.

## Facts for choosing training and evaluation data

- `held_out_by`: who keeps a zone out of their own training, with the source.
- `team_split`: the organisers' own training / validation part.
- `overlaps`, per file in the catalogue: the other zones lying on the same papyrus, with the share of points within
  4 voxels and the label conflicts within 1 voxel. For example, some Studio training canvases lie on segments that the
  public readers hold out.
- `version`, per file: the source commit when a newer version replaced an earlier one.

## Direction and depth

`normals_zyx` is `normalize(∂P/∂row × ∂P/∂col)` on the surface grid, with P = (z, y, x). The written side and the
depth at which the annotator read the ink follow each source's own convention, recorded per zone with its citation,
or `not recorded`. `ink_depth_vx` is measured on the CT as follows:
- for each plane from −6 to +6 voxels along the normal, take the grey under the annotated ink minus the grey of the
  blank around it;
- keep a plane only if it stands out inside the window and is at least 1.5 times the opposite side;
- give the ink-weighted median over the canvas.

The profile of every zone is drawn on the viewer.

## 2D shelf (`2d/`)

`2d/<series>/<scroll>/<zone>/<canvas>/` holds:
- `ink.png` (the paint as the source gives it) and `vouched.png`;
- `untaught_wide.png` (paint wider than 2.2 brush widths, which no row teaches);
- `taught_ink_points.png` and `taught_blank_points.png` (where the 3D rows lie on the canvas);
- `assumed.png` where the source paints uncertain ink;
- `surface/`, the tifxyz mesh;
- `record.json`: the measured pixel size, and the check that every 3D point lies on its surface and on its label.

## Use

```bash
pip install huggingface_hub pyarrow numpy
python examples/prize_rows_for_stos.py PHerc0814 labels_0814.parquet
```

```python
from herculabel import query
rows = query.load(root, scroll="PHerc0814", prize_3d=True, exclude_held_out=True)
query.to_stos(rows, "labels_0814.parquet")      # stos schema, ink and no_ink rows
```

## Contributing

New annotations, ink or blank, are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md):
`python -m herculabel.contribute` applies the library's checks and prize rule to your rows before a pull request.

## Sources and credits

Each zone names its authors, licence and links in the catalogue. Where a newer version of a source was published,
the library holds the newer version and records the commit.

## How this work was done

The code was written with the assistance of a language model (Claude, Anthropic) under the author's direction. Every
step was developed test-first and checked by independent review passes. The author reviewed the pictures, takes
responsibility for the content and approved the release.

## Licence

Code: MIT ([LICENSE](LICENSE)). Data: CC BY-NC 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)), as the scans and most sources
are. Each zone's own licence is in the catalogue.
