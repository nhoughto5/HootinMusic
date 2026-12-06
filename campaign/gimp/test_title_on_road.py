"""Tests for title_on_road.py's geometry and wear. Run: python -m unittest discover -s campaign/gimp"""
import tempfile
import unittest
from pathlib import Path

import numpy as np

import title_on_road as t

# MUFFIN's ink box at SIZE 400, and its bottom edge on the road, as main() places it.
INK = [(31, 34), (1385, 34), (31, 321), (1385, 321)]
XL, XR = 721.5, 1477.5


def muffin_plane() -> np.ndarray:
    dst = [(t.on_road(XL, t.Y_TOP), t.Y_TOP), (t.on_road(XR, t.Y_TOP), t.Y_TOP), (XL, t.Y_BOTTOM), (XR, t.Y_BOTTOM)]
    return t.homography(INK, dst)


class Geometry(unittest.TestCase):
    def test_homography_maps_the_four_corners(self):
        src = [(0, 0), (100, 0), (0, 50), (100, 50)]
        dst = [(10, 5), (80, 8), (0, 60), (120, 70)]
        h = t.homography(src, dst)
        for (x, y), (u, v) in zip(src, dst):
            got = t.apply(h, x, y)
            self.assertAlmostEqual(float(got[0]), u, places=6)
            self.assertAlmostEqual(float(got[1]), v, places=6)

    def test_on_road_is_unchanged_at_the_bottom_and_meets_at_the_vanishing_point(self):
        self.assertEqual(t.on_road(800, t.Y_BOTTOM), 800)
        self.assertEqual(t.on_road(800, t.VANISH[1]), t.VANISH[0])


class Wear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plane = muffin_plane()
        cls.mask = t.wear_mask(cls.plane, 0.558, seed=7)

    def test_wear_mask_only_varies_inside_the_mask_box_and_stays_in_range(self):
        x0, y0, x1, y1 = t.MASK_BOX
        outside = self.mask.copy()
        outside[y0:y1, x0:x1] = 1
        self.assertTrue(np.all(outside == 1))
        inside = self.mask[y0:y1, x0:x1]
        self.assertGreaterEqual(inside.min(), 0)
        self.assertLessEqual(inside.max(), 1)
        self.assertTrue(0.6 < inside.mean() < 0.95, inside.mean())

    def test_wear_mask_is_repeatable_for_a_seed(self):
        self.assertTrue(np.array_equal(self.mask, t.wear_mask(self.plane, 0.558, seed=7)))
        self.assertFalse(np.array_equal(self.mask, t.wear_mask(self.plane, 0.558, seed=8)))


class UndoGroup(unittest.TestCase):
    def test_a_failure_part_way_still_closes_the_undo_group(self):
        calls = []

        def fake_send(code):
            calls.append(code)
            if "gimp-item-transform-perspective" in code:
                return 1, "boom"
            if "gimp-text-layer-new" in code:
                return 0, "(11 (0 0) 1416 401 (1 31 34 1385 321))"
            return 0, "(#t)"

        real_send = t.send
        t.send = fake_send
        try:
            with self.assertRaises(RuntimeError):
                t.main(4, 7)
        finally:
            t.send = real_send
        failed = next(i for i, c in enumerate(calls) if "gimp-item-transform-perspective" in c)
        self.assertTrue(any("gimp-image-undo-group-end" in c for c in calls[failed + 1:]), calls[failed:])


class Files(unittest.TestCase):
    def test_the_wear_mask_png_goes_to_the_temp_folder_not_the_repo(self):
        path = t.mask_png_path()
        self.assertEqual(path.parent.resolve(), Path(tempfile.gettempdir()).resolve())
        self.assertNotEqual(path.parent.resolve(), Path(t.__file__).parent.resolve())


if __name__ == "__main__":
    unittest.main()
