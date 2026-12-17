import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from production_config import resolve, validate_snapshot, PRESETS, digest
from menu_html import build_menu


class ConfigTests(unittest.TestCase):
    def test_complete_prompt_no_menu(self):
        req = json.loads((ROOT/"examples/config-complete.json").read_text())
        result = resolve(req)
        self.assertEqual(result["status"], "configured")
        self.assertEqual(result["render_mode"], "direct-configured")
        self.assertEqual(result["menu"], [])
        self.assertFalse(result["values"]["watermark"])
        self.assertTrue(result["requires_provider_authorization"])

    def test_incomplete_grouped_menu(self):
        result = resolve({"topic": "Demo", "formats": ["vertical"], "watermark": False})
        self.assertEqual(result["status"], "configuration-required")
        self.assertEqual(result["missing"], ["narration", "character_count"])
        ids = [f["id"] for f in result["menu"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("formats", ids)
        self.assertNotIn("watermark", ids)
        self.assertNotIn("topic", ids)
        self.assertIn("preset", ids)

    def test_missing_topic_and_explicit_blank(self):
        for req in ({}, {"topic": "", "mode": "direct"}):
            result = resolve(req)
            self.assertIn("topic", result["missing"])
            self.assertIn("topic", [f["id"] for f in result["menu"]])

    def test_all_presets_resolve_except_custom(self):
        for preset in PRESETS:
            with self.subTest(preset=preset):
                result = resolve({"topic": "Demo", "preset": preset})
                self.assertEqual(result["status"], "configuration-required" if preset=="custom" else "configured")

    def test_explicit_overrides_preset(self):
        r = resolve({"topic":"Demo","preset":"social","formats":["horizontal"],"loop":"off","watermark":False})
        self.assertEqual(r["values"]["formats"],["horizontal"])
        self.assertEqual(r["values"]["loop"],"off")
        self.assertFalse(r["values"]["watermark"])

    def test_zero_cast_preset(self):
        r = resolve({"topic":"Logo", "preset":"identity"})
        self.assertEqual(r["values"]["character_count"],0)
        self.assertEqual(r["values"]["presenters"],[])
        self.assertEqual(r["values"]["narration"],"none")
        self.assertEqual(r["values"]["captions"],"off")
        self.assertFalse(r["requires_provider_authorization"])
        self.assertFalse(r["requires_audio"])

    def test_zero_overrides_commercial_presenter_default(self):
        r=resolve({"topic":"Product","preset":"commercial","character_count":0})
        self.assertEqual(r["values"]["presenters"],[])

    def test_zero_conflicting_cast_rejected(self):
        for req in ({"characters":["Arturo"]},{"presenters":["auto"]}):
            with self.assertRaises(ValueError):
                resolve({"topic":"Demo","character_count":0,**req})

    def test_count_inferred_from_explicit_names(self):
        r=resolve({"topic":"Demo","narration":"female","characters":["Arturo","Ahtziri"],"presenters":["Arturo"]})
        self.assertEqual(r["values"]["character_count"],2)
        self.assertEqual(r["status"],"configured")

    def test_presenter_independent_of_voice(self):
        r=resolve({"topic":"Demo","narration":"female","character_count":1,"presenters":["Arturo"]})
        self.assertEqual(r["values"]["presenters"],["Arturo"])
        self.assertEqual(r["values"]["narration"],"female")

    def test_named_count_conflict(self):
        with self.assertRaises(ValueError):
            resolve({"topic":"Demo","narration":"male","character_count":1,"presenters":["Arturo","Ahtziri"]})

    def test_silent_karaoke_derived_or_conflict(self):
        r=resolve({"topic":"Demo","narration":"none","character_count":0})
        self.assertEqual(r["values"]["captions"],"phrase")
        with self.assertRaises(ValueError):
            resolve({"topic":"Demo","narration":"none","captions":"karaoke","character_count":0})

    def test_attached_audio_no_spending(self):
        r=resolve({"topic":"Demo"},initial_audio_valid=True)
        self.assertEqual(r["render_mode"],"direct-initial-audio")
        self.assertFalse(r["requires_provider_authorization"])
        self.assertTrue(r["requires_audio"])

    def test_explicit_review_overrides_initial_audio(self):
        r=resolve({"topic":"Demo","mode":"review"}, initial_audio_valid=True)
        self.assertEqual(r["render_mode"],"review-first")

    def test_late_audio_in_review_does_not_waive(self):
        r=resolve({"topic":"Demo","mode":"review","narration":"attached","character_count":1})
        self.assertEqual(r["render_mode"],"review-first")
        self.assertFalse(r["initial_audio_valid"])

    def test_explicit_direct_accepts_defaults(self):
        r=resolve({"topic":"Demo","mode":"direct"})
        self.assertEqual(r["status"],"configured")
        self.assertTrue(r["requires_provider_authorization"])

    def test_requested_menu_even_with_preset(self):
        r=resolve({"topic":"Demo","preset":"social"},show_menu=True)
        self.assertEqual(r["status"],"configuration-required")
        self.assertEqual(r["missing"],[])

    def test_invalid_values_rejected(self):
        for bad in ({"watermark":"false"},{"character_count":True},{"max_duration_seconds":121},
                    {"formats":[]},{"formats":["square"]},{"narration":"other"},
                    {"unknown":True},{"voice":"Esteban","narration":"attached"},{"characters":["X","x"]},
                    {"presenters":["auto","Arturo"]},{"mode":True},{"preset":"unknown"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                resolve({"topic":"Demo",**bad})

    def test_hash_stable_canonical_order(self):
        a=resolve({"topic":"x","narration":"male","character_count":1,"formats":["vertical","horizontal"]})
        b=resolve({"character_count":1,"narration":"male","topic":"x","formats":["horizontal","vertical"]})
        self.assertEqual(a["configuration_sha256"],b["configuration_sha256"])
        self.assertEqual(validate_snapshot(a["values"],a["configuration_sha256"]),a["values"])
        changed={**a["values"], "watermark":False}
        with self.assertRaises(ValueError):
            validate_snapshot(changed,a["configuration_sha256"])

    def test_html_encodes_untrusted_content(self):
        r=resolve({"topic":"</script><img src=x onerror=alert(1)>","watermark":False})
        html=build_menu(r)
        self.assertNotIn("</script><img",html)
        self.assertIn("\\u003c",html)
        self.assertNotIn("__CODE_ART_PLAN__",html)

    def test_no_html_for_complete_request(self):
        with self.assertRaises(ValueError):
            build_menu(resolve({"topic":"Demo","preset":"social"}))

    def test_render_plan_controls(self):
        r=resolve({"topic":"Logo","preset":"identity","formats":["vertical"],"music":False,"sound_effects":False,
                   "watermark":False,"covers":False,"sources":False,"loop":"off","max_duration_seconds":15})
        p=r["render_plan"]
        self.assertEqual(p["outputs"],{"vertical":[1080,1920]})
        self.assertFalse(p["audio_required"])
        self.assertFalse(p["watermark"])
        self.assertFalse(p["covers"])
        self.assertFalse(p["sources"])
        self.assertEqual(p["max_frames"],450)
        self.assertEqual(p["loop"],"off")
