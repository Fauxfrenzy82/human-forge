"""CPU MediaPipe Tasks Pose Landmarker adapter with a pinned, verified lite model."""
from pathlib import Path
from io import BytesIO
import hashlib
import logging
import os
import tempfile
import threading
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageOps

from .config import POSE_MODEL_PATH

logger = logging.getLogger("humanforge.pose")
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
MODEL_SHA256 = "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a"
MODEL_BYTES = 5_777_746
MODEL_LOCK = threading.Lock()
MODEL_VERIFIED = False

LANDMARK_NAMES = [
    "nose","left_eye_inner","left_eye","left_eye_outer","right_eye_inner","right_eye","right_eye_outer",
    "left_ear","right_ear","mouth_left","mouth_right","left_shoulder","right_shoulder","left_elbow",
    "right_elbow","left_wrist","right_wrist","left_pinky","right_pinky","left_index","right_index",
    "left_thumb","right_thumb","left_hip","right_hip","left_knee","right_knee","left_ankle","right_ankle",
    "left_heel","right_heel","left_foot_index","right_foot_index",
]

def ensure_model_asset() -> Path:
    global MODEL_VERIFIED
    with MODEL_LOCK:
        if MODEL_VERIFIED and POSE_MODEL_PATH.is_file():
            return POSE_MODEL_PATH
        POSE_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        if POSE_MODEL_PATH.is_file():
            digest = hashlib.sha256(POSE_MODEL_PATH.read_bytes()).hexdigest()
            if digest == MODEL_SHA256:
                MODEL_VERIFIED = True
                return POSE_MODEL_PATH
            POSE_MODEL_PATH.unlink()
        temp_path = POSE_MODEL_PATH.with_suffix(".download")
        digest = hashlib.sha256()
        size = 0
        try:
            with urlopen(MODEL_URL, timeout=45) as response, temp_path.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MODEL_BYTES:
                        raise RuntimeError("Pose model download exceeded its pinned size.")
                    digest.update(chunk)
                    output.write(chunk)
            if size != MODEL_BYTES or digest.hexdigest() != MODEL_SHA256:
                raise RuntimeError("Pose model checksum or size verification failed.")
            os.replace(temp_path, POSE_MODEL_PATH)
            MODEL_VERIFIED = True
            return POSE_MODEL_PATH
        except Exception:
            temp_path.unlink(missing_ok=True)
            logger.exception("pose_model_asset_download_or_verification_failed")
            raise

def _read_image(source: Path | bytes):
    if isinstance(source, bytes):
        image = Image.open(BytesIO(source))
    else:
        image = Image.open(source)
    with image:
        oriented = ImageOps.exif_transpose(image).convert("RGB")
        return np.asarray(oriented,dtype=np.uint8).copy(), oriented.size

def analyze_poses(image_paths: list[Path | bytes]) -> list[dict]:
    try:
        import mediapipe as mp
        model_path = ensure_model_asset()
        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
        )
        results = []
        with mp.tasks.vision.PoseLandmarker.create_from_options(options) as estimator:
            for image_path in image_paths:
                try:
                    pixels, (width, height) = _read_image(image_path)
                    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=pixels)
                    result = estimator.detect(mp_image)
                    if not result.pose_landmarks:
                        results.append({"status":"no_pose_detected","image_width":width,"image_height":height,"landmarks":[]})
                        continue
                    points = result.pose_landmarks[0]
                    world_points = result.pose_world_landmarks[0] if result.pose_world_landmarks else []
                    landmarks = []
                    for index, point in enumerate(points):
                        world = world_points[index] if index < len(world_points) else None
                        landmarks.append({
                            "name":LANDMARK_NAMES[index],
                            "x_normalized":round(float(point.x),6),
                            "y_normalized":round(float(point.y),6),
                            "z_relative":round(float(point.z),6),
                            "visibility":round(float(getattr(point,"visibility",0.0) or 0.0),5),
                            "presence":round(float(getattr(point,"presence",0.0) or 0.0),5),
                            "world_x_m":round(float(world.x),6) if world else None,
                            "world_y_m":round(float(world.y),6) if world else None,
                            "world_z_m":round(float(world.z),6) if world else None,
                            "evidence_class":"inferred",
                            "provenance":"MediaPipe Pose Landmarker Lite; image-space and model-relative 3D landmarks, not camera-calibrated multi-view anatomy",
                        })
                    results.append({
                        "status":"pose_detected","model":"MediaPipe Pose Landmarker Lite",
                        "model_sha256":MODEL_SHA256,"image_width":width,"image_height":height,
                        "landmark_count":len(landmarks),"landmarks":landmarks,
                    })
                except Exception:
                    logger.exception("pose_inference_failed image=%s", getattr(image_path,"name","uploaded-image"))
                    results.append({"status":"inference_error","landmarks":[]})
        return results
    except Exception:
        logger.exception("pose_model_initialization_failed")
        return [{"status":"inference_error","landmarks":[]} for _ in image_paths]

def analyze_pose(image_path: Path) -> dict:
    return analyze_poses([image_path])[0]
