"""Tests of the opt-in for the team's model maps (zones of kind team_model_map, category model_labels): never loaded by
default; loaded when asked by the flag, by naming the zone, or by asking the category (169_gemini, PI decision)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from herculabel import query as Q  # noqa: E402
from herculabel import records as R  # noqa: E402
from herculabel import versions as V  # noqa: E402
from test_versions import build_root, polyline_row  # noqa: E402


def add_model_map(root: Path):
    cat = json.loads((root / "catalogue.json").read_text())
    scroll = cat["zones"][0]["scroll"]
    cat["zones"].append({"id": "zm", "scroll": scroll, "kind": "team_model_map", "categories": ["model_labels"],
                         "reserved_model": "no", "reserved_model_basis": "documented"})
    rel = f"3d/9.36um/{scroll}/zm/cv-map.parquet"
    row = polyline_row(np.array([[60.0, 60.0], [60.0, 68.0]]), "m1", zone="zm", canvas="cv-map")
    row.update(category="model_labels")
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(R.from_rows(cat, [row]), root / rel)
    cat["files"].append({"path": rel, "zone": "zm", "rows": 1})
    (root / "catalogue.json").write_text(json.dumps(cat))
    V.save(root, V.initial(root, date="2026-12-21", by="library", commit="abc1234", geometry_version=None))


class ModelMaps(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = build_root(self.tmp)
        add_model_map(self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def zones(self, **kw):
        return set(Q.load(self.root, **kw).column("zone").to_pylist())

    def test_not_loaded_by_default(self):
        self.assertNotIn("zm", self.zones())
        self.assertNotIn("zm", {f["zone"] for f in Q.files(self.root)})

    def test_loaded_with_the_flag(self):
        self.assertIn("zm", self.zones(include_model_maps=True))
        self.assertGreater(len(self.zones(include_model_maps=True)), 1)
        self.assertIn("zm", {f["zone"] for f in Q.files(self.root, include_model_maps=True)})

    def test_loaded_when_the_zone_is_named(self):
        self.assertEqual(self.zones(zones=["zm"]), {"zm"})

    def test_loaded_when_the_category_is_asked(self):
        self.assertEqual(self.zones(categories=["model_labels"]), {"zm"})

    def test_other_zones_unchanged(self):
        self.assertEqual(self.zones(include_model_maps=True) - {"zm"}, self.zones())
