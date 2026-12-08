import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

class StoreTests(unittest.TestCase):
    def test_evidence_schema_allows_uncalibrated_confidence(self):
        from app.schemas import EvidenceValue, SubjectInput
        subject = SubjectInput(height_cm=170, age_band="18-29")
        evidence = EvidenceValue(name="shoulder_width", value=.4, unit="m",
            evidence_class="inferred", confidence=None, provenance="generic prior")
        self.assertEqual(subject.height_cm,170)
        self.assertIsNone(evidence.confidence)

    def test_project_token_authorization_and_deletion(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("app.store.DATABASE_PATH", Path(tmp) / "test.sqlite3"):
                from app import store
                store.initialize_store()
                token, token_hash = store.issue_project_token()
                report = {"project_id":"test"}
                store.save_project("test", token_hash, report)
                self.assertEqual(store.get_project("test"), report)
                self.assertTrue(store.authorize_project("test", token))
                self.assertFalse(store.authorize_project("test", "wrong"))
                self.assertTrue(store.delete_project("test"))
                self.assertIsNone(store.get_project("test"))

    def test_inseam_is_retained_as_supplied_measurement(self):
        from app.anthropometry import baseline_dimensions
        dims = {d.name:d for d in baseline_dimensions(1.7, {"inseam_cm":80})}
        self.assertAlmostEqual(dims["inseam"].value_m, .8)
        self.assertEqual(dims["inseam"].evidence_class, "supplied")

    def test_image_estimates_are_normalized_to_stature(self):
        from app.anthropometry import baseline_dimensions
        estimates = {
            "torso_length":{"value_cm":62,"visibility_score":.5},
            "thigh_length":{"value_cm":50,"visibility_score":.5},
            "lower_leg_length":{"value_cm":48,"visibility_score":.5},
        }
        dims = {d.name:d.value_m for d in baseline_dimensions(1.8,{},estimates)}
        total = sum(dims[name] for name in ("head_height","neck_length","torso_length","pelvis_height","thigh_length","lower_leg_length"))
        self.assertAlmostEqual(total,1.8,places=9)

    def test_inseam_keeps_vertical_chain_consistent(self):
        from app.anthropometry import baseline_dimensions
        dims = {d.name:d.value_m for d in baseline_dimensions(1.8,{"inseam_cm":82})}
        total = sum(dims[name] for name in ("head_height","neck_length","torso_length","pelvis_height","thigh_length","lower_leg_length"))
        self.assertAlmostEqual(total,1.8,places=9)
        self.assertAlmostEqual(dims["thigh_length"]+dims["lower_leg_length"],.82,places=9)

    def test_user_measurement_overrides_image_estimate(self):
        from app.anthropometry import baseline_dimensions
        estimates = {"shoulder_width":{"value_cm":39.0,"visibility_score":0.55,"provenance":"synthetic test"}}
        image_only = {d.name:d for d in baseline_dimensions(1.7,{},estimates)}
        supplied = {d.name:d for d in baseline_dimensions(1.7,{"shoulder_width_cm":42.0},estimates)}
        self.assertAlmostEqual(image_only["shoulder_width"].value_m,.39)
        self.assertEqual(image_only["shoulder_width"].evidence_class,"inferred")
        self.assertAlmostEqual(supplied["shoulder_width"].value_m,.42)
        self.assertEqual(supplied["shoulder_width"].evidence_class,"supplied")

    def test_vertical_segment_priors_sum_to_stature(self):
        from app.anthropometry import baseline_dimensions
        dims = {d.name:d.value_m for d in baseline_dimensions(1.7)}
        total = sum(dims[name] for name in ("head_height","neck_length","torso_length","pelvis_height","thigh_length","lower_leg_length"))
        self.assertAlmostEqual(total, 1.7, places=9)

    def test_geometry_and_glb_round_trip_pass_integrity_validation(self):
        from app.geometry import build_proxy, validate_scene, validate_exported_glb
        scene = build_proxy(1.7)
        result = validate_scene(scene, 1.7)
        self.assertEqual(result["validation"], "basic_geometric_integrity")
        self.assertGreater(result["mesh_count"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.glb"
            scene.export(path)
            exported = validate_exported_glb(path, 1.7)
            self.assertEqual(exported["validation"], "basic_geometric_integrity")
            self.assertAlmostEqual(exported["height_m"], 1.7, delta=.03)

if __name__ == "__main__":
    unittest.main()
