# Contributing an annotation

Ink or blank, drawn by hand or placed by a program, on any 8.64 / 9.36 µm scan of the catalogue. Each accepted
contribution is a new revision of the dataset; nothing is frozen, and earlier revisions stay readable by their commit.

## From a 2D canvas (the usual case)

An ink mask and the blank you vouch for, drawn on the flattened image of a segment, with the segment's surface
(tifxyz: `x.tif`, `y.tif`, `z.tif`, `meta.json`, in level-0 voxels of the catalogued scan of the scroll).

```bash
pip install -e ".[tools]"
python -m herculabel.canvas ink.png vouched.png my_surface/ --scroll PHerc0139 --canvas my-canvas \
    --zone my_zone --category hand_strokes --catalogue herculabel/catalogue.json --out my-canvas.parquet
python -m herculabel.picture ink.png vouched.png my_surface/ --scroll PHerc0139 --canvas my-canvas \
    --zone my_zone --catalogue herculabel/catalogue.json --cache ct_cache --out pictures/my_zone/my-canvas
```

`herculabel.canvas` turns the canvas into rows with the converter that made every 2D canvas of the library: pen strokes
along the axis of each painted form, a point every 0.028 mm with its surface normal, and "no ink" lines across the
vouched blank at least 0.15 mm from ink. `herculabel.picture` draws the pages of the viewer (CT, depths, layers, cut,
overview); it reads the CT from the Vesuvius Challenge open data bucket.

## From 3D rows

Write rows in the library format (see the README): `points_zyx` in level-0 voxels of the catalogued scan,
`normals_zyx` when the annotation lies on a surface, a `canvas`, a `category`, a `zone`.

## Then, in both cases

1. If the source is new, add its zone to `herculabel/catalogue.json`: scroll, authors (`winners`), categories, licence,
   links, `held_out_by` if you keep it out of your own training, and `reserved_model` with its evidence (`no` when no
   model you used is known to have been trained on a reserved third, else `not recorded`). Write `[inferred]` in the
   evidence where a step is reasoned rather than documented.
2. Check: `python -m herculabel.contribute --check-catalogue`, then
   `python -m herculabel.contribute my-canvas.parquet --catalogue herculabel/catalogue.json --out contributed.parquet`
   (the library's checks and the 3D prize rule).
3. Open a pull request on the dataset (the parquet, the pictures, the surface) and on this repository (the catalogue
   entry). The repository's checks run on every pull request. Once merged, the written side and the sheet geometry of
   the new rows are measured on the scan and the authors are named in the thanks of the viewer.
