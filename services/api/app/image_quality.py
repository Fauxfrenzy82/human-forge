"""Conservative photographic quality diagnostics.

These checks describe image acquisition quality only. They are not estimates of
anatomical accuracy, reconstruction confidence, or whether a body is measurable.
"""
from io import BytesIO

import numpy as np
from PIL import Image, ImageOps


def assess_image_quality(image_bytes: bytes) -> dict:
    with Image.open(BytesIO(image_bytes)) as source:
        image = ImageOps.exif_transpose(source).convert("L")
        width, height = image.size
        image.thumbnail((512, 512))
        pixels = np.asarray(image, dtype=np.float32)

    brightness = float(pixels.mean())
    dark_fraction = float(np.mean(pixels < 20))
    bright_fraction = float(np.mean(pixels > 245))
    # A small discrete Laplacian is used as a blur warning, not a calibrated
    # sharpness score. Resizing makes the heuristic less resolution-dependent.
    laplacian = (
        -4.0 * pixels[1:-1, 1:-1]
        + pixels[:-2, 1:-1]
        + pixels[2:, 1:-1]
        + pixels[1:-1, :-2]
        + pixels[1:-1, 2:]
    )
    sharpness = float(laplacian.var()) if laplacian.size else 0.0

    flags = []
    if min(width, height) < 480:
        flags.append("low_resolution")
    if brightness < 35 or dark_fraction > 0.45:
        flags.append("underexposed")
    if brightness > 220 or bright_fraction > 0.45:
        flags.append("overexposed")
    if sharpness < 18:
        flags.append("possible_blur")
    if width / max(height, 1) > 1.8 or height / max(width, 1) > 2.8:
        flags.append("unusual_aspect_ratio")

    return {
        "width": width,
        "height": height,
        "mean_luminance_0_255": round(brightness, 2),
        "laplacian_variance_heuristic": round(sharpness, 2),
        "flags": flags,
        "quality_class": "review_required" if flags else "no_basic_quality_warning",
        "interpretation": "Acquisition heuristics only; not anatomical or reconstruction confidence.",
    }
