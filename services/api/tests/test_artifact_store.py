import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import store


class ArtifactStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "humanforge.sqlite3"
        self.database_url = patch.object(store, "DATABASE_URL", "")
        self.database_path = patch.object(store, "DATABASE_PATH", self.db_path)
        self.database_url.start()
        self.database_path.start()
        store.initialize_store()
        self.project_id = "123e4567-e89b-42d3-a456-426614174000"
        store.save_project(self.project_id, "token-hash", {"project_id": self.project_id})

    def tearDown(self):
        patch.stopall()
        self.temp_dir.cleanup()

    def test_artifact_round_trip(self):
        payload = b"encrypted-model-fixture"
        store.save_artifact(self.project_id, "model.glb.enc", payload)
        self.assertEqual(store.get_artifact(self.project_id, "model.glb.enc"), payload)

    def test_project_deletion_cascades_to_artifacts(self):
        store.save_artifact(self.project_id, "evidence_0.jpg.enc", b"encrypted-image")
        self.assertTrue(store.delete_project(self.project_id))
        self.assertIsNone(store.get_artifact(self.project_id, "evidence_0.jpg.enc"))
        self.assertIsNone(store.get_project(self.project_id))


if __name__ == "__main__":
    unittest.main()
