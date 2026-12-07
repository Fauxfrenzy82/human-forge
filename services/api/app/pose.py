"""CPU-only 2D human pose landmark extraction using MediaPipe Pose.

These landmarks are model inferences, not ground-truth measurements or 3D anatomy.
"""
from pathlib import Path
import logging
import numpy as np
from PIL import Image, ImageOps

logger = logging.getLogger("humanforge.pose")

def analyze_poses(image_paths: list[Path]) -> list[dict]:
    try:
        import mediapipe as mp
    except ImportError:
        return [{"status":"unavailable","reason":"mediapipe_dependency_missing","landmarks":[]} for _ in image_paths]
    pose_api = mp.solutions.pose
    results = []
    try:
        with pose_api.Pose(
            static_image_mode=True,
            model_complexity=0,
            enable_segmentation=False,
            min_detection_confidence=0.5,
        ) as estimator:
            for image_path in image_paths:
                try:
                    with Image.open(image_path) as source:
                        image = ImageOps.exif_transpose(source).convert("RGB")
                        width, height = image.size
                        pixels = np.asarray(image)
                    result = estimator.process(pixels)
                    if not result.pose_landmarks:
                        results.append({"status":"no_pose_detected","image_width":width,"image_height":height,"landmarks":[]})
                        continue
                    landmarks = []
                    for index, point in enumerate(result.pose_landmarks.landmark):
                        landmarks.append({
                            "name":pose_api.PoseLandmark(index).name.lower(),
                            "x_normalized":round(float(point.x),6),
                            "y_normalized":round(float(point.y),6),
                            "z_relative":round(float(point.z),6),
                            "visibility":round(float(point.visibility),5),
                            "evidence_class":"inferred",
                            "provenance":"MediaPipe Pose lite 2D image landmark inference; not calibrated 3D geometry",
                        })
                    results.append({
                        "status":"pose_detected","model":"MediaPipe Pose Lite","model_complexity":0,
                        "image_width":width,"image_height":height,"landmark_count":len(landmarks),"landmarks":landmarks,
                    })
                except Exception:
                    logger.exception("pose_inference_failed image=%s", image_path.name)
                    results.append({"status":"inference_error","landmarks":[]})
    except Exception:
        logger.exception("pose_model_initialization_failed")
        return [{"status":"inference_error","landmarks":[]} for _ in image_paths]
    return results

def analyze_pose(image_path: Path) -> dict:
    return analyze_poses([image_path])[0]
