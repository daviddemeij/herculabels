"""A zone whose author advises against its use (`author_caution` in the catalogue) is never loaded by default: only
with include_cautioned=True or when the zone is named. The catalogue check accepts the field as text only."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from herculabel import catalogue as C  # noqa: E402
from herculabel import query as Q  # noqa: E402
from test_versions import build_root  # noqa: E402

CAUTION = "The author advises against using these labels (2026-12-21): experiments, sheet switches not fixed."


class Cautioned(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = build_root(self.tmp)
        cat = json.loads((self.root / "catalogue.json").read_text())
        for z in cat["zones"]:
            if z["id"] == "zt":
                z["author_caution"] = CAUTION
        (self.root / "catalogue.json").write_text(json.dumps(cat))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def zones(self, **kw):
        return set(Q.load(self.root, **kw).column("zone").to_pylist())

    def test_left_out_by_default(self):
        self.assertEqual(self.zones(), {"za"})
        self.assertEqual({f["zone"] for f in Q.files(self.root)}, {"za"})

    def test_loaded_with_the_flag(self):
        self.assertEqual(self.zones(include_cautioned=True), {"za", "zt"})
        self.assertEqual({f["zone"] for f in Q.files(self.root, include_cautioned=True)}, {"za", "zt"})

    def test_loaded_when_named(self):
        self.assertEqual(self.zones(zones=["zt"]), {"zt"})
        self.assertEqual(self.zones(zones=["za", "zt"]), {"za", "zt"})

    def test_a_scroll_asked_does_not_bring_it(self):
        scroll = json.loads((self.root / "catalogue.json").read_text())["zones"][0]["scroll"]
        self.assertEqual(self.zones(scroll=scroll), {"za"})

    def test_documented_only_does_not_bring_it(self):
        cat = json.loads((self.root / "catalogue.json").read_text())
        for z in cat["zones"]:
            z.update(reserved_model="no", reserved_model_basis="documented", reserved_model_evidence="stated")
        (self.root / "catalogue.json").write_text(json.dumps(cat))
        self.assertEqual(self.zones(documented_only=True), {"za"})
        self.assertEqual(self.zones(documented_only=True, include_cautioned=True), {"za", "zt"})
        self.assertEqual(self.zones(documented_only=True, zones=["zt"]), {"zt"})

    def test_the_cautions_are_listed(self):
        self.assertEqual(Q.cautions(self.root), {"zt": CAUTION})


class Check(unittest.TestCase):
    def problems(self, **kw):
        cat = C.load()
        cat = dict(cat, zones=[dict(cat["zones"][0], **kw)])
        return [p for p in C.catalogue_problems(cat) if "author_caution" in p]

    def test_text_or_absent(self):
        self.assertEqual(self.problems(), [])
        self.assertEqual(self.problems(author_caution=CAUTION), [])
        self.assertEqual(self.problems(author_caution=None), [])
        self.assertTrue(self.problems(author_caution=""))
        self.assertTrue(self.problems(author_caution=["x"]))


if __name__ == "__main__":
    unittest.main()
