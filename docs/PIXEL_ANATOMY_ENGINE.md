# Pixel-to-Anatomy Engine: implemented scope

## What is implemented in this branch

### Pixel-field analysis

Each uploaded image is EXIF-oriented, resized only for analysis when its longest side exceeds 1,400 pixels, and examined as one shared pixel field. The CPU analysis computes luminance entropy, Lab chroma spread, Sobel gradient magnitude, Canny edge density, and Laplacian variance. These describe image properties; they are not quality scores or proof that missing details can be recovered.

OpenCV GrabCut produces a candidate foreground mask initialized from a central rectangle. The largest connected component is summarized as a normalized bounding box, height/width ratio, and ten-band horizontal width profile. The result is deliberately labelled a candidate mask with a heuristic confidence value. It is not a semantic human segmentation model and must not be treated as an anatomical contour until validated.

### Mathematical geometry fit

The vertical proxy chain is represented by six unknown segment lengths: head, neck, torso, thigh, lower leg, and vertical foot contribution.

The engine solves a bounded, equality-constrained, weighted least-squares problem. Its objective penalizes deviation from declared population-prior ratios, while equality constraints enforce total stature and, when supplied, the thigh-plus-lower-leg inseam. The equality-constrained solution is computed through a small KKT/normal-equation system using NumPy, with an active-set bound correction.

This makes the proxy geometrically self-consistent and auditable. It does not turn population priors into measured anatomy. All fitted segments remain inferred unless independently measured.

### 3D proxy integration

The optimized vertical chain now positions the existing CPU ellipsoid proxy, so its head-to-foot stack closes to the supplied stature. Existing explicit circumference and width inputs still control their corresponding proxy dimensions. GLB export remains in metres.

## API and UI

- POST /v1/projects/reconstruct now returns pixel diagnostics for every image and a mathematical_fit object.
- GET /health reports pixel analysis enabled and explicitly reports semantic anatomy and multi-view reconstruction as not enabled.
- The workspace displays image diagnostics, candidate-mask status, and fitted segment values with the constraint residual.
- The project report persists the analysis alongside the original evidence records.

## Known limits

This branch does not yet contain a trained human semantic segmentation model, pose/landmark detector, calibrated camera solver, multi-view feature correspondence, triangulation, bundle adjustment, dense human surface reconstruction, or scan-ground-truth validation. The candidate silhouette is not used as if it were a reliable body contour. Pixel coordinates are never converted to centimetres without calibration or a known scale reference.

A genuine individualized reconstruction milestone requires:
1. A validated person mask and anatomical landmark detector.
2. Camera calibration and pose/view correspondence.
3. Multi-view triangulation or a licensed parametric model adapter.
4. Surface fitting against all available views.
5. Held-out comparison against calibrated 3D scans, including landmark, segment, surface and uncertainty metrics.

## CPU and privacy

The new processing is CPU-based. OpenCV is installed as a headless dependency; no GPU runtime is required. Original uploads remain in the existing temporary local upload store. The existing storage and privacy limitations still apply; this change does not add durable private storage or retention controls.
