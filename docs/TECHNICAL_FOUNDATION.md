# Technical foundation

## Inverse problem

For image i, the observation model is I_i = R(G, M, L, C_i, P_i) + noise. Geometry G, material M, lighting L, camera C and pose P jointly explain pixels. A single projection is underdetermined: multiple 3D bodies can explain the same silhouette and visible texture. HumanForge therefore never labels unobserved anatomy as measured fact.

## Current image evidence adapter

The CPU pipeline uses MediaPipe Pose Landmarker Lite in image mode. It returns up to 33 normalized image-space landmarks plus model-relative 3D world landmarks. The image-derived measurement adapter prefers model-relative 3D world-landmark distances, falling back to normalized x/y distances when world coordinates are unavailable. Distances are scaled to supplied stature. These model-relative coordinates are not camera-calibrated or triangulated across separate views. Visibility and presence are model quality signals, not calibrated probabilities of anatomical correctness.

Each photograph now carries an explicit user-declared view label (front, left side, right side, rear, three-quarter, or unknown). Exact duplicate files are rejected so repeated uploads cannot masquerade as independent evidence. A separate acquisition-quality adapter reports basic resolution, exposure and blur heuristics. These flags are warnings only: they are not calibrated anatomical confidence, and view labels are not automatically verified.

The adapter feeds model-relative 3D landmark distances (or normalized 2D fallback distances) into rough stature-scaled segment estimates (shoulder/hip width, torso, thighs, lower legs, arms and feet). Explicit user measurements override image estimates; image estimates override generic ratio priors. Vertical segment estimates are renormalized to the supplied stature, with supplied inseam fixing the thigh/shin total. These estimates influence the proxy but remain approximate. The adapter does not estimate camera intrinsics/extrinsics, verify user-declared view orientation, match landmarks across views, triangulate 3D joints, or deform a continuous surface. A detected landmark remains an inferred image observation rather than a 3D anatomical measurement.

## Evidence classes

- observed: directly visible source evidence, such as an uploaded image
- supplied: explicitly entered by the user or measured externally
- derived: computed deterministically from supplied/observed evidence
- inferred: estimated by a declared prior or model, with model provenance and confidence semantics
- unknown: not constrained enough to estimate responsibly

Every generated measurement records value, unit, evidence class, confidence when meaningful, and provenance. No confidence is fabricated for generic anthropometric priors; their confidence is null until calibrated.

## Scale and coordinates

The geometry API uses metres and a Y-up coordinate convention. Supplied stature anchors global scale. Pixel height alone does not determine metric scale without camera calibration or a known reference. The initial proxy uses stature and explicit segment/circumference measurements where provided; defaults are generic ratio priors and are marked inferred.

## Parametric proxy

The current mesh is a collection of anatomical-region ellipsoids. It verifies scale anchoring, profile input propagation, GLB serialization, and 3D viewer transport. It is not a scan-quality surface, not a medically accurate model, and not a photogrammetric reconstruction. Supplied inseam changes the proxy's thigh/shin split; it is not merely retained as metadata.

## Optimization target

A future reconstruction objective can combine robust image reprojection, silhouette overlap, anthropometric constraints, anatomical plausibility, surface regularity, and measurement constraints:

E = w_img E_img + w_sil E_sil + w_anat E_anat + w_prop E_prop + w_smooth E_smooth + w_meas E_meas.

Weights must be calibrated on held-out scans, not selected only for visual appeal.

## Age and morphology

Age bands and anatomical configuration are metadata in the current implementation, not biological diagnoses or deterministic predictors. Developmental morphology must be modeled separately from adult morphology. For minors, keep output age-appropriate and avoid extrapolating adult proportions. No detailed age-specific anatomy is synthesized.

## Model adapters and licensing

SMPL/SMPL-X, FLAME, MANO, PIFuHD, ECON, ICON, and newer reconstruction systems are candidate adapters, not bundled weights. Their code, weights, training data, and commercial permissions have separate terms. Verify each license and asset agreement before integration or commercial deployment.

## Storage and deployment boundary

Production project metadata and encrypted image/model/report artifacts are stored in Neon/Postgres. SQLite is local-development-only. The Render API filesystem is temporary. The current API remains single-instance because reconstruction uses an in-process CPU semaphore; durable jobs and private object storage are needed before horizontal scaling. Project bearer tokens are stored only as SHA-256 hashes. The token is returned once at creation and must be kept by the client.

## Validation

Current automated checks cover project-token authorization, metadata deletion, inseam propagation, and basic mesh integrity. Required future benchmarks include stature error, 2D landmark error, triangulated 3D joint error, segment-length error, surface-to-scan distance, normal consistency, identity consistency across views, age-band stratification, and calibrated uncertainty coverage. Split by subject, not by image, to prevent identity leakage.
