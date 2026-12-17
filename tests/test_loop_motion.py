import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from loop_motion import SeamlessLoop, distance


def solid(value):
    return Image.new("RGB", (64, 64), (value, value, value))


class LoopTests(unittest.TestCase):
    def test_off_preserves_frames(self):
        loop = SeamlessLoop({}, 1, 30)
        im = solid(20)
        self.assertIs(loop.apply(im, 0), im)
        self.assertEqual(loop.report(), {"mode": "off"})

    def test_match_cut_preserves_authored_motion(self):
        loop = SeamlessLoop({"mode": "match-cut"}, 4, 30)
        for i, value in enumerate([40, 100, 100, 40]):
            im = solid(value)
            self.assertIs(loop.apply(im, i), im)
        self.assertTrue(loop.report()["passed"])
        self.assertEqual(loop.report()["base_mad"], 0)

    def test_reject_mismatch(self):
        loop = SeamlessLoop({"mode": "match-cut"}, 3, 30)
        for i, value in enumerate([0, 100, 255]):
            loop.apply(solid(value), i)
        self.assertFalse(loop.report()["passed"])

    def test_return_blend_no_extra_frames(self):
        loop = SeamlessLoop({"mode": "return-blend", "transition_frames": 3}, 6, 30)
        result = [loop.apply(solid(i*40), i) for i in range(6)]
        self.assertEqual(len(result), 6)
        self.assertEqual(distance(result[0], result[-1]), 0)
        self.assertEqual(result[3].getpixel((0, 0)), (120,)*3)
        self.assertEqual(result[4].getpixel((0, 0)), (80,)*3)

    def test_invalid_config(self):
        for config in [{"mode": "bad"}, {"mode": "return-blend", "transition_frames": 9},
                       {"mode": "match-cut", "max_mad": float("nan")},
                       {"mode": "off", "transition_frames": 2}, {"x": 1}]:
            with self.subTest(config=config), self.assertRaises(ValueError):
                SeamlessLoop(config, 6, 30)

    def test_requires_full_render(self):
        loop = SeamlessLoop({"mode": "match-cut"}, 4, 30)
        with self.assertRaises(ValueError):
            loop.report()

    def test_distance_rejects_incompatible(self):
        with self.assertRaises(ValueError):
            distance(solid(1), Image.new("RGBA", (64, 64)))
