import sys
import unittest
from pathlib import Path
from PIL import Image, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from data_motion import value_at, panel


class DataTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(value_at([[0, 0], [2, 100]], 1), 50)

    def test_order(self):
        with self.assertRaises(ValueError): value_at([[0, 0], [0, 10]], 0)

    def test_nonfinite(self):
        with self.assertRaises(ValueError): value_at([[0, float("nan")]], 0)

    def test_panel(self):
        im = Image.new("RGB", (320, 180))
        font = ImageFont.load_default(size=16)
        series = [{"label": "Datos", "keys": [[0, 0], [1, 100]]}]
        self.assertNotEqual(panel(im, (10, 10, 300, 80), font, 0, series, 100).tobytes(), panel(im, (10, 10, 300, 80), font, 1, series, 100).tobytes())

    def test_scale(self):
        with self.assertRaises(ValueError): panel(Image.new("RGB", (320, 180)), (10, 10, 300, 80), ImageFont.load_default(size=16), 0, [{"label": "X", "keys": [[0, 101]]}], 100)
