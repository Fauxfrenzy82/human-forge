import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

class StoreTests(unittest.TestCase):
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

    def test_geometry_passes_basic_integrity_validation(self):
        from app.geometry import build_proxy, validate_scene
        result = validate_scene(build_proxy(1.7), 1.7)
        self.assertEqual(result["validation"], "basic_geometric_integrity")
        self.assertGreater(result["mesh_count"], 0)

if __name__ == "__main__":
    unittest.main()
