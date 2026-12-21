# HumanForge repair ledger

This ledger tracks the audit findings against the rebuild branch. A code change is not considered production-verified until the deployed service and its complete request path have been exercised.

## Corrected in this branch

| ID | Original finding | Repair | Verification |
|---|---|---|---|
| HF-001 | Production frontend silently fell back to localhost | Production interface reads the Render API origin from NEXT_PUBLIC_API_URL; local development alone uses localhost | Frontend CI passed; Render static site is live at https://humanforge-web.onrender.com; API integration awaits backend provisioning |
| HF-002 | Frontend/API assets had no project authorization | Random project bearer token, SHA-256 token hash, token-authenticated report/model/blueprint/delete | Store tests and frontend wiring |
| HF-003 | No project metadata persistence | SQLite for local development; Neon/Postgres for production project registry | SQLite store tests; production Postgres path covered by CI and deployment readiness gate |
| HF-004 | Render API depended on a paid persistent disk | Moved production project registry and encrypted binary artifacts into Neon/Postgres; Render API uses temporary local working files and no disk | SQLite artifact tests pass; live Neon/Render integration remains to be verified |
| HF-005 | Uploads read entirely into memory | Streamed 1 MiB chunks into temporary files with per-file and total caps | API implementation |
| HF-006 | Weak image validation | JPEG/PNG/WebP allowlist, pixel bounds, minimum dimensions, Pillow verification | API implementation and pose smoke test |
| HF-007 | Embedded EXIF/GPS metadata retained | Re-encode normalized images before storage | API implementation |
| HF-008 | Partial project artifacts could survive failed processing | Project folder cleanup and DB-row cleanup on generation failure | API implementation |
| HF-009 | Inseam accepted but unused | Supplied inseam controls thigh/shin split and is validated against stature | Regression tests |
| HF-010 | Vertical ratios summed beyond stature | Vertical chain normalized; supplied inseam reserves its exact share of stature | Regression tests |
| HF-011 | Generic proportions were not influenced by photographs | MediaPipe Pose Landmarker Lite world landmarks (2D fallback) yield approximate stature-scaled segment estimates that influence proxy dimensions | Synthetic landmark tests and pose smoke test |
| HF-012 | Image confidence was fabricated | Generic priors and image-derived dimensions have null calibrated confidence; image visibility is reported separately | Report schema and tests |
| HF-013 | GLB export was only checked for file existence | Reload exported GLB and validate bounds and mesh integrity | GLB round-trip regression test |
| HF-014 | Blueprint clipped tall subjects | Adaptive sheet scale and page-fit logic | Blueprint tests |
| HF-015 | Frontend view buttons were decorative | Front/Side/Rear/3/4 camera presets are wired | Frontend build |
| HF-016 | Private model/blueprint downloads could not send auth | Fetch downloads with project token; GLB loader sends token header | Frontend TypeScript/build checks |
| HF-017 | No project deletion path | Authenticated API deletion and confirmed UI action | Store deletion test |
| HF-018 | No recoverable browser project state | Project ID/token retained in tab session storage and restored after refresh | Frontend implementation |
| HF-019 | No raw report export | Authenticated JSON report endpoint and UI download | API/frontend implementation |
| HF-020 | CI did not test frontend | Separate frontend lint, TypeScript and production-build workflow | GitHub Actions |
| HF-021 | CPU inference blocked async request event loop | Pose and geometry work offloaded to thread pool | API implementation |
| HF-022 | Shared Pydantic schemas were unused and forced confidence values | Subject and evidence schemas now validate input/report values; confidence may remain null | Schema regression and API integration tests |
| HF-023 | No complete project lifecycle test | Upload → pose stage → proxy → GLB/report downloads → authenticated delete is exercised end to end | API integration test |
| HF-024 | Crashed jobs could leave orphan files or missing project records | Startup reconciles upload directories against the project registry | API implementation |
| HF-025 | Frontend dependency resolution lacked a lockfile | Generated and committed npm package lock; frontend CI uses npm ci | Frontend CI |
| HF-026 | Project media and report data were plaintext at rest | Fernet-authenticated encryption for stored photographs, GLB and report payloads; production startup requires the key; encrypted bytes are persisted in Postgres | Encrypted end-to-end project lifecycle test plus artifact persistence/deletion tests |
| HF-027 | High-severity vulnerable frontend/Python dependency versions | Upgraded to patched Next 16/React 19 and current audited Python dependencies; added npm audit and pip-audit CI gates | npm audit and pip-audit passed on the rebuild branch |
| HF-028 | MediaPipe Tasks native binding lacked GLES runtime libraries in CI | Added GLES/EGL/GL system packages to CI and the production Docker image; switched Render Blueprint to Docker runtime | Python pose smoke test passes with system libraries; production Docker build is an explicit CI gate |
| HF-029 | Photograph permission was only described in UI copy | Added mandatory UI confirmation and server-side consent validation; direct API calls without confirmation are rejected | Project lifecycle integration test verifies rejection without consent |
| HF-030 | CPU inference could be saturated by concurrent uploads on a small instance | Added a configurable semaphore with a short queue timeout and explicit 503/Retry-After response; Render defaults to one active reconstruction | Backend CI and production load test required |
| HF-031 | Stature-scaled image estimates applied the coordinate scale twice, suppressing otherwise valid dimensions | Convert the already-normalized landmark distance fraction directly to centimetres using supplied stature; retain pixel-space correction for non-square images | 2D width-invariance regression test and backend suite on latest commit |
| HF-032 | Free Render filesystems lose uploaded images, SQLite and GLB files on restart or spin-down | Persist project metadata and encrypted binary artifacts in a dedicated Neon Postgres project; keep only transient inference files in /tmp; enforce a database storage safety ceiling | New artifact round-trip and cascade-delete tests pass; live restart persistence remains to be verified |
| HF-033 | Production could silently fall back to ephemeral SQLite when DATABASE_URL was missing | Production store initialization now fails closed unless DATABASE_URL is configured | Startup guard added; live environment configuration remains to be verified |

## Known scientific limitations

These are not cosmetic tasks and must not be represented as completed:

1. Image-derived estimates prefer model-relative 3D pose-world distances and fall back to pixel-scaled 2D landmark distances (normalized coordinates are converted using the actual image width/height). Camera intrinsics/extrinsics, lens distortion and subject-view orientation are not calibrated; separate views are not triangulated.
2. Multiple views are aggregated with robust per-measurement medians, but landmarks are not corresponded across cameras and are not triangulated into metric 3D joints.
3. The generated mesh is still a collection of ellipsoidal components. It is not a continuous person-specific surface, watertight fused body, or scan-grade reconstruction.
4. Face, hand, foot-detail, skin-surface, clothing, texture, hair, rigging and deformation reconstruction are not implemented.
5. Age band, anatomical configuration and output style remain metadata; no age-specific or style-specific learned model is connected.
6. Visibility scores are not calibrated uncertainty. No confidence interval or population calibration is claimed.
7. There is no held-out 3D scan benchmark yet. Scientific quality cannot be certified without licensed ground-truth scans and subject-separated validation.

## Remaining operational/security work

| ID | Remaining issue | Required work |
|---|---|---|
| OPS-001 | Render API service not provisioned | Create the API as a Free Render web service with no disk; configure the Neon DATABASE_URL securely in the service environment |
| OPS-003 | Render CORS value is manual | Set CORS_ORIGINS to the exact Render static-site origin |
| OPS-004 | Managed key lifecycle absent | Add KMS-backed key storage, rotation, recovery and documented backup handling; current Fernet key is supplied as a private environment secret |
| OPS-005 | No malware scanning | Add upload scanning or a documented trusted-upload policy |
| OPS-006 | No distributed rate limiting | Add edge/API-level abuse controls before public launch; the local worker semaphore is capacity protection, not an IP/user rate limiter |
| OPS-007 | No account/organization identity | Add user identity and project ownership if multi-user collaboration is required |
| OPS-008 | Neon Postgres currently stores encrypted binary artifacts as BYTEA | Current dedicated Neon project is capped at 768 MiB with a 700 MiB application safety ceiling; migrate large binary artifacts to object storage before scale-out |
| OPS-009 | No backup/restore automation | Define retention, backups, restore drills and deletion guarantees |
| OPS-010 | No background job queue | Add durable jobs for larger multi-view and model-fitting workloads |
| OPS-011 | No automated retention policy | Define retention requirements and implement scheduled expiry only after policy approval |

## Deployment gate

Render's previous paid-disk Blueprint plan returned need_payment_info. The workaround removes the disk requirement: a Render Free Docker API service uses a dedicated Neon Postgres database for durable encrypted project records and artifacts. The Render static interface remains live at https://humanforge-web.onrender.com. The API service has not yet been provisioned, and its Neon DATABASE_URL must be configured as a secret. Do not mark deployment complete until the API is live, Postgres readiness passes, the frontend API URL and exact CORS origin are verified, and the frontend completes a live upload → pose → image-derived measurement → geometry → report → download → delete → restart-persistence test.

## Quality gate

Required before merging the draft pull request:
- Backend unit/integration suite passes on the latest commit.
- Frontend lint, TypeScript and production build pass on the latest commit.
- Render static-site deployment reaches live/ready.
- Render API reaches healthy readiness state after provisioning.
- Live cross-origin authenticated workflow passes.
- No secrets are committed to the repository.


## Implementation branch: operational and photographic evidence upgrade

| ID | Change | Verification status |
|---|---|---|
| HF-034 | Added per-photo user-declared view labels (front, left/right side, rear, three-quarter, unknown) and included them in the persisted evidence report | Backend integration test added; CI pending |
| HF-035 | Added exact SHA-256 duplicate-photo rejection so repeated uploads cannot be counted as independent views | Code implemented; regression test pending |
| HF-036 | Added conservative per-image resolution, exposure and blur heuristics with explicit warning semantics | Unit tests added; CI pending |
| HF-037 | Added acquisition-quality flags to the project report and frontend results panel | Frontend build pending |
| HF-038 | Strengthened readiness reporting to distinguish database/artifact-store connectivity from presence of the verified pose model asset | CI and live health check pending |
| HF-039 | Corrected README and technical-foundation descriptions to match Neon/Postgres persistence and temporary Render filesystem behavior | Documentation reconciled |
| HF-040 | Expanded GitHub Actions branch filters so implementation branches and rebuild-branch pull requests receive backend and frontend checks | CI trigger verification pending |

The acquisition-quality module is deliberately conservative. It does not infer body shape or assign reconstruction confidence. User-declared camera views are stored as metadata and are not represented as machine-verified orientations.

| HF-041 | Added a pinned Apache-2.0 MediaPipe Selfie Multiclass Segmenter for background, hair, body-skin, face-skin, clothes and accessories | Asset byte count/SHA-256 pinned; real CPU model smoke test added; CI pending |
| HF-042 | Added per-photo semantic region-area summaries and authenticated downloadable overlays; overlays are encrypted at rest with other project artifacts | Backend and frontend CI pending |
| HF-043 | Added segmentation model asset verification to Docker image build and API readiness | Docker build and live readiness pending |
| HF-044 | Added model catalog documenting provenance, license, known limitations and reconstruction-model licensing restrictions | Documentation committed |

## Remaining purpose-level work

The implementation above improves evidence capture and operational truthfulness; it does not complete anatomical reconstruction. The next engineering milestones remain camera calibration, view-aware landmark correspondence, multi-view triangulation, silhouette segmentation, continuous subject-specific surface fitting, detailed face/hand/foot models, mesh/rig quality, scan-ground-truth benchmarks, durable job execution, and object storage. These require separately licensed model assets and representative validation data. No such capability should be advertised as complete until its tests and benchmarks pass.
