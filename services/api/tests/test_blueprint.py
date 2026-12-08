import unittest
from app.blueprint import build_blueprint_svg

class BlueprintTests(unittest.TestCase):
    def test_exports_three_orthographic_views_and_scale(self):
        svg=build_blueprint_svg(175,{"shoulder_width_cm":43})
        self.assertIn('width="297mm"',svg)
        self.assertIn("FRONT",svg)
        self.assertIn("SIDE",svg)
        self.assertIn("REAR",svg)
        self.assertIn("not photo-derived anatomical contours",svg)
        self.assertIn("FIT SCALE",svg)
        self.assertIn("Shoulder width 43.0 cm",svg)

if __name__=="__main__":
    unittest.main()
