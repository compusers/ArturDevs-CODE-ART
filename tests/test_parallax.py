import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from parallax import Camera
from motion import track


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.c = Camera({"x": [[0, 0], [1, .2]], "zoom": [[0, 1], [1, 1.2]]}, 1)
        self.p = {"x": .5, "y": .5, "scale": 1}

    def test_depth(self):
        far = self.c.project(self.p, 0, 1, track)
        near = self.c.project(self.p, 1, 1, track)
        self.assertLess(near["x"], far["x"])
        self.assertGreater(near["scale"], far["scale"])

    def test_screen_space(self):
        self.assertEqual(self.c.project(self.p, None, 1, track), self.p)

    def test_start(self):
        self.assertEqual(self.c.project(self.p, .8, 0, track), self.p)

    def test_limit(self):
        with self.assertRaises(ValueError): Camera({"zoom": [[0, 5]]}, 1)

    def test_depth_limit(self):
        with self.assertRaises(ValueError): self.c.project(self.p, -1, 0, track)
