import unittest
from app.anthropometry import baseline_dimensions, validate_height

class AnthropometryTests(unittest.TestCase):
    def test_height_converts_centimetres_to_metres(self):
        self.assertAlmostEqual(validate_height(180),1.8)

    def test_supplied_measurement_is_not_mislabeled_as_inferred(self):
        dims={d.name:d for d in baseline_dimensions(1.8,{"shoulder_width_cm":42})}
        self.assertAlmostEqual(dims["shoulder_width"].value_m,.42)
        self.assertEqual(dims["shoulder_width"].evidence_class,"supplied")
        self.assertEqual(dims["head_height"].evidence_class,"inferred")

    def test_baseline_measurements_scale_with_height(self):
        short={d.name:d.value_m for d in baseline_dimensions(1.6)}
        tall={d.name:d.value_m for d in baseline_dimensions(1.8)}
        self.assertGreater(tall["thigh_length"],short["thigh_length"])

if __name__=="__main__":
    unittest.main()
