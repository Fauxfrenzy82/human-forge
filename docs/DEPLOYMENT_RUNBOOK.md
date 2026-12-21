# HumanForge deployment runbook

This runbook is the final external provisioning sequence. The code branch is prepared, but production deployment is not complete until the external checks below pass.

## 1. Render + Neon provisioning (no paid Render disk)

The API now uses a Render Free Docker web service for CPU inference and Neon Postgres for durable project records and encrypted image/GLB artifacts. The API container's filesystem is temporary by design.

1. A dedicated Neon project named `humanforge-persistence` has been created in the Daemon Omega Neon organization. Its project-level logical storage quota is 768 MiB; the application enforces a 700 MiB safety ceiling.
2. Create the `humanforge-api` Render web service from this repository and branch using the Docker runtime, Dockerfile `services/api/Dockerfile`, context `services/api`, Free plan and Frankfurt region. Do not attach a disk.
3. Set `DATABASE_URL` in the Render service Environment page to the Neon connection string for the `humanforge` database. Treat it as a secret: do not commit it, paste it into chat, or place it in logs.
4. Set `APP_ENV=production`, `MAX_DATABASE_STORAGE_MB=700`, `DATA_DIR=/tmp/humanforge`, `UPLOAD_DIR=/tmp/humanforge/uploads`, and `CORS_ORIGINS=https://humanforge-web.onrender.com`.
5. Set `HUMANFORGE_ENCRYPTION_KEY` to a newly generated Fernet key. Back it up securely before accepting real projects; losing or changing it makes stored encrypted artifacts unreadable.
6. Keep `MAX_CONCURRENT_RECONSTRUCTIONS=1` on the Free instance. Verify the assigned API hostname from Render's service details and set the existing frontend's `NEXT_PUBLIC_API_URL` to that exact URL.
7. Do not deploy production traffic until the API is healthy and the frontend points to the assigned API hostname.

## 2. Verify the API before connecting the frontend

- GET /health/live must return a live response.
- GET /health/ready must report Postgres and database-backed artifact-store readiness.
- The Docker build downloads both the pinned Pose Landmarker Lite task and the pinned MediaPipe Selfie Multiclass Segmenter, checks their byte counts and SHA-256 digests, and bakes them into the image. Startup verifies both baked assets before the API becomes ready.
- Readiness must report the pose model and human-region segmentation model as present.
- Confirm the service logs do not contain encryption-key values, uploaded image content, or project tokens.

## 3. Deploy the Render interface

1. Confirm the humanforge-web static site builds from apps/web and publishes the out directory.
2. Confirm NEXT_PUBLIC_API_URL was populated from the API service's RENDER_EXTERNAL_URL reference and that the API CORS allowlist contains the exact static-site origin.
3. Confirm the Render static-site deployment is live and the page loads over HTTPS.

## 4. Required live acceptance test

Use a consenting test subject and non-sensitive sample photographs.

1. Confirm the photograph permission statement, then upload front/side/rear images within the configured limits.
2. Confirm each photograph's declared view label is retained, and the API reports per-image pose status and explicit warnings where a pose is not detected.
3. Confirm each image includes acquisition-quality warnings, semantic region proportions and a downloadable segmentation overlay; verify overlay downloads require the project token.
4. Confirm image-derived estimates list their provenance and remain marked inferred; test both portrait and landscape photographs.
5. Confirm supplied measurements override image estimates and the vertical segment chain sums to supplied stature.
6. Download the GLB and open it in the viewer.
7. Download the SVG blueprint and JSON report.
8. Confirm source images, segmentation overlays and GLB bytes are encrypted before being written to the Postgres artifact table, and the stored report payload starts with enc:v1:.
9. Delete the project and confirm its Postgres project row and all related artifact rows are gone.
10. Restart the service and confirm retained projects remain readable with the same encryption key.

## 5. Do not mark production complete until

- Render Free API service is actually provisioned; no persistent disk is expected.
- HUMANFORGE_ENCRYPTION_KEY and exact CORS_ORIGINS are set.
- Render-hosted static interface is live and configured for the Render API.
- Latest GitHub backend security audit and test suite pass.
- Latest frontend npm audit, lint, TypeScript and production build pass.
- The complete cross-origin acceptance test passes.

## Key lifecycle warning

Fernet encryption is implemented, but automated KMS integration, key rotation and recovery are not. A lost or changed key makes existing encrypted project data inaccessible. Back up the key securely and plan a controlled re-encryption migration before rotating it.


## Free-tier operating limits

- Render Free web services spin down after 15 minutes without inbound traffic and can take about one minute to wake. Local filesystem changes are lost on restarts, so only temporary working files may be written locally.
- Neon is the durable store. The current dedicated project has a 768 MiB logical quota and the API stops artifact writes at 700 MiB to leave headroom. This is a bounded prototype allocation, not an unlimited media archive.
- Render Free compute has workspace-level monthly instance-hour and bandwidth limits. Monitor usage; do not use this configuration as a high-availability production guarantee.
- The Postgres artifact table stores encrypted binary data. For larger-scale use, migrate the binary artifacts to a dedicated object store while retaining Postgres metadata and authorization.
