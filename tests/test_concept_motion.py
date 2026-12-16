import sys
import unittest
from pathlib import Path
from PIL import Image, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from concept_motion import overlay


class ConceptTests(unittest.TestCase):
    def setUp(self):
        self.im = Image.new("RGB", (320, 180))
        self.font = ImageFont.load_default(size=16)
        self.box = (10, 10, 300, 90)

    def test_toggle(self):
        s = {"label": "Activo", "keys": [[0, 0], [1, 1]]}
        self.assertNotEqual(overlay(self.im, self.box, self.font, 0, "toggle", s).tobytes(), overlay(self.im, self.box, self.font, 1, "toggle", s).tobytes())

    def test_flow(self):
        s = {"nodes": ["A", "B", "C"], "rate": .5}
        self.assertNotEqual(overlay(self.im, self.box, self.font, 0, "flow", s).tobytes(), overlay(self.im, self.box, self.font, .2, "flow", s).tobytes())

    def test_nodes(self):
        with self.assertRaises(ValueError): overlay(self.im, self.box, self.font, 0, "flow", {"nodes": ["A"]})

    def test_bounds(self):
        with self.assertRaises(ValueError): overlay(self.im, (0, 0, 500, 80), self.font, 0, "flow", {})

    def test_type(self):
        with self.assertRaises(ValueError): overlay(self.im, self.box, self.font, 0, "unknown", {})
