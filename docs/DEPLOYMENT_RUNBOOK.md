# HumanForge deployment runbook

The Blueprint now supports a zero-manual-environment demo deployment. The ChatGPT direct bridge is not part of this product path.

## 1. Render provisioning

1. Create/sync the `humanforge-api` Render web service from this repository and branch using Docker, Dockerfile `services/api/Dockerfile`, context `services/api`, Free plan and Frankfurt region.
2. The Blueprint supplies the API settings, CORS origin and frontend API URL automatically. No manual `DATABASE_URL` or `CORS_ORIGINS` entry is required for the demo path.
3. Render generates `HUMANFORGE_ENCRYPTION_KEY`. Keep it stable and back it up securely before accepting real projects; losing or changing it makes stored encrypted artifacts unreadable.
4. The API uses SQLite at `/tmp/humanforge.sqlite3` when `DATABASE_URL` is absent. This is only a temporary demo fallback: Render's filesystem is ephemeral and projects/models may disappear after restart or redeploy.
5. For durable use, set `DATABASE_URL` privately in the Render service environment to the Neon/Postgres connection string. Do not commit it, paste it into chat, or place it in logs.

## 2. Verify the API

- GET `/health/live` must return a live response.
- GET `/health/ready` must report the database and artifact store ready.
- The Docker build downloads both pinned model assets, checks their byte counts and SHA-256 digests, and bakes them into the image.
- Readiness must report the pose and human-region segmentation models as present.
- Confirm service logs do not contain encryption-key values, uploaded image content, or project tokens.

## 3. Verify the interface

1. Confirm the humanforge-web static site builds from `apps/web` and publishes the `out` directory.
2. Confirm `NEXT_PUBLIC_API_URL` is populated from the API service's `RENDER_EXTERNAL_URL` reference.
3. Confirm the static site loads over HTTPS and browser requests to the API pass CORS.

## 4. Required acceptance test

Use a consenting test subject and non-sensitive sample photographs.

1. Confirm the permission statement, then upload front/side/rear images within configured limits.
2. Confirm view labels, per-image pose status, quality warnings, semantic region summaries and authenticated segmentation overlays.
3. Confirm image-derived estimates list provenance and remain marked inferred.
4. Confirm supplied measurements override image estimates and the vertical segment chain sums to supplied stature.
5. Download the GLB, SVG blueprint and JSON report.
6. Confirm project tokens are required for private report and asset retrieval.
7. Delete the project and confirm its records and artifacts are removed.
8. If using Neon, restart the service and confirm retained projects remain readable with the same encryption key.

## 5. Production boundary

Do not treat the SQLite fallback as durable production storage. Render Free filesystems are ephemeral; projects and generated models may disappear after restart or redeploy. Configure Neon/Postgres through Render's private environment settings before relying on persistence. The Fernet key remains mandatory in production and must be backed up securely.

Camera calibration, multi-view correspondence, triangulation, person-specific surface reconstruction, face/hand topology, texture recovery and rigging are not yet implemented. The GLB is a parametric proxy, not an exact scan.

## Free-tier operating limits

- Render Free web services spin down after inactivity and may take time to wake.
- The API remains single-instance because reconstruction uses an in-process CPU semaphore.
- For larger-scale use, move binary artifacts to object storage and retain Postgres for metadata and authorization.
