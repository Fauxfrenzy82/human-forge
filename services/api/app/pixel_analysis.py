"""CPU-first, evidence-preserving pixel analysis for HumanForge.

The segmentation is explicitly a candidate mask, not an anatomical truth label.
No pixel measurement is converted to centimetres without calibrated camera scale.
"""
from __future__ import annotations

from io import BytesIO
import math

import cv2
import numpy as np
from PIL import Image, ImageOps


def analyze_image_bytes(raw: bytes, max_side: int = 1400) -> dict:
    with Image.open(BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    original_width, original_height = image.size
    scale = min(1.0, max_side / max(original_width, original_height))
    if scale < 1.0:
        image = image.resize((round(original_width * scale), round(original_height * scale)), Image.Resampling.LANCZOS)

    rgb = np.asarray(image, dtype=np.uint8)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    height, width = gray.shape

    # Pixel-level signals are computed over the same image, not as sequential
    # enhancement passes: luminance, chroma, gradients, edges and local texture.
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    gradient = cv2.magnitude(gx, gy)
    laplacian_variance = float(cv2.Laplacian(gray, cv2.CV_32F).var())
    edge_density = float(np.mean(cv2.Canny(gray, 70, 150) > 0))
    luminance = gray.astype(np.float32) / 255.0
    luminance_entropy = _entropy(gray)
    chroma_spread = float(np.std(lab[:, :, 1:3].astype(np.float32)))
    gradient_mean = float(np.mean(gradient))

    mask = np.zeros((height, width), dtype=np.uint8)
    bg_model = np.zeros((1, 65), dtype=np.float64)
    fg_model = np.zeros((1, 65), dtype=np.float64)
    margin_x, margin_y = max(1, round(width * .035)), max(1, round(height * .015))
    rect = (margin_x, margin_y, max(1, width - 2 * margin_x), max(1, height - 2 * margin_y))
    segmentation_status = "unavailable"
    foreground_ratio = None
    silhouette = None
    confidence = 0.0
    try:
        cv2.grabCut(rgb, mask, rect, bg_model, fg_model, 3, cv2.GC_INIT_WITH_RECT)
        candidate = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(candidate, 8)
        if count > 1:
            component = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            area = int(stats[component, cv2.CC_STAT_AREA])
            x, y, box_w, box_h = (int(v) for v in stats[component, :4])
            ratio = area / float(width * height)
            if .035 <= ratio <= .92 and box_h >= height * .25 and box_w >= width * .06:
                foreground_ratio = round(ratio, 5)
                silhouette = {
                    "bbox_normalized": [round(x / width, 5), round(y / height, 5), round(box_w / width, 5), round(box_h / height, 5)],
                    "height_to_width_ratio": round(box_h / max(box_w, 1), 5),
                    "horizontal_width_profile": _width_profile(labels == component),
                    "pixel_area": area,
                }
                # Heuristic quality indicator only; not a calibrated probability.
                centrality = 1.0 - min(1.0, abs((x + box_w / 2) / width - .5) * 2)
                fill = min(1.0, ratio / .18) * min(1.0, .88 / max(ratio, .01))
                confidence = round(max(0.0, min(1.0, .55 * centrality + .45 * fill)), 3)
                segmentation_status = "candidate-mask"
            else:
                segmentation_status = "low-confidence-mask"
        else:
            segmentation_status = "empty-mask"
    except cv2.error:
        segmentation_status = "segmentation-failed"

    return {
        "analysis_version": "pixel-field-0.1",
        "status": "analyzed",
        "original_dimensions_px": [original_width, original_height],
        "analysis_dimensions_px": [width, height],
        "signals": {
            "laplacian_variance_sharpness": round(laplacian_variance, 4),
            "edge_density": round(edge_density, 5),
            "mean_gradient_magnitude": round(gradient_mean, 4),
            "luminance_entropy_bits": round(luminance_entropy, 4),
            "chroma_spread_lab": round(chroma_spread, 4),
        },
        "segmentation": {
            "method": "opencv-grabcut-central-rectangle",
            "status": segmentation_status,
            "candidate_confidence_heuristic": confidence,
            "foreground_ratio": foreground_ratio,
            "silhouette": silhouette,
        },
        "limitations": [
            "The foreground mask is a candidate silhouette, not a semantic anatomical segmentation.",
            "Pixel dimensions are not physical dimensions without camera calibration or a known scale reference.",
            "Blur and edge statistics describe image signals; they do not prove recoverable anatomical detail.",
        ],
    }


def _entropy(gray: np.ndarray) -> float:
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    probabilities = hist[hist > 0] / hist.sum()
    return float(-np.sum(probabilities * np.log2(probabilities)))


def _width_profile(mask: np.ndarray, bands: int = 10) -> list[float | None]:
    height, width = mask.shape
    values: list[float | None] = []
    for index in range(bands):
        y0, y1 = round(index * height / bands), max(round((index + 1) * height / bands), round(index * height / bands) + 1)
        rows = np.flatnonzero(np.any(mask[y0:y1], axis=1))
        if rows.size == 0:
            values.append(None)
            continue
        row = mask[y0 + int(rows[len(rows) // 2])]
        xs = np.flatnonzero(row)
        values.append(round(float((xs[-1] - xs[0] + 1) / width), 5) if xs.size else None)
    return values
