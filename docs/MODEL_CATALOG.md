# HumanForge model catalog and licensing

## Human-region segmentation

- Model: MediaPipe Selfie Multiclass Segmenter, 256 × 256.
- Artifact: `selfie_multiclass_256x256.tflite`.
- SHA-256: `c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0`.
- Size: 16,371,837 bytes.
- License: Apache License 2.0, as stated by the upstream Google model card and model repository.
- Classes: background, hair, body-skin, face-skin, clothes, accessories.
- Runtime: MediaPipe Tasks ImageSegmenter, CPU image mode.
- Asset policy: downloaded at image build/startup and verified against the pinned byte count and SHA-256; never silently accept a changed model binary.

This model provides semantic pixel labels. It does not recover hidden anatomy, distinguish muscle from fat, infer body depth, or provide anatomical measurements. The 256 × 256 segmentation is a coarse image-region signal and can misclassify boundaries, thin features, occluded regions, clothing, and varied capture conditions. The upstream model card reports mean IoU around 77% on its evaluation set; this is not a per-image accuracy guarantee.

## Pose estimation

- Model: MediaPipe Pose Landmarker Lite.
- Asset SHA-256 and byte count are pinned in `app/pose.py`.
- Outputs: 2D landmarks and model-relative 3D pose landmarks.
- Limits: model-relative coordinates are not calibrated multi-view metric geometry.

## Candidate body reconstruction models

SMPL/SMPL-X, FLAME, MANO, PIFuHD, ICON, ECON and related projects must be evaluated separately. Model weights, training data, source code and downstream commercial permissions can have different terms. Do not add a model to production until its exact license, redistribution rights, inference requirements and model provenance have been reviewed.

PIFuHD's published repository is CC-BY-NC 4.0 and recommends substantial GPU memory; it is not a suitable default for this CPU-only Render service or commercial use without further licensing. ICON and SMPL-X materials are restricted to non-commercial scientific research under their published terms. Those assets are not bundled into HumanForge.

## Required acceptance tests

A model is not accepted solely because it loads. Each adapter must have:
1. Pinned and verified model bytes.
2. A reproducible inference smoke test.
3. Output-schema and invalid-input tests.
4. Resource and latency measurements on the target host.
5. A subject-separated validation set with documented metrics.
6. A clear statement of what its outputs do and do not mean.
