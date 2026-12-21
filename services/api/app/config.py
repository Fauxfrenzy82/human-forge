import os
from pathlib import Path

def _int_env(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}")
    return value

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(DATA_DIR / "uploads")))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "humanforge.sqlite3")))
MAX_UPLOAD_MB = _int_env("MAX_UPLOAD_MB", 20, 1, 250)
MAX_TOTAL_UPLOAD_MB = _int_env("MAX_TOTAL_UPLOAD_MB", 80, MAX_UPLOAD_MB, 1000)
MAX_IMAGES = _int_env("MAX_IMAGES", 8, 1, 32)
MAX_CONCURRENT_RECONSTRUCTIONS = _int_env("MAX_CONCURRENT_RECONSTRUCTIONS", 1, 1, 4)
MAX_IMAGE_PIXELS = _int_env("MAX_IMAGE_PIXELS", 40000000, 1000000, 200000000)
CORS_ORIGINS = [x.strip().rstrip("/") for x in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if x.strip()]
APP_ENV = os.getenv("APP_ENV", "development").lower()

POSE_MODEL_PATH = Path(os.getenv("POSE_MODEL_PATH", str(DATA_DIR / "pose_landmarker_lite.task")))
SEGMENTATION_MODEL_PATH = Path(os.getenv("SEGMENTATION_MODEL_PATH", str(DATA_DIR / "selfie_multiclass_256x256.tflite")))
