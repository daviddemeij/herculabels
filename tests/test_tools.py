"""The public 2D tools: a canvas drawn on a segment becomes library rows (canvas.py) and the viewer's pictures
(picture.py), with the functions the library itself used."""
import json
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from herculabel import canvas as V  # noqa: E402
from herculabel import catalogue as C  # noqa: E402
from herculabel import contribute as N  # noqa: E402


def synthetic(tmp: Path):
    import tifffile
    h, w = 400, 600                                   # canvas pixels; one surface point every 4 (scale 0.25)
    yy, xx = np.mgrid[0:h // 4, 0:w // 4].astype(np.float32)
    folder = tmp / "surf"
    folder.mkdir()
    tifffile.imwrite(folder / "x.tif", 1000 + 4 * xx)
    tifffile.imwrite(folder / "y.tif", 2000 + 4 * yy)
    tifffile.imwrite(folder / "z.tif", 3000 + 0.3 * xx + 0.1 * yy)
    (folder / "meta.json").write_text(json.dumps({"scale": [0.25, 0.25]}))
    ink = np.zeros((h, w), bool)
    ink[100:112, 60:400] = True
    ink[150:330, 300:311] = True
    yy, xx = np.mgrid[0:h, 0:w]
    ink |= np.abs(np.hypot(yy - 250, xx - 150) - 50) < 6
    vouched = np.zeros((h, w), bool)
    vouched[40:360, 30:560] = True
    return ink, vouched, folder


class Canvas(unittest.TestCase):
    def test_rows_with_normals_ready_to_contribute(self):
        cat = C.load()
        cat["zones"] = cat["zones"] + [{"id": "new_zone", "scroll": "PHerc0139", "winners": "A. Author",
                                        "categories": ["hand_strokes"], "licence": "CC BY-NC 4.0", "urls": ["x"],
                                        "reserved_model": "no", "reserved_model_evidence": "by hand"}]
        with tempfile.TemporaryDirectory() as d:
            ink, vouched, folder = synthetic(Path(d))
            rows = V.convert_canvas(ink, vouched, folder, cat, "PHerc0139", "my-canvas", "new_zone", "hand_strokes")
        labels = {r["label"] for r in rows}
        self.assertEqual(labels, {"ink", "no_ink"})
        for r in rows:
            self.assertEqual(len(r["points_zyx"]), len(r["normals_zyx"]))
        n = np.asarray(rows[0]["normals_zyx"][0])
        self.assertAlmostEqual(float(np.linalg.norm(n)), 1.0, places=4)
        t, problems = N.prepare(cat, rows)
        self.assertEqual(problems, [])
        self.assertEqual(t.num_rows, len(rows))


def fake_fetch(key, dst, missing_ok=False, opener=None):
    dst = Path(dst)
    if not dst.exists():
        rng = np.random.default_rng(zlib.crc32(key.encode()))
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(rng.integers(0, 255, 128 ** 3, dtype=np.uint8).tobytes())
    return True


class Picture(unittest.TestCase):
    def test_zone_layers_and_overview(self):
        from herculabel import picture as P
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            ink, vouched, folder = synthetic(d)
            with mock.patch.object(P, "fetch", fake_fetch):
                rec = P.canvas_pictures(d / "out", P.load_tifxyz(folder), "S/volumes/v.zarr/0", ink, vouched, d / "c")
            names = {p.name for p in (d / "out").iterdir()}
        self.assertIn("overview.png", names)
        z = rec["zones"][0]["layers"]
        self.assertTrue({z["ct"], z["ink"], z["vouched_blank"], *z["depths"].values()} <= names)


class CatalogueCommand(unittest.TestCase):
    def test_check_catalogue_exit_code(self):
        self.assertEqual(N.main(["--check-catalogue"]), 0)


class TifxyzHoles(unittest.TestCase):
    """Some tifxyz writers mark a hole with 0, 0, 0 rather than -1: never a papyrus point (audit of 2026-12-20)."""

    def test_zero_and_negative_are_holes(self):
        import tifffile
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            for name in ("z.tif", "y.tif", "x.tif"):
                tifffile.imwrite(d / name, np.array([[5.0, 0.0, -1.0]], np.float32))
            (d / "meta.json").write_text(json.dumps({"scale": [1, 1]}))
            self.assertEqual(V.load_tifxyz(d).valid.tolist(), [[True, False, False]])
