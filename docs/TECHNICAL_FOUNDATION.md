# Technical foundation

## Inverse problem

For image i, the observation model is I_i = R(G, M, L, C_i, P_i) + noise. Geometry G, material M, lighting L, camera C and pose P jointly explain pixels. A single projection is underdetermined: multiple 3D bodies can explain the same silhouette and visible texture. HumanForge therefore never labels unobserved anatomy as measured fact.

## Evidence classes

- observed: directly visible and detected in an image, with detector and confidence metadata
- supplied: explicitly entered by the user or measured externally
- derived: computed deterministically from supplied/observed evidence
- inferred: estimated from a declared prior/model
- unknown: not constrained enough to estimate responsibly

Each measurement records value, unit, evidence class, uncertainty, and provenance.

## Scale and coordinates

The geometry API uses metres and a Y-up coordinate convention. Supplied stature anchors global scale. Pixel height alone does not determine metric scale without camera calibration or a known reference. The initial proxy uses stature and explicit segment/circumference measurements where provided; defaults are marked inferred and low confidence.

## Pixel-field analysis

The CPU pipeline computes image-wide luminance, chroma, gradient, edge-density, entropy, and sharpness signals. A GrabCut foreground extraction is returned only as a candidate mask with heuristic confidence; it is not semantic anatomy. Pixel coordinates are not physical dimensions without calibration or a known scale reference.

## Constrained mathematical fit

The proxy's vertical chain is fit with bounded equality-constrained weighted least squares. The objective regularizes segment lengths toward explicit priors while enforcing total stature and, when supplied, inseam closure. The fitted values remain inferred unless independently measured. The fitted chain drives proxy placement but does not establish individualized anatomy.

## Parametric proxy

The current mesh is a collection of anatomical-region ellipsoids. It is useful for verifying scale, profile inputs, GLB transport, and 3D viewer integration. It is not a scan-quality surface, not a medically accurate model, and not a photogrammetric reconstruction. The current branch uses the optimized vertical chain to close the proxy to stature.

## Optimization target

A future reconstruction objective can combine robust image reprojection, anthropometric constraints, anatomical plausibility, surface regularity, and measurement constraints:

E = w_img E_img + w_anat E_anat + w_prop E_prop + w_smooth E_smooth + w_meas E_meas.

Weights must be calibrated on held-out scans, not selected only for visual appeal.

## Age and morphology

Age bands are computational priors, not biological diagnoses or deterministic predictors. Developmental morphology must be modeled separately from adult morphology. For minors, keep the output age-appropriate and avoid extrapolating adult proportions. Current code stores age band but does not synthesize detailed age-specific anatomy.

## Model adapters and licensing

SMPL/SMPL-X, FLAME, MANO, PIFuHD, ECON, ICON, and newer reconstruction systems are candidate adapters, not bundled dependencies. Their code, weights, training data, and commercial permissions have separate terms. Verify each license and asset agreement before integration or commercial deployment.

## Validation

Required future benchmarks: stature error, landmark error, segment-length error, surface-to-scan distance, normal consistency, identity consistency across views, age-band stratification, and calibrated uncertainty coverage. Split by subject, not by image, to prevent identity leakage.
