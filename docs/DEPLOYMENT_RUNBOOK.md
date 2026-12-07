# HumanForge deployment runbook

This runbook is the final external provisioning sequence. The code branch is prepared, but production deployment is not complete until the external checks below pass.

## 1. Render provisioning

1. Add the billing information required by Render to plan/apply the Blueprint. The earlier plan returned need_payment_info; no service or paid resource was created.
2. Open the repository Blueprint and review both Render resources before applying: the static web interface and the Docker API service with its persistent disk.
3. During the first Blueprint sync, set CORS_ORIGINS to the expected HTTPS origin derived from the humanforge-web service name (https://humanforge-web.onrender.com). After Render creates the static site, verify its actual public URL; if Render assigned a different hostname, update CORS_ORIGINS to that exact origin and redeploy the API. Do not use a wildcard.
4. The Blueprint generates HUMANFORGE_ENCRYPTION_KEY as a random 256-bit secret during provisioning. Do not replace it casually. Before accepting real projects, export/back up the exact key from the Render service's Environment page into a separate secure password manager or encrypted offline backup. Never commit it, put it in a URL, or send it in chat.
5. Wait for the Render API service to become healthy.

## 2. Verify the API before connecting the frontend

- GET /health/live must return a live response.
- GET /health/ready must report database and persistent storage readiness.
- The Docker build downloads the pinned Pose Landmarker Lite task file, checks its byte count and SHA-256, and bakes it into the image. Startup verifies the baked asset before the API becomes ready.
- Confirm the service logs do not contain encryption-key values, uploaded image content, or project tokens.

## 3. Deploy the Render interface

1. Confirm the humanforge-web static site builds from apps/web and publishes the out directory.
2. Confirm NEXT_PUBLIC_API_URL was populated from the API service's RENDER_EXTERNAL_URL reference and that the API CORS allowlist contains the exact static-site origin.
3. Confirm the Render static-site deployment is live and the page loads over HTTPS.

## 4. Required live acceptance test

Use a consenting test subject and non-sensitive sample photographs.

1. Confirm the photograph permission statement, then upload front/side/rear images within the configured limits.
2. Confirm the API reports per-image pose status and explicit warnings where a pose is not detected.
3. Confirm image-derived estimates list their provenance and remain marked inferred; test both portrait and landscape photographs.
4. Confirm supplied measurements override image estimates and the vertical segment chain sums to supplied stature.
5. Download the GLB and open it in the viewer.
6. Download the SVG blueprint and JSON report.
7. Confirm private stored image and GLB artifacts have encrypted .enc representations and the SQLite report payload starts with enc:v1:.
8. Delete the project and confirm its database row and artifact directory are gone.
9. Restart the service and confirm retained projects remain readable with the same encryption key.

## 5. Do not mark production complete until

- Render service and disk are actually provisioned.
- HUMANFORGE_ENCRYPTION_KEY and exact CORS_ORIGINS are set.
- Render-hosted static interface is live and configured for the Render API.
- Latest GitHub backend security audit and test suite pass.
- Latest frontend npm audit, lint, TypeScript and production build pass.
- The complete cross-origin acceptance test passes.

## Key lifecycle warning

Fernet encryption is implemented, but automated KMS integration, key rotation and recovery are not. A lost or changed key makes existing encrypted project data inaccessible. Back up the key securely and plan a controlled re-encryption migration before rotating it.
