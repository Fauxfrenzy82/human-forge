import io
import tempfile
import unittest
import os
import sqlite3
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

class ProjectFlowTests(unittest.TestCase):
    def test_upload_report_model_download_and_delete_flow(self):
        from app.main import app
        from app import store
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            upload_dir = data_dir / "uploads"
            database = data_dir / "humanforge.sqlite3"
            image_buffer = io.BytesIO()
            Image.new("RGB", (128, 256), "white").save(image_buffer, format="PNG")
            image_bytes = image_buffer.getvalue()
            with patch.dict(os.environ, {"HUMANFORGE_ENCRYPTION_KEY":Fernet.generate_key().decode()}), \
                 patch("app.main.UPLOAD_DIR", upload_dir), \
                 patch("app.main.ensure_model_asset", return_value=Path(tmp) / "model.task"), \
                 patch("app.store.DATABASE_PATH", database), \
                 patch("app.store.DATABASE_URL", ""), \
                 patch("app.main.analyze_poses", return_value=[{"status":"no_pose_detected","landmarks":[]}]):
                with TestClient(app) as client:
                    denied = client.post(
                        "/v1/projects/reconstruct",
                        data={"height_cm":"170","age_band":"18-29","consent_confirmed":"false"},
                        files={"images":("front.png",image_bytes,"image/png")},
                    )
                    self.assertEqual(denied.status_code, 422)
                    self.assertIn("permission", denied.json()["detail"])
                    response = client.post(
                        "/v1/projects/reconstruct",
                        data={"height_cm":"170","age_band":"18-29","sex":"unspecified","style":"realistic-proxy","measurements_json":"{}","image_views_json":"[\"front\"]","consent_confirmed":"true"},
                        files={"images":("front.png",image_bytes,"image/png")},
                    )
                    self.assertEqual(response.status_code, 200, response.text)
                    result = response.json()
                    project_id = result["project_id"]
                    token = result["project_token"]
                    self.assertEqual(result["reconstruction_level"], "parametric_proxy")
                    self.assertEqual(result["image_pose_analysis"][0]["status"], "no_pose_detected")
                    self.assertEqual(result["images"][0]["evidence_class"], "observed")
                    self.assertEqual(result["images"][0]["evidence_type"], "image")
                    self.assertEqual(result["images"][0]["view_label"], "front")
                    self.assertIn("quality_assessment", result["images"][0])
                    self.assertIn("image_quality_assessment", result["pipeline"])
                    self.assertEqual(result["images"][0]["segmentation_summary"]["status"], "segmentation_completed")
                    self.assertAlmostEqual(sum(result["images"][0]["segmentation_summary"]["category_area_fraction"].values()), 1.0, places=5)
                    self.assertEqual(result["images"][0]["segmentation_preview_name"], "segmentation_0.png")
                    self.assertIsNotNone(store.get_artifact(project_id, "segmentation_0.png.enc"))
                    self.assertTrue(result["images"][0]["encrypted_at_rest"])
                    project_folder = upload_dir / project_id
                    self.assertFalse(project_folder.exists())
                    self.assertIsNotNone(store.get_artifact(project_id, "evidence_0.png.enc"))
                    self.assertIsNotNone(store.get_artifact(project_id, "model.glb.enc"))
                    with sqlite3.connect(database) as db:
                        stored_report = db.execute("SELECT report_json FROM projects WHERE project_id=?", (project_id,)).fetchone()[0]
                    self.assertTrue(stored_report.startswith("enc:v1:"))
                    self.assertTrue(any("No usable full-body pose" in warning for warning in result["warnings"]))
                    self.assertEqual(client.get(f"/v1/projects/{project_id}/model.glb").status_code, 404)
                    headers = {"X-Project-Token":token}
                    model = client.get(f"/v1/projects/{project_id}/model.glb", headers=headers)
                    self.assertEqual(model.status_code, 200)
                    self.assertTrue(model.content[:4] == b"glTF")
                    report = client.get(f"/v1/projects/{project_id}/report.json", headers=headers)
                    self.assertEqual(report.status_code, 200)
                    self.assertEqual(report.json()["project_id"], project_id)
                    preview = client.get(f"/v1/projects/{project_id}/segmentation/0.png", headers=headers)
                    self.assertEqual(preview.status_code, 200)
                    self.assertEqual(preview.content[:8], bytes([137,80,78,71,13,10,26,10]))
                    deleted = client.delete(f"/v1/projects/{project_id}", headers=headers)
                    self.assertEqual(deleted.status_code, 200)
                    self.assertFalse((upload_dir / project_id).exists())
                    self.assertIsNone(store.get_artifact(project_id, "model.glb.enc"))
                    self.assertEqual(client.get(f"/v1/projects/{project_id}", headers=headers).status_code, 404)

if __name__ == "__main__":
    unittest.main()
