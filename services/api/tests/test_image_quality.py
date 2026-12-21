import io
import unittest
from PIL import Image

from app.image_quality import assess_image_quality


class ImageQualityTests(unittest.TestCase):
    def test_reports_dimensions_and_does_not_claim_anatomical_confidence(self):
        buffer = io.BytesIO()
        Image.new("RGB", (800, 1200), (110, 120, 130)).save(buffer, format="PNG")
        result = assess_image_quality(buffer.getvalue())
        self.assertEqual(result["width"], 800)
        self.assertEqual(result["height"], 1200)
        self.assertIn("heuristic", result["interpretation"])
        self.assertNotIn("confidence", result)

    def test_flags_small_and_dark_image_for_review(self):
        buffer = io.BytesIO()
        Image.new("RGB", (160, 240), (0, 0, 0)).save(buffer, format="PNG")
        result = assess_image_quality(buffer.getvalue())
        self.assertIn("low_resolution", result["flags"])
        self.assertIn("underexposed", result["flags"])
        self.assertEqual(result["quality_class"], "review_required")


if __name__ == "__main__":
    unittest.main()
