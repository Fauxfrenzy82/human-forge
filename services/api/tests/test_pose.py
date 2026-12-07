import tempfile
import unittest
from pathlib import Path
from PIL import Image

class PoseAdapterTests(unittest.TestCase):
    def test_blank_image_returns_no_pose_without_crashing(self):
        from app.pose import analyze_pose
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blank.png"
            Image.new("RGB", (128, 128), "white").save(path)
            result = analyze_pose(path)
        self.assertEqual(result["status"], "no_pose_detected")
        self.assertEqual(result["landmarks"], [])

if __name__ == "__main__":
    unittest.main()
