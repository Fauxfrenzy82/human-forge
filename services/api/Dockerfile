FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    POSE_MODEL_PATH=/app/models/pose_landmarker_lite.task \\\n    SEGMENTATION_MODEL_PATH=/app/models/selfie_multiclass_256x256.tflite

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgles2 libegl1 libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
RUN python -c "from app.pose import ensure_model_asset; ensure_model_asset(); from app.segmentation import ensure_segmentation_model; ensure_segmentation_model()"

EXPOSE 8000
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port $PORT"]
