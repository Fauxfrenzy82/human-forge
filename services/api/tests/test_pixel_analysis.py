import unittest
from io import BytesIO
from PIL import Image, ImageDraw
from app.pixel_analysis import analyze_image_bytes


class PixelAnalysisTests(unittest.TestCase):
    def test_returns_pixel_signals_and_explicit_candidate_status(self):
        image = Image.new("RGB", (240, 480), "white")
        draw = ImageDraw.Draw(image)
        draw.ellipse((85, 25, 155, 100), fill=(150, 100, 80))
        draw.rectangle((65, 100, 175, 310), fill=(60, 90, 130))
        draw.rectangle((70, 300, 105, 455), fill=(40, 40, 40))
        draw.rectangle((135, 300, 170, 455), fill=(40, 40, 40))
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        result = analyze_image_bytes(buffer.getvalue())
        self.assertEqual(result["status"], "analyzed")
        self.assertIn("laplacian_variance_sharpness", result["signals"])
        self.assertIn(result["segmentation"]["status"], {"candidate-mask", "low-confidence-mask", "empty-mask", "segmentation-failed"})
        self.assertIn("limitations", result)


if __name__ == "__main__":
    unittest.main()
