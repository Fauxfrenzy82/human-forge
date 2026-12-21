# HumanForge deployment runbook

The HumanForge deployment now follows the same Render Blueprint secret pattern used by the existing Gemma and KRATOS services.

## 1. Render + Neon provisioning

1. Sync the `humanforge-api` service from this repository and branch using Docker, Dockerfile `services/api/Dockerfile`, context `services/api`, Free plan and Frankfurt region.
2. The Blueprint declares `DATABASE_URL` with `sync: false`. Render asks for this secret during initial Blueprint sync; supply the connection string for the dedicated Neon project `humanforge-persistence`, database `humanforge`. This is the same pattern used by Gemma and KRATOS.
3. Do not reuse another application's database URL. HumanForge has its own Neon project.
4. The Blueprint generates `HUMANFORGE_ENCRYPTION_KEY`. Back it up securely before accepting real projects; losing or changing it makes stored encrypted artifacts unreadable.
5. CORS is preconfigured for `https://humanforge-web.onrender.com`; the frontend API URL is linked automatically from the API service's `RENDER_EXTERNAL_URL`.
6. Keep `MAX_CONCURRENT_RECONSTRUCTIONS=1` on the Free instance. Do not deploy production traffic until API readiness passes.

## 2. Verify the API

- GET `/health/live` must return a live response.
- GET `/health/ready` must report Postgres and database-backed artifact-store readiness.
- The Docker build downloads both pinned model assets, checks their byte counts and SHA-256 digests, and bakes them into the image.
- Readiness must report the pose model and human-region segmentation model as present.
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
7. Delete the project and confirm its Postgres project row and all related artifact rows are removed.
8. Restart the service and confirm retained projects remain readable with the same encryption key.

## 5. Production boundary

Do not mark production complete until Render API and frontend services are live, Postgres readiness passes, the generated encryption key is safely backed up, and the full cross-origin acceptance test passes.

Camera calibration, multi-view correspondence, triangulation, person-specific surface reconstruction, face/hand topology, texture recovery and rigging are not yet implemented. The GLB is a parametric proxy, not an exact scan.

## Free-tier operating limits

- Render Free web services spin down after inactivity and may take time to wake.
- The API remains single-instance because reconstruction uses an in-process CPU semaphore.
- The Neon project has a bounded logical storage quota and the API stops artifact writes at its configured safety ceiling.
- For larger-scale use, move binary artifacts to object storage and retain Postgres for metadata and authorization.
