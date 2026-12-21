"""Pinned MediaPipe multiclass human-region segmentation adapter.

Classes: background, hair, body-skin, face-skin, clothes, accessories.
The model provides semantic image regions, not anatomy, depth, or body geometry.
"""
from io import BytesIO
from pathlib import Path
import hashlib
import logging
import os
import tempfile
import threading
from urllib.request import urlopen

import mediapipe as mp
import numpy as np
from PIL import Image, ImageOps

from .config import SEGMENTATION_MODEL_PATH

logger = logging.getLogger("humanforge.segmentation")
MODEL_URL = "https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Multiclass/resolve/main/selfie_multiclass_256x256.tflite"
MODEL_SHA256 = "c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0"
MODEL_BYTES = 16_371_837
MODEL_LOCK = threading.Lock()
MODEL_VERIFIED = False
CLASS_NAMES = ("background", "hair", "body_skin", "face_skin", "clothes", "accessories")


def ensure_segmentation_model() -> Path:
    global MODEL_VERIFIED
    with MODEL_LOCK:
        if MODEL_VERIFIED and SEGMENTATION_MODEL_PATH.is_file():
            return SEGMENTATION_MODEL_PATH
        SEGMENTATION_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        if SEGMENTATION_MODEL_PATH.is_file():
            digest = hashlib.sha256(SEGMENTATION_MODEL_PATH.read_bytes()).hexdigest()
            if digest == MODEL_SHA256:
                MODEL_VERIFIED = True
                return SEGMENTATION_MODEL_PATH
            SEGMENTATION_MODEL_PATH.unlink()
        temp_path = SEGMENTATION_MODEL_PATH.with_suffix(".download")
        digest = hashlib.sha256()
        size = 0
        try:
            with urlopen(MODEL_URL, timeout=60) as response, temp_path.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MODEL_BYTES:
                        raise RuntimeError("Human-region segmentation model exceeded its pinned size.")
                    digest.update(chunk)
                    output.write(chunk)
            if size != MODEL_BYTES or digest.hexdigest() != MODEL_SHA256:
                raise RuntimeError("Human-region segmentation model checksum or size verification failed.")
            os.replace(temp_path, SEGMENTATION_MODEL_PATH)
            MODEL_VERIFIED = True
            return SEGMENTATION_MODEL_PATH
        except Exception:
            temp_path.unlink(missing_ok=True)
            logger.exception("segmentation_model_asset_download_or_verification_failed")
            raise


def _image_array(source: bytes) -> np.ndarray:
    with Image.open(BytesIO(source)) as image:
        oriented = ImageOps.exif_transpose(image).convert("RGB")
        return np.asarray(oriented, dtype=np.uint8).copy()


def summarize_category_mask(mask: np.ndarray) -> dict:
    values = np.squeeze(np.asarray(mask, dtype=np.uint8))
    if values.ndim != 2 or values.size == 0:
        raise ValueError(f"Segmentation category mask must reduce to a non-empty 2D array; received shape {np.asarray(mask).shape}.")
    counts = np.bincount(values.reshape(-1), minlength=len(CLASS_NAMES))[:len(CLASS_NAMES)]
    total = int(counts.sum())
    fractions = {name: round(int(count) / total, 6) for name, count in zip(CLASS_NAMES, counts)}
    return {
        "mask_width": int(values.shape[1]),
        "mask_height": int(values.shape[0]),
        "category_area_fraction": fractions,
        "person_related_area_fraction": round(1.0 - fractions["background"], 6),
        "model": "MediaPipe Selfie Multiclass Segmenter 256x256",
        "model_sha256": MODEL_SHA256,
        "interpretation": "Semantic pixel classes only; not anatomical boundaries, body measurements, or reconstruction confidence.",
    }


def render_segmentation_overlay(source: bytes, mask: np.ndarray) -> bytes:
    """Create a bounded, inspectable semantic overlay for the project artifact store."""
    with Image.open(BytesIO(source)) as original:
        base = ImageOps.exif_transpose(original).convert("RGB")
        base.thumbnail((512, 512))
        mask_image = Image.fromarray(np.asarray(mask, dtype=np.uint8)).resize(
            base.size, resample=Image.Resampling.NEAREST
        )
    labels = np.asarray(mask_image, dtype=np.uint8)
    rgba = np.zeros((labels.shape[0], labels.shape[1], 4), dtype=np.uint8)
    palette = {
        1: (255, 178, 64, 145),
        2: (75, 205, 130, 145),
        3: (75, 165, 255, 165),
        4: (245, 90, 135, 130),
        5: (185, 145, 245, 150),
    }
    for category, color in palette.items():
        rgba[labels == category] = color
    overlay = Image.fromarray(rgba, mode="RGBA")
    composite = Image.alpha_composite(base.convert("RGBA"), overlay)
    output = BytesIO()
    composite.save(output, format="PNG", optimize=True)
    return output.getvalue()


def analyze_segmentations(image_bytes: list[bytes]) -> list[dict]:
    model_path = ensure_segmentation_model()
    options = mp.tasks.vision.ImageSegmenterOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        output_category_mask=True,
        output_confidence_masks=False,
    )
    results = []
    with mp.tasks.vision.ImageSegmenter.create_from_options(options) as segmenter:
        for index, source in enumerate(image_bytes):
            try:
                pixels = _image_array(source)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=pixels)
                result = segmenter.segment(mp_image)
                if result.category_mask is None:
                    raise RuntimeError("Segmenter returned no category mask.")
                category_mask = np.squeeze(result.category_mask.numpy_view().copy())
                summary = summarize_category_mask(category_mask)
                summary["status"] = "segmentation_completed"
                summary["_preview_png"] = render_segmentation_overlay(source, category_mask)
                results.append(summary)
            except Exception:
                logger.exception("human_region_segmentation_failed image_index=%d", index)
                results.append({
                    "status": "inference_error",
                    "model": "MediaPipe Selfie Multiclass Segmenter 256x256",
                    "interpretation": "No usable segmentation result; no region areas inferred.",
                })
    return results
