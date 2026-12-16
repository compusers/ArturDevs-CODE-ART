import unittest
import sys
from pathlib import Path
from PIL import Image, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from captions import Captions


class CaptionTests(unittest.TestCase):
    def setUp(self):
        self.cues = [{"words": [{"text": "Datos", "start": 0, "end": .5}, {"text": "viajan", "start": .5, "end": 1}]}]

    def test_boundary(self):
        c = Captions(self.cues, 2)
        self.assertEqual(len(c.active(0)), 2)
        self.assertEqual(c.active(1), [])

    def test_highlight(self):
        c = Captions(self.cues, 2)
        im = Image.new("RGB", (320, 180))
        font = ImageFont.load_default(size=20)
        self.assertNotEqual(c.draw(im, .1, font).tobytes(), c.draw(im, .6, font).tobytes())

    def test_overlap(self):
        self.cues[0]["words"][1]["start"] = .2
        with self.assertRaises(ValueError): Captions(self.cues, 2)

    def test_end(self):
        with self.assertRaises(ValueError): Captions(self.cues, .9)

    def test_invalid_mode(self):
        with self.assertRaises(ValueError): Captions(self.cues, 2, "invented")
