# HumanForge

HumanForge is an evidence-aware human geometry workspace. It ingests consented photographs and known measurements, extracts CPU image-space and model-relative 3D pose landmarks, builds a stature-scaled parametric proxy, and records the distinction between evidence and inference.

## Implemented in this branch

- Next.js / Three.js browser workspace.
- FastAPI service with bounded, streamed image uploads and a single-slot CPU reconstruction queue on the default Render instance.
- JPEG, PNG and WebP validation, pixel limits, SHA-256 fingerprints, EXIF orientation correction and metadata-stripped storage.
- CPU MediaPipe Pose Landmarker Lite extraction (up to 33 image-space and model-relative 3D landmarks); the task asset is downloaded and SHA-256 verified during the Docker build, then baked into the image; local development caches it at POSE_MODEL_PATH.
- Stature-scaled model-relative 3D pose estimates (with 2D fallback) for shoulder/hip width, torso, thigh, lower-leg, arm and foot segments; these estimates influence proxy geometry when supplied measurements are absent.
- Explicit supplied-versus-inferred anthropometric values; generic priors have no fabricated confidence score.
- Parametric GLB proxy generation and basic mesh integrity checks.
- SVG orthographic schematic export with adaptive page fitting.
- SQLite project metadata on a persistent Render disk.
- Random per-project bearer tokens; private project/report/asset retrieval and project deletion.
- Liveness/readiness endpoints and GitHub Actions backend tests.

## Scientific and product boundary

Pose landmarks include normalized image-space points and model-relative 3D world points. Segment estimates prefer model-relative 3D distances, use 2D ratios as fallback, are scaled to supplied stature, and are overridden by explicit user measurements. They are not camera-calibrated multi-view geometry or a continuous anatomical surface; occlusion, pose and model bias remain sources of error. The generated GLB remains a parametric proxy, not a scan or exact reconstruction.

Not yet implemented: camera calibration, multi-view correspondence, triangulation, bundle adjustment, person-specific 3D surface reconstruction, landmark-driven mesh fitting, calibrated population priors, age-specific morphology, face/hand reconstruction, texture recovery, or rigging. Unknown anatomy is not assigned fabricated values.

## Stack

- Web: Next.js App Router, TypeScript, Tailwind, Three.js / React Three Fiber
- API: Python 3.11, FastAPI, Pillow, MediaPipe Pose, NumPy, trimesh
- Project metadata: SQLite on persistent Render disk (single-instance deployment)
- Geometry units: metres internally; GLB coordinates in metres
- Hosting: Render static site (apps/web) and Render Docker web service (services/api)

## Local development

API:
    cd services/api
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    UPLOAD_DIR=./uploads DATABASE_PATH=./humanforge.sqlite3 uvicorn app.main:app --reload --port 8000

Web:
    cd apps/web
    npm ci
    cp .env.example .env.local
    npm run dev

Set NEXT_PUBLIC_API_URL=http://localhost:8000 in .env.local.

## Deployment configuration

The root render.yaml defines both the Render-hosted web interface and API, plus the API persistent disk, upload limits and readiness check. The web interface is exported as a static site and served by Render. Its NEXT_PUBLIC_API_URL is wired to the API service's RENDER_EXTERNAL_URL through a Blueprint service reference, so the API hostname is not hardcoded. Set CORS_ORIGINS to the exact HTTPS URL Render assigns to the static site during the first Blueprint sync; do not use a wildcard.

The persistent disk stores SQLite metadata, encrypted uploaded images, the generated GLB and the verified pose model asset. This is intentionally single-instance; do not add multiple API instances while using SQLite and local disk. Horizontal scaling requires managed PostgreSQL and private object storage.

## Project access and privacy

Project creation returns a random project token once. The browser uses it in the X-Project-Token header to retrieve the report and private GLB/SVG assets. Keep it private; it cannot be recovered from the database. Deleting a project removes its database row and project directory. The API stores a SHA-256 hash of the token, not the token itself.

In production, a Fernet key is mandatory. Uploaded photographs, generated GLB files and project report JSON are encrypted with authenticated encryption before being persisted. The Render Blueprint generates HUMANFORGE_ENCRYPTION_KEY during provisioning. Export and back up the exact value securely before accepting the first production project, and keep it stable: losing it makes stored project data unrecoverable. Local development without a key uses plaintext only in the local ignored data directory.

Photographs are re-encoded to strip EXIF metadata, including embedded GPS/device metadata. Uploads are bounded by per-file, total-request, image-count and pixel limits. The project token is a bearer secret, not a full user-account system. Key rotation/KMS integration, stronger abuse controls, automated retention, backups/restore drills and privacy review remain necessary before broad public use. Obtain permission for every person's photographs and use additional safeguards for images of minors.

## Quality gates

API tests:
    cd services/api
    python -m unittest discover -s tests -v

Web checks:
    cd apps/web
    npm ci
    npm run lint
    npx tsc --noEmit
    npm run build

GitHub Actions runs the API test suite on the rebuild branch and main. The web workflow separately runs TypeScript and production-build checks.

See docs/TECHNICAL_FOUNDATION.md for the inverse-problem assumptions and validation requirements, and docs/REPAIR_LEDGER.md for the audit-to-repair status ledger and docs/DEPLOYMENT_RUNBOOK.md for the external production provisioning and acceptance steps.
