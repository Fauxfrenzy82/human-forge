# HumanForge

HumanForge is an evidence-aware human reconstruction workspace. It combines image intake, calibrated anthropometry, parametric geometry, uncertainty/provenance tracking, and export adapters.

## Current implementation boundary

This repository contains a working CPU-first foundation: a Next.js project workspace and a FastAPI geometry service. The current geometry engine produces a dimensionally scaled, editable parametric proxy mesh from supplied measurements. It does **not** claim to infer hidden anatomy or recover a person's exact body from one photograph. Image uploads are validated and stored temporarily for the analysis pipeline; image-based landmark inference is an adapter boundary to be implemented and evaluated against licensed models/datasets.

Every generated value is classified as observed, user-supplied, derived, inferred, or unknown. Unknown regions remain explicitly uncertain.

## Stack

- Web: Next.js App Router, TypeScript, Tailwind, Three.js / React Three Fiber
- API: Python 3.11+, FastAPI, Pydantic, NumPy, trimesh, Pillow
- Geometry: metres internally; GLB export in metres
- Deployment: Vercel for `apps/web`; Render for `services/api`

## Local development

### API
```bash
cd services/api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Web
```bash
cd apps/web
npm install
cp .env.example .env.local
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000`.

## Deploy

- Import this repository into Vercel and set Root Directory to `apps/web`.
- Create a Render Web Service from this repository with Root Directory `services/api`, build command `pip install -r requirements.txt`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Set API `CORS_ORIGINS` to the deployed Vercel origin(s).
- Set Vercel `NEXT_PUBLIC_API_URL` to the Render API URL.

## Data and privacy

Uploaded photographs are sensitive. The API currently uses temporary local storage and a configurable upload limit. Do not treat this as production-grade durable/private storage. Before public launch, add authenticated projects, private object storage, retention/deletion workflows, malware scanning, rate limits, and explicit consent. Avoid uploading photographs of minors unless you have the appropriate authority and safeguards.

## Roadmap

1. Calibrated photo ingestion, camera/EXIF handling, pose and landmark detection.
2. Multi-view correspondence, camera solving, triangulation, and bundle adjustment.
3. Population-calibrated anthropometric priors and age-aware morphology.
4. Replaceable adapters for licensed body/face/hand models.
5. Surface/material reconstruction, rigging, validation, and Blender/FBX/USD export.
6. Benchmarking with scan ground truth and uncertainty calibration.

See [docs/TECHNICAL_FOUNDATION.md](docs/TECHNICAL_FOUNDATION.md).
