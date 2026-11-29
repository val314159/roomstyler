import unittest

import numpy as np
from PIL import Image

from finisher import finish


class FinishTests(unittest.TestCase):
    def test_preserves_dimensions_and_is_deterministic(self):
        ref = Image.new('RGB', (640, 360), (205, 201, 194))
        edited = Image.new('RGB', (640, 360), (213, 200, 163))
        result, report = finish(ref, edited)
        again, second = finish(ref, edited)
        self.assertEqual(result.size, edited.size)
        np.testing.assert_array_equal(np.asarray(result), np.asarray(again))
        self.assertTrue(report.reference_match)
        self.assertGreater(report.reference_coverage_pct, 10)
        self.assertEqual(report.to_dict(), second.to_dict())

    def test_color_cast_is_reduced(self):
        ref = Image.new('RGB', (640, 360), (205, 203, 199))
        edited = Image.new('RGB', (640, 360), (223, 199, 162))
        result, _ = finish(ref, edited)
        original_error = np.mean(np.abs(np.asarray(edited, dtype=float) - np.asarray(ref, dtype=float)))
        final_error = np.mean(np.abs(np.asarray(result, dtype=float) - np.asarray(ref, dtype=float)))
        self.assertLess(final_error, original_error)

    def test_small_image_does_not_break(self):
        ref = Image.new('RGB', (32, 24), (210, 210, 210))
        edited = Image.new('RGB', (32, 24), (211, 205, 198))
        result, report = finish(ref, edited)
        self.assertEqual(result.size, edited.size)
        self.assertFalse(report.reference_match)


if __name__ == '__main__':
    unittest.main()
