import unittest
import os
import io
import numpy as np
from PIL import Image

from app.segmentation import summarize_category_mask, CLASS_NAMES


class SegmentationSummaryTests(unittest.TestCase):
    def test_category_area_fractions_are_complete_and_named(self):
        mask = np.array([[0, 1, 1], [2, 3, 4]], dtype=np.uint8)
        result = summarize_category_mask(mask)
        self.assertEqual(result["mask_width"], 3)
        self.assertEqual(result["mask_height"], 2)
        self.assertEqual(set(result["category_area_fraction"]), set(CLASS_NAMES))
        self.assertAlmostEqual(sum(result["category_area_fraction"].values()), 1.0, places=5)
        self.assertAlmostEqual(result["person_related_area_fraction"], 5 / 6, places=5)
        self.assertIn("not anatomical", result["interpretation"])

    def test_invalid_mask_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize_category_mask(np.array([], dtype=np.uint8))


class SegmentationModelSmokeTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("HUMANFORGE_MODEL_SMOKE") == "1", "model smoke test runs in CI")
    def test_pinned_model_runs_real_inference(self):
        from app.segmentation import analyze_segmentations
        buffer = io.BytesIO()
        Image.new("RGB", (640, 960), (120, 120, 120)).save(buffer, format="PNG")
        result = analyze_segmentations([buffer.getvalue()])[0]
        self.assertEqual(result["status"], "segmentation_completed")
        self.assertEqual(result["mask_width"], 640)
        self.assertEqual(result["mask_height"], 960)
        self.assertAlmostEqual(sum(result["category_area_fraction"].values()), 1.0, places=5)
        self.assertEqual(result["_preview_png"][:8], bytes([137,80,78,71,13,10,26,10]))


if __name__ == "__main__":
    unittest.main()
