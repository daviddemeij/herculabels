# Contributing an annotation

Ink or blank, drawn by hand or placed by a program, on any 8.64 / 9.36 µm scan of the catalogue.

1. Write your rows in the library format (see the README): `points_zyx` in level-0 voxels of the catalogued scan of the
   scroll, `normals_zyx` when the annotation was drawn on a surface, a `canvas` name, a `category`, a `zone`.
2. If your source is new, add its zone to `herculabel/catalogue.json`: scroll, authors, categories, licence, links,
   `held_out_by` if you keep it out of your own training, and `reserved_model` with its evidence (`no` when no model you used
   is known to have been trained on a reserved third, else `not recorded`). Write `[inferred]` in the evidence where a
   step is reasoned rather than documented: the zone's `reserved_model_basis` is set from it.
3. Run the checks and the prize rule:
   `python -m herculabel.contribute your_rows.parquet --catalogue herculabel/catalogue.json --out contributed.parquet`
4. Open a pull request on the dataset (the parquet, and your surface if any) and on this repository (the catalogue
   entry). Contributions are released in dated versions.
