"""Tests of per-annotation versions and of the review layer: ids, v1 everywhere, a new version keeps the old files
readable, pinned loads, the version columns on every row, and ink kept only where a reviewer saw it."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from herculabel import query as Q  # noqa: E402
from herculabel import records as R  # noqa: E402
from herculabel import reviews as W  # noqa: E402
from herculabel import versions as V  # noqa: E402

CAT = {
    "categories": {"hand_strokes": {"labels": ["ink", "no_ink"], "what": "drawn"}},
    "volumes": {"PHercB": {"volume": "222", "um": 9.362, "kev": 113, "z_size": None, "gp": False}},
    "prize_guard_margin_vx": 10,
    "grand_prize_scrolls": [],
    "zones": [{"id": "za", "scroll": "PHercB", "categories": ["hand_strokes"], "reserved_model": "no",
               "reserved_model_basis": "documented"},
              {"id": "zt", "scroll": "PHercB", "categories": ["hand_strokes"], "reserved_model": "no",
               "reserved_model_basis": "documented"}],
    "files": [],
}
SCALE = 0.25           # one grid point every 4 canvas pixels
HEIGHT, WIDTH = 200, 240        # canvas size in pixels


def flat_surface(tilt=0.0):
    i, j = np.mgrid[0:HEIGHT // 4 + 1, 0:WIDTH // 4 + 1].astype(np.float64)
    y, x = i / SCALE, j / SCALE
    return np.stack([10.0 + tilt * y, y, x], -1)


def write_surface(folder, zyx):
    import tifffile
    folder.mkdir(parents=True, exist_ok=True)
    for k, name in enumerate(("z.tif", "y.tif", "x.tif")):
        tifffile.imwrite(folder / name, zyx[..., k].astype(np.float32))
    (folder / "meta.json").write_text(json.dumps({"scale": [SCALE, SCALE]}))


def ink_image():
    ink = np.zeros((HEIGHT, WIDTH), bool)
    ink[50:55, 20:151] = True          # stroke 1: a bar across three cells of 58 px
    ink[100:171, 200:205] = True       # stroke 2: a bar down two cells
    return ink


def polyline_row(yx, sid, label="ink", zone="za", canvas="cv-one"):
    zyx = np.column_stack([np.full(len(yx), 9.5), yx[:, 0], yx[:, 1]])   # flat surface, ink 0.5 vx below
    return {"scroll": "PHercB", "volume": "222", "scribble_id": sid, "label": label, "grown": False,
            "parent_id": None, "points_zyx": zyx.tolist(), "normals_zyx": [[1.0, 0.0, 0.0]] * len(yx),
            "canvas": canvas, "category": "hand_strokes", "zone": zone}


def build_root(tmp: Path) -> Path:
    """A data root with two annotations of zone za (cv-one drawn on a canvas with a surface, cv-two without) and a
    team file named labels.parquet in zone zt."""
    from PIL import Image
    root = tmp / "root"
    cat = json.loads(json.dumps(CAT))
    bar = np.column_stack([np.full(44, 52.0), np.arange(20.0, 152.0, 3.0)])
    down = np.column_stack([np.arange(100.0, 171.0, 3.0), np.full(24, 202.0)])
    blank = np.column_stack([np.full(20, 150.0), np.arange(20.0, 80.0, 3.0)])
    files = {"3d/9.36um/PHercB/za/cv-one.parquet": [polyline_row(bar, "s1"), polyline_row(down, "s2"),
                                                     polyline_row(blank, "b1", "no_ink")],
             "3d/9.36um/PHercB/za/cv-two.parquet": [polyline_row(bar, "t1", canvas="cv-two")],
             "3d/9.36um/PHercB/zt/labels.parquet": [polyline_row(down, "u1", zone="zt", canvas="labels")]}
    for rel, rows in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(R.from_rows(cat, rows), root / rel)
        cat["files"].append({"path": rel, "zone": rel.split("/")[3], "rows": len(rows)})
    two_d = root / "2d/9.36um/PHercB/za/cv-one"
    two_d.mkdir(parents=True)
    Image.fromarray((ink_image() * 255).astype(np.uint8)).save(two_d / "ink.png")
    write_surface(two_d / "surface", flat_surface())
    (root / "catalogue.json").write_text(json.dumps(cat))
    return root


def write_verdicts(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["canvas", "stroke", "piece", "y0", "x0", "y1", "x1", "pixels", "hint",
                                           "verdict", "reason"])
        w.writeheader()
        for r in rows:
            w.writerow(r)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = build_root(self.tmp)
        self.vs = V.initial(self.root, date="2026-12-20", by="library", commit="abc1234",
                            geometry_version=None)
        V.save(self.root, self.vs)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def verdicts(self, verdict_of_piece, name="v.csv"):
        """A verdicts file as the plates write it, with the given verdict per piece number."""
        plab, plist = W.pieces(ink_image())
        rows = [dict(canvas="cv-one", stroke=p["stroke"], piece=p["piece"], y0=p["y0"], x0=p["x0"], y1=p["y1"],
                     x1=p["x1"], pixels=p["pixels"], hint="most", verdict=verdict_of_piece.get(p["piece"], ""),
                     reason="seen on Studio" if verdict_of_piece.get(p["piece"]) else "")
                for p in plist]
        write_verdicts(self.tmp / name, rows)
        return self.tmp / name


class Ids(Base):
    def test_stem_unless_repeated_then_zone(self):
        cat = json.loads((self.root / "catalogue.json").read_text())
        ids = V.ids(cat)
        self.assertEqual(ids["3d/9.36um/PHercB/za/cv-one.parquet"], "cv-one")
        cat["files"].append({"path": "3d/9.36um/PHercB/za/labels.parquet", "zone": "za"})
        ids = V.ids(cat)
        self.assertEqual(ids["3d/9.36um/PHercB/zt/labels.parquet"], "zt")
        self.assertEqual(ids["3d/9.36um/PHercB/za/labels.parquet"], "za")


class Versions(Base):
    def test_everything_starts_at_v1_with_its_files(self):
        e = V.entry(self.vs, "cv-one")
        self.assertEqual(e["version"], 1)
        self.assertEqual(e["changes"], ["initial"])
        self.assertEqual(e["files"]["rows"]["path"], "3d/9.36um/PHercB/za/cv-one.parquet")
        self.assertEqual(e["files"]["canvas_2d"]["path"], "2d/9.36um/PHercB/za/cv-one")
        self.assertNotIn("canvas_2d", V.entry(self.vs, "cv-two")["files"])
        self.assertEqual(V.check(self.root, self.vs), [])

    def test_no_versions_file_means_v1_everywhere(self):
        (self.root / "versions.json").unlink()
        vs = V.load(self.root)
        self.assertEqual(V.latest(vs, "cv-two"), 1)

    def test_rows_carry_their_versions(self):
        t = Q.load(self.root)
        self.assertEqual(set(t.column("annotation").to_pylist()), {"cv-one", "cv-two", "labels"})
        self.assertEqual(set(t.column("annotation_version").to_pylist()), {1})
        self.assertIn("geometry_version", t.column_names)
        self.assertEqual(Q.versions_read(t), {"cv-one": 1, "cv-two": 1, "labels": 1})

    def test_a_new_drawing_keeps_the_old_one_readable(self):
        new = self.tmp / "new.parquet"
        cat = json.loads((self.root / "catalogue.json").read_text())
        rows = [polyline_row(np.array([[60.0, 30.0], [60.0, 33.0]]), "t9", canvas="cv-two")]
        pq.write_table(R.from_rows(cat, rows), new)
        n = V.bump(self.root, self.vs, "cv-two", "drawing", by="author", date="2026-12-21", commit="def5678",
                   note="the author corrected a stroke", replace={"rows": new})
        self.assertEqual(n, 2)
        old = V.entry(self.vs, "cv-two", 1)["files"]["rows"]["path"]
        self.assertTrue(old.startswith("versions/cv-two/v1/"))
        self.assertTrue((self.root / old).exists())
        self.assertEqual(V.check(self.root, self.vs), [])
        latest = Q.load(self.root, zones=["za"])
        self.assertIn("t9", latest.column("scribble_id").to_pylist())
        pinned = Q.load(self.root, zones=["za"], versions={"cv-two": 1})
        self.assertNotIn("t9", pinned.column("scribble_id").to_pylist())
        self.assertIn("t1", pinned.column("scribble_id").to_pylist())
        self.assertEqual(Q.versions_read(pinned)["cv-two"], 1)

    def test_unknown_pins_are_refused(self):
        with self.assertRaises(KeyError):
            Q.load(self.root, versions={"nope": 1})
        with self.assertRaises(KeyError):
            Q.load(self.root, versions={"cv-one": 7})

    def test_an_overwrite_without_a_version_is_caught(self):
        p = self.root / "3d/9.36um/PHercB/za/cv-two.parquet"
        p.write_bytes(p.read_bytes() + b"x")
        self.assertTrue(any("cv-two" in s for s in V.check(self.root, self.vs)))

    def test_a_changed_mask_of_the_canvas_is_caught(self):
        """The 2D canvas defines the review pieces: its ink.png and vouched.png are checked file by file."""
        from PIL import Image
        e = V.entry(self.vs, "cv-one")
        self.assertIn("ink.png", e["files"]["canvas_2d"]["contents"])
        ink = ink_image()
        ink[10, 10] = True
        Image.fromarray((ink * 255).astype(np.uint8)).save(self.root / "2d/9.36um/PHercB/za/cv-one/ink.png")
        self.assertTrue(any("ink.png" in p for p in V.check(self.root, self.vs)))

    def test_provenance_change_is_a_version(self):
        new = self.tmp / "new.parquet"
        shutil.copy(self.root / "3d/9.36um/PHercB/za/cv-two.parquet", new)
        n = V.bump(self.root, self.vs, "cv-two", "provenance", by="library", date="d", commit="c",
                   note="category corrected", replace={"rows": new})
        self.assertEqual((n, V.entry(self.vs, "cv-two")["changes"]), (2, ["provenance"]))

    def test_new_rows_with_stale_pieces_refused(self):
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen"}), reviewer="first pass",
                 reading="Studio", date="2026-12-20", commit="abc1234")
        new = self.tmp / "new.parquet"
        shutil.copy(self.root / "3d/9.36um/PHercB/za/cv-one.parquet", new)
        with self.assertRaises(ValueError):
            V.bump(self.root, self.vs, "cv-one", "drawing", by="a", date="d", commit="c", replace={"rows": new})

    def test_provenance_keeps_the_pieces_when_the_points_are_the_same(self):
        import pyarrow as pa
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen"}), reviewer="first pass",
                 reading="Studio", date="2026-12-20", commit="abc1234")
        t = pq.read_table(self.root / "3d/9.36um/PHercB/za/cv-one.parquet")
        i = t.schema.get_field_index("category")
        new = self.tmp / "new.parquet"
        pq.write_table(t.set_column(i, t.schema.field(i), pa.array(["hand_strokes"] * t.num_rows, pa.string())), new)
        n = V.bump(self.root, self.vs, "cv-one", "provenance", by="a", date="d", commit="c", replace={"rows": new})
        e = V.entry(self.vs, "cv-one")
        self.assertEqual(e["files"]["pieces"], V.entry(self.vs, "cv-one", n - 1)["files"]["pieces"])
        self.assertEqual(W.read(self.root, self.vs, "cv-one")[0]["verdict"], "ink_seen")    # verdicts carried
        self.assertEqual(V.check(self.root, self.vs), [])

    def test_provenance_with_moved_points_refused(self):
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen"}), reviewer="first pass",
                 reading="Studio", date="2026-12-20", commit="abc1234")
        t = pq.read_table(self.root / "3d/9.36um/PHercB/za/cv-one.parquet")
        new = self.tmp / "new.parquet"
        pq.write_table(t.slice(1), new)
        with self.assertRaises(ValueError):
            V.bump(self.root, self.vs, "cv-one", "provenance", by="a", date="d", commit="c", replace={"rows": new})


class Commands(Base):
    def test_init_never_restarts_and_check_passes(self):
        with self.assertRaises(SystemExit):
            V.main(["init", str(self.root), "--date", "d", "--by", "b", "--commit", "c"])
        (self.root / "versions.json").unlink()
        self.assertEqual(V.main(["init", str(self.root), "--date", "d", "--by", "b", "--commit", "c"]), 0)
        self.assertEqual(V.entry(V.load(self.root), "cv-one")["geometry_version"], None)   # no geometry file here
        self.assertEqual(V.main(["check", str(self.root)]), 0)

    def test_review_command(self):
        self.assertEqual(W.main([str(self.root), "cv-one", str(self.verdicts({1: "ink_seen"})), "--reviewer", "r",
                                 "--reading", "Studio", "--date", "2026-12-20", "--commit", "c"]), 0)
        self.assertEqual(V.latest(V.load(self.root), "cv-one"), 2)


class Pieces(unittest.TestCase):
    def test_same_numbering_as_the_plates(self):
        plab, plist = W.pieces(ink_image())
        self.assertEqual([p["stroke"] for p in plist], [1, 1, 1, 2, 2])
        self.assertEqual((plist[0]["y0"], plist[0]["x0"], plist[0]["y1"], plist[0]["x1"]), (50, 20, 55, 58))
        self.assertEqual(plab[52, 60], 2)
        self.assertEqual(plab[0, 0], 0)

    def test_canvas_position_of_lifted_points(self):
        from herculabel import canvas as K
        for tilt in (0.0, 0.4):
            s = K.Surface(zyx=flat_surface(tilt), valid=np.ones((HEIGHT // 4 + 1, WIDTH // 4 + 1), bool), scale=SCALE)
            yx = np.array([[52.3, 31.7], [101.1, 202.9], [3.0, 5.0]])
            zyx, _ = K.lift(s, yx, -0.5)
            back, ok = W.canvas_yx(s, zyx)
            self.assertTrue(ok.all())
            np.testing.assert_allclose(back, yx, atol=0.05)


class Reviews(Base):
    def test_bad_lines_refused(self):
        p = self.verdicts({1: "seen"})
        with self.assertRaises(ValueError):
            W.ingest(self.root, self.vs, "cv-one", p, reviewer="r", reading="Studio", date="d", commit="c")
        with open(self.verdicts({1: "ink_seen"})) as fh:
            rows = list(csv.DictReader(fh))
        rows[0]["x1"] = "999"
        write_verdicts(self.tmp / "bad.csv", rows)
        with self.assertRaises(ValueError):
            W.ingest(self.root, self.vs, "cv-one", self.tmp / "bad.csv", reviewer="r", reading="Studio", date="d",
                     commit="c")
        self.assertEqual(V.latest(self.vs, "cv-one"), 1)

    def test_a_review_is_a_new_version_and_a_layer(self):
        rows_before = (self.root / "3d/9.36um/PHercB/za/cv-one.parquet").read_bytes()
        n = W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen", 2: "read_only", 4: "ink_seen"}),
                     reviewer="first pass", reading="public Studio, papyrus+air", date="2026-12-20", commit="abc1234")
        self.assertEqual(n, 2)
        self.assertEqual(V.entry(self.vs, "cv-one")["changes"], ["review"])
        self.assertEqual((self.root / "3d/9.36um/PHercB/za/cv-one.parquet").read_bytes(), rows_before)
        lines = W.read(self.root, self.vs, "cv-one")
        self.assertEqual(len(lines), 3)                     # empty verdicts are not reviews
        self.assertEqual({l["reviewer"] for l in lines}, {"first pass"})
        self.assertEqual(V.check(self.root, self.vs), [])

    def test_seen_keeps_seen_ink_only(self):
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen", 2: "read_only", 4: "ink_seen"}),
                 reviewer="first pass", reading="Studio", date="2026-12-20", commit="abc1234")
        t = Q.load(self.root, seen=True)
        self.assertEqual(set(t.column("annotation").to_pylist()), {"cv-one"})   # unreviewed annotations left out
        ink = [np.asarray(p) for p, l in zip(t.column("points_zyx").to_pylist(), t.column("label").to_pylist())
               if l == "ink"]
        xs = np.concatenate([p[:, 2] for p in ink])
        ys = np.concatenate([p[:, 1] for p in ink])
        bar = ys < 60
        self.assertTrue((xs[bar] < 58).all())                # piece 1 kept, pieces 2 (read only) and 3 (no verdict) cut
        self.assertTrue((ys[~bar] < 116).all())              # piece 4 kept, piece 5 not reviewed
        self.assertIn("no_ink", t.column("label").to_pylist())
        for p, n in zip(t.column("points_zyx").to_pylist(), t.column("normals_zyx").to_pylist()):
            self.assertEqual(len(p), len(n))
        self.assertEqual(Q.load(self.root, seen=True, versions={"cv-one": 1}).num_rows, 0)

    def test_read_only_mask_and_summary_per_version(self):
        from PIL import Image
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen", 2: "read_only", 4: "read_only"}),
                 reviewer="first pass", reading="Studio", date="2026-12-20", commit="c1")
        e = V.entry(self.vs, "cv-one")
        mask = np.asarray(Image.open(self.root / e["files"]["read_only_mask"]["path"])) > 0
        plab, _ = W.pieces(ink_image())
        np.testing.assert_array_equal(mask, np.isin(plab, [2, 4]))
        summary = json.loads((self.root / e["files"]["review_summary"]["path"]).read_text())
        self.assertEqual(summary["annotation_version"], 2)
        self.assertEqual(summary["pieces"], {"ink_seen": 1, "read_only": 2, "not_reviewed": 2})
        self.assertEqual(summary["reviewers"], ["first pass"])
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({2: "ink_seen"}, "k.csv"), reviewer="KLAVIS",
                 reading="Studio", date="2026-12-22", commit="c2")
        e3 = V.entry(self.vs, "cv-one")
        self.assertNotEqual(e3["files"]["read_only_mask"]["path"], e["files"]["read_only_mask"]["path"])
        mask3 = np.asarray(Image.open(self.root / e3["files"]["read_only_mask"]["path"])) > 0
        np.testing.assert_array_equal(mask3, plab == 4)
        self.assertEqual(V.check(self.root, self.vs), [])      # the v2 mask is still there, unchanged

    def test_verdicts_per_stroke(self):
        """A review given per stroke (8-connected paint, numbered as the plates number them): every piece of a stroke
        takes its verdict; every stroke must be judged."""
        table = self.tmp / "strokes.tsv"
        table.write_text("zone\tcanvas\tstroke\tpaint_px\tverdict\treason\n"
                         "za\tcv-one\t1\t655\tink_seen\ta pen stroke\n"
                         "za\tcv-one\t2\t355\tread_only\ta filled blob\n")
        n = W.ingest_strokes(self.root, self.vs, "cv-one", table, reviewer="eye", reading="none stored",
                             date="2026-12-20", commit="c1")
        self.assertEqual(n, 2)
        lines = W.read(self.root, self.vs, "cv-one")
        self.assertEqual([(l["piece"], l["verdict"]) for l in lines],
                         [("1", "ink_seen"), ("2", "ink_seen"), ("3", "ink_seen"), ("4", "read_only"),
                          ("5", "read_only")])
        t = Q.load(self.root, seen=True)
        ys = np.concatenate([np.asarray(p)[:, 1] for p, l in zip(t.column("points_zyx").to_pylist(),
                                                                   t.column("label").to_pylist()) if l == "ink"])
        self.assertTrue((ys < 60).all())                    # the bar kept, the read-only stroke cut

    def test_a_stroke_left_out_or_miscounted_is_refused(self):
        table = self.tmp / "strokes.tsv"
        table.write_text("zone\tcanvas\tstroke\tpaint_px\tverdict\treason\nza\tcv-one\t1\t655\tink_seen\tr\n")
        with self.assertRaises(ValueError):
            W.ingest_strokes(self.root, self.vs, "cv-one", table, reviewer="e", reading="r", date="d", commit="c")
        table.write_text("zone\tcanvas\tstroke\tpaint_px\tverdict\treason\n"
                         "za\tcv-one\t1\t600\tink_seen\tr\nza\tcv-one\t2\t355\tink_seen\tr\n")
        with self.assertRaises(ValueError):
            W.ingest_strokes(self.root, self.vs, "cv-one", table, reviewer="e", reading="r", date="d", commit="c")
        self.assertEqual(V.latest(self.vs, "cv-one"), 1)

    def test_second_reviewer_latest_wins_or_chosen(self):
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({1: "ink_seen", 2: "ink_seen"}), reviewer="first pass",
                 reading="Studio", date="2026-12-20", commit="c1")
        W.ingest(self.root, self.vs, "cv-one", self.verdicts({2: "read_only"}, "k.csv"), reviewer="KLAVIS",
                 reading="Studio", date="2026-12-22", commit="c2")
        self.assertEqual(V.latest(self.vs, "cv-one"), 3)

        def bar_xs(t):
            return np.concatenate([np.asarray(p)[:, 2] for p, l in zip(t.column("points_zyx").to_pylist(),
                                                                         t.column("label").to_pylist())
                                   if l == "ink" and np.asarray(p)[0, 1] < 60])
        self.assertTrue((bar_xs(Q.load(self.root, seen=True)) < 58).all())
        self.assertTrue((bar_xs(Q.load(self.root, seen=True, reviewers=["first pass"])) > 58).any())
        self.assertTrue((bar_xs(Q.load(self.root, seen=True, versions={"cv-one": 2})) > 58).any())


if __name__ == "__main__":
    unittest.main()
