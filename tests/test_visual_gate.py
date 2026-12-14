import copy
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from visual_gate import validate


class VisualGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        assets = {}
        for name, size in [("horizontal", (640, 360)), ("vertical", (360, 640))]:
            p = self.root / f"{name}.png"
            Image.new("RGB", size, "blue").save(p)
            assets[name] = {"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "origin": "generated-image", "approved": True}
        self.m = {"schema": 1, "style": "generative-cinema", "approval": "approved", "scenes": [{"id": "01", "duration": 2.5, "assets": assets}]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid(self):
        self.assertEqual(validate(self.m, self.root)["unique_images"], 2)

    def test_pending_approval(self):
        self.m["approval"] = "pending"
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_missing_format(self):
        del self.m["scenes"][0]["assets"]["vertical"]
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_generic_graphics(self):
        self.m["scenes"][0]["assets"]["horizontal"]["origin"] = "programmatic-icons"
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_unapproved_image(self):
        self.m["scenes"][0]["assets"]["horizontal"]["approved"] = False
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_hash(self):
        self.m["scenes"][0]["assets"]["horizontal"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_wrong_aspect(self):
        self.m["scenes"][0]["assets"]["horizontal"] = copy.deepcopy(self.m["scenes"][0]["assets"]["vertical"])
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_traversal(self):
        self.m["scenes"][0]["assets"]["horizontal"]["path"] = "../horizontal.png"
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_symlink(self):
        (self.root / "link.png").symlink_to(self.root / "horizontal.png")
        self.m["scenes"][0]["assets"]["horizontal"]["path"] = "link.png"
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_invalid_duration(self):
        self.m["scenes"][0]["duration"] = float("nan")
        with self.assertRaises(ValueError): validate(self.m, self.root)


    def direct_manifest(self):
        self.m.update(render_mode="direct-initial-audio", approval="not-required", initial_audio_attached=True, initial_audio_validated=True, visual_review="passed")
        for spec in self.m["scenes"][0]["assets"].values():
            spec.update(approved=False, visual_review="passed")

    def test_direct_valid(self):
        self.direct_manifest()
        self.assertEqual(validate(self.m, self.root)["render_mode"], "direct-initial-audio")

    def test_direct_late_audio(self):
        self.direct_manifest()
        self.m["initial_audio_attached"] = False
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_direct_unvalidated_audio(self):
        self.direct_manifest()
        self.m["initial_audio_validated"] = False
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_direct_review_override(self):
        self.direct_manifest()
        self.m["explicit_review_requested"] = True
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_direct_pending_asset_review(self):
        self.direct_manifest()
        self.m["scenes"][0]["assets"]["horizontal"]["visual_review"] = "pending"
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_direct_pending_global_review(self):
        self.direct_manifest()
        self.m["visual_review"] = "pending"
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_direct_hash_integrity(self):
        self.direct_manifest()
        self.m["scenes"][0]["assets"]["horizontal"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError): validate(self.m, self.root)

    def test_waiver_without_direct_mode(self):
        self.m["approval"] = "not-required"
        with self.assertRaises(ValueError): validate(self.m, self.root)

if __name__ == "__main__":
    unittest.main()
