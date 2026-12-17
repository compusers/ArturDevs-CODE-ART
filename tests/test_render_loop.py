import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from motion_render import render
from media_qa import inspect


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class RenderTests(unittest.TestCase):
    def test_match_cut_and_caption_independence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            asset = root/"tile.png"
            Image.new("RGB", (64, 64), "#4070a0").save(asset)
            spec = {"size": [128, 72], "fps": 30, "frames": 6, "assets": {
                "tile": {"path": asset.name, "sha256": hashlib.sha256(asset.read_bytes()).hexdigest()}},
                "layers": [{"asset": "tile", "width": 1}],
                "loop": {"mode": "match-cut"}}
            def decorate(im, t):
                im = im.copy()
                im.putpixel((0, 0), (255, 0, 0) if t == 0 else (0, 255, 0))
                return im
            out = root/"good.mp4"
            result = render(spec, root, out, decorate)
            self.assertTrue(result["loop"]["passed"])
            self.assertEqual(result["loop"]["base_mad"], 0)
            with Image.open(out.with_suffix(".png")) as cover:
                self.assertEqual(cover.getpixel((0, 0)), (255, 0, 0))
            self.assertEqual(inspect(out, (128, 72), 30, 6, False)["frames"], 6)
            with self.assertRaises(ValueError):
                inspect(out, (128, 72), 30, 6, True)
            with self.assertRaises(ValueError):
                inspect(out, (72, 128), 30, 6, False)
            with self.assertRaises(ValueError):
                inspect(out, (128, 72), 30, 5, False)
            spec["layers"][0]["end"] = .1
            bad = root/"bad.mp4"
            with self.assertRaises(ValueError):
                render(spec, root, bad)
            self.assertFalse(bad.exists())
            self.assertFalse(bad.with_suffix(".png").exists())
