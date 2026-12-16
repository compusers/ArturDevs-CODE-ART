import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from motion import Composition, track, particles


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path = self.root/"dot.png"
        Image.new("RGBA", (20, 20), "red").save(self.path)
        self.spec = {"size": [128, 72], "fps": 24, "frames": 24,
                     "assets": {"dot": {"path": "dot.png", "sha256": hashlib.sha256(self.path.read_bytes()).hexdigest()}},
                     "layers": [{"asset": "dot", "width": .15, "tracks": {"x": [[0, .2], [1, .8]]}}]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_motion(self):
        c = Composition(self.spec, self.root)
        self.assertNotEqual(c.frame(0).tobytes(), c.frame(23).tobytes())
        self.assertEqual(c.frame(8).tobytes(), c.frame(8).tobytes())

    def test_ease(self):
        self.assertEqual(track([[0, 0], [1, 1]], .5), .5)
        self.assertLess(track([[0, 0], [1, 1]], .25), .25)

    def test_particles(self):
        self.assertEqual(particles("dot", 3, 8, 0, 1), particles("dot", 3, 8, 0, 1))

    def test_hash(self):
        self.spec["assets"]["dot"]["sha256"] = "0"*64
        with self.assertRaises(ValueError): Composition(self.spec, self.root)

    def test_path(self):
        self.spec["assets"]["dot"]["path"] = "../dot.png"
        with self.assertRaises(ValueError): Composition(self.spec, self.root)

    def test_order(self):
        self.spec["layers"][0]["tracks"]["x"] = [[0, .2], [0, .8]]
        with self.assertRaises(ValueError): Composition(self.spec, self.root)

    def test_nan(self):
        self.spec["layers"][0]["width"] = float("nan")
        with self.assertRaises(ValueError): Composition(self.spec, self.root)

    def test_opacity(self):
        self.spec["layers"][0]["tracks"]["opacity"] = [[0, 0]]
        self.assertIsNone(Composition(self.spec, self.root).frame(0).getbbox())

    def test_frame_bounds(self):
        with self.assertRaises(ValueError): Composition(self.spec, self.root).frame(24)
