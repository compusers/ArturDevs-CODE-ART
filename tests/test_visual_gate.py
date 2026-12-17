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



from production_config import resolve


class ConfiguredVisualGateTests(unittest.TestCase):
    def setUp(self):
        VisualGateTests.setUp(self)

    def tearDown(self):
        VisualGateTests.tearDown(self)

    def configured(self, **kwargs):
        request={"topic":"Logo","preset":"identity",**kwargs}
        r=resolve(request)
        self.m.update(schema=2,render_mode=r["render_mode"],configuration=r["values"],
                      configuration_sha256=r["configuration_sha256"],configuration_confirmed=True,
                      cast=[],approval="not-required",visual_review="passed")
        assets=self.m["scenes"][0]["assets"]
        for f in list(assets):
            if f not in r["values"]["formats"]:
                del assets[f]
            else:
                assets[f].update(approved=False,visual_review="passed",characters=[])
        return r

    def test_direct_silent_zero_cast_single(self):
        self.configured(formats=["vertical"])
        r=validate(self.m,self.root)
        self.assertEqual(r["formats"],["vertical"])
        self.assertEqual(r["render_mode"],"direct-configured")

    def test_direct_configured_needs_schema_2(self):
        self.m.update(render_mode="direct-configured",approval="not-required",visual_review="passed")
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_direct_configured_requires_review(self):
        self.configured()
        self.m["visual_review"]="pending"
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_hash_of_config_required(self):
        self.configured()
        self.m["configuration"]["watermark"]=False
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_count_zero_rejects_unplanned_character(self):
        self.configured()
        self.m["scenes"][0]["assets"]["horizontal"]["characters"]=["someone"]
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_duration_respected(self):
        self.configured(max_duration_seconds=2)
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_explicit_review_cannot_be_bypassed(self):
        self.configured(mode="review")
        self.m["render_mode"]="direct-configured"
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_configured_review_approved(self):
        self.configured(mode="review")
        self.m["approval"]="approved"
        for spec in self.m["scenes"][0]["assets"].values():
            spec["approved"]=True
        self.assertEqual(validate(self.m,self.root)["render_mode"],"review-first")

    def test_declared_cast_in_all_formats(self):
        self.configured(character_count=1,characters=["Arturo"],presenters=["Arturo"])
        self.m["cast"]=[{"id":"arturo","name":"Arturo","presenter":True,"profile_path":"characters/arturo.json"}]
        for spec in self.m["scenes"][0]["assets"].values():
            spec["characters"]=["arturo"]
        self.assertEqual(validate(self.m,self.root)["unique_images"],2)
        self.m["scenes"][0]["assets"]["vertical"]["characters"]=[]
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_declared_cast_profile_required(self):
        self.configured(character_count=1,characters=["Arturo"])
        self.m["cast"]=[{"id":"arturo","name":"Arturo","presenter":False}]
        for spec in self.m["scenes"][0]["assets"].values():
            spec["characters"]=["arturo"]
        with self.assertRaises(ValueError): validate(self.m,self.root)

    def test_configured_extra_format_rejected(self):
        self.configured(formats=["vertical"])
        self.m["scenes"][0]["assets"]["horizontal"]=copy.deepcopy(self.m["scenes"][0]["assets"]["vertical"])
        with self.assertRaises(ValueError): validate(self.m,self.root)


if __name__ == "__main__":
    unittest.main()
