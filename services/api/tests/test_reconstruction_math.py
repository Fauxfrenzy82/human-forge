import unittest
from app.reconstruction_math import fit_vertical_chain


class ReconstructionMathTests(unittest.TestCase):
    def test_vertical_chain_closes_to_stature(self):
        result = fit_vertical_chain(1.72)
        self.assertAlmostEqual(result["constraints"]["stature_sum_m"], 1.72, places=7)
        self.assertEqual(result["status"], "solved")

    def test_inseam_constraint_is_satisfied(self):
        result = fit_vertical_chain(1.72, .79)
        self.assertAlmostEqual(result["constraints"]["inseam_constraint_m"], .79, places=7)

    def test_rejects_implausible_inseam_constraint(self):
        with self.assertRaises(ValueError):
            fit_vertical_chain(1.72, 1.2)


if __name__ == "__main__":
    unittest.main()
