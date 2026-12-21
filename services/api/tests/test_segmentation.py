import unittest
import numpy as np

from app.segmentation import summarize_category_mask, CLASS_NAMES


class SegmentationSummaryTests(unittest.TestCase):
    def test_category_area_fractions_are_complete_and_named(self):
        mask = np.array([[0, 1, 1], [2, 3, 4]], dtype=np.uint8)
        result = summarize_category_mask(mask)
        self.assertEqual(result["mask_width"], 3)
        self.assertEqual(result["mask_height"], 2)
        self.assertEqual(set(result["category_area_fraction"]), set(CLASS_NAMES))
        self.assertAlmostEqual(sum(result["category_area_fraction"].values()), 1.0)
        self.assertAlmostEqual(result["person_related_area_fraction"], 5 / 6)
        self.assertIn("not anatomical", result["interpretation"])

    def test_invalid_mask_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize_category_mask(np.array([], dtype=np.uint8))


if __name__ == "__main__":
    unittest.main()
