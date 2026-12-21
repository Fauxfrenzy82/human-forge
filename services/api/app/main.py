import asyncio, hashlib, json, logging, os, re, shutil, tempfile, uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from PIL import Image, ImageOps, UnidentifiedImageError
from .config import UPLOAD_DIR, MAX_UPLOAD_MB, MAX_TOTAL_UPLOAD_MB, MAX_IMAGES, MAX_IMAGE_PIXELS, MAX_CONCURRENT_RECONSTRUCTIONS, CORS_ORIGINS, APP_ENV, POSE_MODEL_PATH, SEGMENTATION_MODEL_PATH
from .anthropometry import baseline_dimensions, validate_height, validate_measurement_consistency
from .image_measurements import estimate_body_measurements
from .image_quality import assess_image_quality
from .geometry import build_proxy, validate_scene, validate_exported_glb
from .pose import analyze_poses, ensure_model_asset
from .segmentation import analyze_segmentations, ensure_segmentation_model
from .schemas import SubjectInput, EvidenceValue
from .crypto import encryption_enabled, encrypt_bytes, decrypt_bytes, require_encryption_key
from .blueprint import build_blueprint_svg
from .store import initialize_store, issue_project_token, save_project, save_artifact, get_artifact, get_project, authorize_project, delete_project, database_ready

logging.basicConfig(level=os.getenv("LOG_LEVEL","INFO"))
logger=logging.getLogger("humanforge.api")
@asynccontextmanager
async def lifespan(app: FastAPI):
    UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
    require_encryption_key(APP_ENV)
    ensure_model_asset()
    ensure_segmentation_model()
    initialize_store()
    # The API filesystem is deliberately temporary. Durable project records and
    # encrypted artifacts live in Postgres, so a restart must never infer that a
    # project is missing merely because its local working directory disappeared.
    for path in UPLOAD_DIR.iterdir():
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.is_file() and path.name.startswith("hf-upload-"):
            path.unlink(missing_ok=True)
    yield

app=FastAPI(title="HumanForge API",version="0.3.0",description="Evidence-aware human image analysis and parametric geometry workspace.",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=CORS_ORIGINS,allow_credentials=False,allow_methods=["GET","POST","DELETE","OPTIONS"],allow_headers=["Content-Type","X-Project-Token"])

@app.middleware("http")
async def security_headers(request, call_next):
    response=await call_next(request)
    response.headers.setdefault("X-Content-Type-Options","nosniff")
    response.headers.setdefault("X-Frame-Options","DENY")
    response.headers.setdefault("Referrer-Policy","no-referrer")
    response.headers.setdefault("Cache-Control","no-store")
    return response
MEASUREMENT_KEYS={"shoulder_width_cm","chest_circumference_cm","waist_circumference_cm","hip_circumference_cm","hip_width_cm","inseam_cm","hand_length_cm","foot_length_cm"}
PROJECT_ID_RE=re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
RECONSTRUCTION_SLOTS=asyncio.Semaphore(MAX_CONCURRENT_RECONSTRUCTIONS)

async def reconstruction_slot():
    try:
        await asyncio.wait_for(RECONSTRUCTION_SLOTS.acquire(), timeout=0.25)
    except asyncio.TimeoutError as exc:
        raise HTTPException(503,"The CPU reconstruction worker is busy. Retry shortly.",headers={"Retry-After":"10"}) from exc
    try:
        yield
    finally:
        RECONSTRUCTION_SLOTS.release()

@app.get("/")
def root():
    return {"name":"HumanForge API","version":"0.3.0","docs":"/docs","health":"/health/ready"}

@app.get("/health")
@app.get("/health/live")
def liveness():
    return {"status":"alive","version":"0.2.0"}

@app.get("/health/ready")
def readiness():
    db_ok=database_ready()
    pose_model_ok=POSE_MODEL_PATH.is_file()
    segmentation_model_ok=SEGMENTATION_MODEL_PATH.is_file()
    storage_ok=db_ok
    ready=db_ok and pose_model_ok and segmentation_model_ok
    payload={"status":"ready" if ready else "degraded","database":"ok" if db_ok else "unavailable","artifact_store":"database-backed" if storage_ok else "unavailable","pose_model":"verified_asset_present" if pose_model_ok else "missing","human_region_segmentation_model":"verified_asset_present" if segmentation_model_ok else "missing","engine":"cpu-parametric-proxy-with-multiclass-segmentation","reconstruction_scope":"pose landmarks and semantic image regions plus parametric proxy; not camera-calibrated multi-view anatomy"}
    return payload if ready else Response(content=json.dumps(payload),status_code=503,media_type="application/json")

def _validate_id(project_id):
    if not PROJECT_ID_RE.fullmatch(project_id):
        raise HTTPException(404,"Project not found.")

def _require_project(project_id, token):
    _validate_id(project_id)
    if not authorize_project(project_id,token):
        raise HTTPException(404,"Project not found.")
    report=get_project(project_id)
    if report is None:
        raise HTTPException(404,"Project not found.")
    return report

def _parse_image_views(raw, count):
    allowed={"front","left_side","right_side","rear","three_quarter","unknown"}
    try:
        views=json.loads(raw or "[]")
    except json.JSONDecodeError as exc:
        raise HTTPException(422,"Image view labels must be valid JSON.") from exc
    if not isinstance(views,list) or len(views) not in {0,count}:
        raise HTTPException(422,"Provide one image view label per uploaded photograph.")
    if not views:
        return ["unknown"]*count
    if any(not isinstance(view,str) or view not in allowed for view in views):
        raise HTTPException(422,"Unsupported image view label.")
    return views


def _parse_measurements(raw):
    try: supplied=json.loads(raw or "{}")
    except json.JSONDecodeError as exc: raise HTTPException(422,"Measurements must be valid JSON.") from exc
    if not isinstance(supplied,dict) or set(supplied)-MEASUREMENT_KEYS:
        raise HTTPException(422,"Measurements contain unsupported fields.")
    cleaned={}
    for key,value in supplied.items():
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not 1<=float(value)<=250:
            raise HTTPException(422,f"{key} must be a number between 1 and 250 cm.")
        cleaned[key]=round(float(value),3)
    return cleaned

async def _store_upload(upload,destination,remaining,index):
    formats={"JPEG":"jpg","PNG":"png","WEBP":"webp"}
    max_file=MAX_UPLOAD_MB*1024*1024
    fd,tmp=tempfile.mkstemp(prefix="hf-upload-",dir=str(destination.parent)); os.close(fd)
    temp=Path(tmp); size=0; digest=hashlib.sha256()
    try:
        with temp.open("wb") as handle:
            while True:
                chunk=await upload.read(1024*1024)
                if not chunk: break
                size+=len(chunk)
                if size>max_file or size>remaining: raise HTTPException(413,"Upload size limit exceeded.")
                digest.update(chunk); handle.write(chunk)
        if not size: raise HTTPException(415,"Empty image uploads are not accepted.")
        try:
            with Image.open(temp) as image:
                fmt=image.format; width,height=image.size
                if fmt not in formats: raise HTTPException(415,"Only JPEG, PNG and WebP images are accepted.")
                if width<64 or height<64 or width*height>MAX_IMAGE_PIXELS:
                    raise HTTPException(413,"Image dimensions are outside the permitted range.")
                image.verify()
        except (UnidentifiedImageError,Image.DecompressionBombError,OSError) as exc:
            raise HTTPException(415,"Upload is not a valid image.") from exc
        final=destination/f"evidence_{index}.{formats[fmt]}"
        # Re-encode after EXIF orientation correction to strip GPS/device metadata.
        with Image.open(temp) as source:
            clean=ImageOps.exif_transpose(source)
            width,height=clean.size
            if fmt=="JPEG":
                clean.convert("RGB").save(final,format="JPEG",quality=95,optimize=True)
            elif fmt=="PNG":
                clean.save(final,format="PNG",optimize=True)
            else:
                clean.save(final,format="WEBP",quality=95,method=4)
        encrypted=encryption_enabled()
        if encrypted:
            encrypted_path=final.with_suffix(final.suffix+".enc")
            encrypted_path.write_bytes(encrypt_bytes(final.read_bytes()))
            final.unlink()
            final=encrypted_path
        return {"stored_name":final.name,"original_filename":Path(upload.filename or f"image-{index}").name[:180],"format":fmt,"width":width,"height":height,"bytes":size,"sha256":digest.hexdigest(),"encrypted_at_rest":encrypted,"evidence_class":"observed","evidence_type":"image","processing_status":"validated_not_anatomically_interpreted"},size
    finally:
        temp.unlink(missing_ok=True)
        await upload.close()

@app.post("/v1/projects/reconstruct")
async def reconstruct(height_cm:float=Form(...),age_band:str=Form(...),sex:str=Form("unspecified"),style:str=Form("realistic-proxy"),notes:str=Form(""),measurements_json:str=Form("{}"),image_views_json:str=Form("[]"),consent_confirmed:bool=Form(False),images:list[UploadFile]=File(...),_slot:None=Depends(reconstruction_slot)):
    if not consent_confirmed:
        raise HTTPException(422,"Confirm that you have permission to upload and process every person's photographs.")
    try:
        subject_input=SubjectInput(height_cm=height_cm,age_band=age_band,sex=sex,style=style,notes=notes)
    except ValidationError as exc:
        raise HTTPException(422,detail=exc.errors()) from exc
    height_cm=subject_input.height_cm
    age_band=subject_input.age_band
    sex=subject_input.sex
    style=subject_input.style
    notes=subject_input.notes
    if not images or len(images)>MAX_IMAGES: raise HTTPException(422,f"Upload between 1 and {MAX_IMAGES} images.")
    supplied=_parse_measurements(measurements_json)
    image_views=_parse_image_views(image_views_json,len(images))
    if supplied.get("inseam_cm",0) >= height_cm:
        raise HTTPException(422,"Inseam must be shorter than stature.")
    project_id=str(uuid.uuid4()); folder=UPLOAD_DIR/project_id; folder.mkdir(parents=True,exist_ok=False)
    records=[]; total=0
    try:
        for index,upload in enumerate(images):
            record,size=await _store_upload(upload,folder,MAX_TOTAL_UPLOAD_MB*1024*1024-total,index)
            record["view_label"]=image_views[index]
            if any(existing["sha256"]==record["sha256"] for existing in records):
                raise HTTPException(422,"Duplicate photographs detected. Each uploaded image must provide distinct evidence.")
            records.append(record); total+=size
        pose_inputs=[]
        for record in records:
            stored=folder/record["stored_name"]
            pose_inputs.append(decrypt_bytes(stored.read_bytes()) if record.get("encrypted_at_rest") else stored)
        quality_results=await run_in_threadpool(lambda: [assess_image_quality(data) for data in pose_inputs])
        segmentation_results=await run_in_threadpool(analyze_segmentations, pose_inputs)
        for index,(record,quality,segmentation) in enumerate(zip(records,quality_results,segmentation_results)):
            record["quality_assessment"]=quality
            preview_bytes=segmentation.pop("_preview_png",None)
            if preview_bytes:
                preview_name=f"segmentation_{index}.png"
                if encryption_enabled():
                    (folder/(preview_name+".enc")).write_bytes(encrypt_bytes(preview_bytes))
                else:
                    (folder/preview_name).write_bytes(preview_bytes)
                record["segmentation_preview_name"]=preview_name
            record["segmentation_summary"]=segmentation
        pose_batch = await run_in_threadpool(analyze_poses, pose_inputs)
        pose_results=[{"image":record["stored_name"],"view_label":record["view_label"], **pose} for record, pose in zip(records, pose_batch)]
        height_m=validate_height(height_cm)
        image_estimates=estimate_body_measurements(pose_results,height_cm)
        dimensions=baseline_dimensions(height_m,supplied,image_estimates)
        scene=await run_in_threadpool(build_proxy,height_m,supplied,image_estimates)
        mesh_validation=await run_in_threadpool(validate_scene,scene,height_m)
        model=folder/"model.glb"
        await run_in_threadpool(scene.export,model)
        if not model.is_file() or model.stat().st_size<100: raise RuntimeError("GLB export is empty or incomplete.")
        mesh_validation["glb_round_trip"]=await run_in_threadpool(validate_exported_glb,model,height_m)
        if encryption_enabled():
            encrypted_model=folder/"model.glb.enc"
            encrypted_model.write_bytes(encrypt_bytes(model.read_bytes()))
            model.unlink()
        consistency=validate_measurement_consistency(height_cm,supplied)
        measurement_records={}
        for dimension in dimensions:
            evidence=EvidenceValue(name=dimension.name,value=round(dimension.value_m,4),unit="m",
                evidence_class=dimension.evidence_class,confidence=dimension.confidence,provenance=dimension.provenance)
            measurement_records[evidence.name]={"value_m":evidence.value,"unit":evidence.unit,
                "evidence_class":evidence.evidence_class,"confidence":evidence.confidence,"provenance":evidence.provenance}
        report={"project_id":project_id,"status":"proxy-generated","reconstruction_level":"parametric_proxy",
          "subject":{"height_cm":height_cm,"age_band":age_band,"sex":sex,"style":style,"notes":notes,"supplied_measurements_cm":supplied},
          "images":records,
          "image_pose_analysis":pose_results,
          "image_derived_measurements":image_estimates,
          "measurements":measurement_records,
          "evidence_summary":{"supplied":1+len(supplied),"observed":len(records),"derived":sum(d.evidence_class=="derived" for d in dimensions),"inferred":sum(d.evidence_class=="inferred" for d in dimensions),"unknown":None},
          "validation":{"mesh":mesh_validation,"measurement_warnings":consistency},
          "pipeline":{"image_validation":"passed","image_quality_assessment":"heuristic_review_flags_only","image_view_labels":"user_supplied_not_automatically_verified","human_region_segmentation":"completed" if all(s.get("status")=="segmentation_completed" for s in segmentation_results) else "partial" if any(s.get("status")=="segmentation_completed" for s in segmentation_results) else "inference_error","image_landmark_detection":"completed" if any(p.get("status")=="pose_detected" for p in pose_results) else "inference_error" if any(p.get("status") in {"inference_error","unavailable"} for p in pose_results) else "no_pose_detected","image_measurement_estimation":"completed" if image_estimates else "no_usable_measurements","camera_calibration":"not_performed","multi_view_reconstruction":"not_performed","geometry_generation":"passed","mesh_validation":"basic_geometric_integrity"},
          "warnings":[
            "Image-derived segment estimates prefer model-relative 3D pose distances (2D fallback) and influence proxy geometry; they are not camera-calibrated or triangulated across views.",
            "The GLB is a generic parametric proxy, not a person-specific continuous-surface scan reconstruction.",
            "Age band, anatomical configuration and output style are metadata only; no learned age/style morphology model is connected.",
            "Unknown anatomical regions have not been exhaustively inventoried; unknown count is intentionally null rather than fabricated.",
          ] + (["One or more photographs have basic acquisition-quality warnings; inspect the per-image flags before relying on derived estimates."] if any(q.get("flags") for q in quality_results) else [])
            + (["Human-region segmentation failed for one or more photographs; region-area summaries are incomplete."] if any(s.get("status")!="segmentation_completed" for s in segmentation_results) else [])
            + (["Pose model inference failed or was unavailable; image-derived measurements were not produced."] if any(p.get("status") in {"inference_error","unavailable"} for p in pose_results) else [])
            + (["No usable full-body pose was detected; generic priors were used where measurements were not supplied."] if pose_results and not any(p.get("status")=="pose_detected" for p in pose_results) else [])
            + (["Pose landmarks were detected, but no usable image-derived dimensions passed the quality checks."] if any(p.get("status")=="pose_detected" for p in pose_results) and not image_estimates else [])}
        token,token_hash=issue_project_token()
        save_project(project_id,token_hash,report)
        # Persist every validated source image and generated model before the
        # temporary working directory is discarded. In production the bytes
        # are encrypted before entering Postgres.
        for artifact_path in folder.iterdir():
            if artifact_path.is_file():
                save_artifact(project_id,artifact_path.name,artifact_path.read_bytes())
        shutil.rmtree(folder,ignore_errors=True)
        logger.info("project_created id=%s images=%d bytes=%d",project_id,len(records),total)
        return {**report,"project_token":token,"mesh_url":f"/v1/projects/{project_id}/model.glb","blueprint_url":f"/v1/projects/{project_id}/blueprint.svg"}
    except HTTPException:
        shutil.rmtree(folder,ignore_errors=True); raise
    except Exception:
        delete_project(project_id); shutil.rmtree(folder,ignore_errors=True); logger.exception("generation_failed id=%s",project_id)
        raise HTTPException(500,"Project generation failed. No partial project was retained.")

@app.get("/v1/projects/{project_id}")
def project_detail(project_id:str,x_project_token:str|None=Header(default=None)):
    return _require_project(project_id,x_project_token)

@app.get("/v1/projects/{project_id}/report.json")
def report_export(project_id:str,x_project_token:str|None=Header(default=None)):
    report=_require_project(project_id,x_project_token)
    return Response(content=json.dumps(report,indent=2),media_type="application/json",headers={"Content-Disposition":"attachment; filename=humanforge-report.json","X-Content-Type-Options":"nosniff"})

@app.get("/v1/projects/{project_id}/segmentation/{image_index}.png")
def segmentation_preview(project_id:str,image_index:int,x_project_token:str|None=Header(default=None)):
    report=_require_project(project_id,x_project_token)
    if image_index<0 or image_index>=len(report.get("images",[])):
        raise HTTPException(404,"Segmentation preview not found.")
    preview_name=f"segmentation_{image_index}.png"
    encrypted=get_artifact(project_id,preview_name+".enc")
    plain=get_artifact(project_id,preview_name)
    if encrypted is not None:
        content=decrypt_bytes(encrypted)
    elif plain is not None:
        content=plain
    else:
        raise HTTPException(404,"Segmentation preview not found.")
    return Response(content=content,media_type="image/png",headers={"Content-Disposition":f"attachment; filename=humanforge-segmentation-{image_index}.png","X-Content-Type-Options":"nosniff"})

@app.get("/v1/projects/{project_id}/blueprint.svg")
def blueprint(project_id:str,x_project_token:str|None=Header(default=None)):
    report=_require_project(project_id,x_project_token); subject=report["subject"]
    return Response(build_blueprint_svg(subject["height_cm"],subject.get("supplied_measurements_cm",{})),media_type="image/svg+xml",headers={"Content-Disposition":"attachment; filename=humanforge-measurement-sheet.svg","X-Content-Type-Options":"nosniff"})

@app.get("/v1/projects/{project_id}/model.glb")
def model(project_id:str,x_project_token:str|None=Header(default=None)):
    _require_project(project_id,x_project_token)
    encrypted=get_artifact(project_id,"model.glb.enc")
    plain=get_artifact(project_id,"model.glb")
    if encrypted is not None:
        content=decrypt_bytes(encrypted)
    elif plain is not None:
        content=plain
    else:
        raise HTTPException(404,"Model not found.")
    return Response(content=content,media_type="model/gltf-binary",headers={"Content-Disposition":"attachment; filename=humanforge-proxy.glb","X-Content-Type-Options":"nosniff"})

@app.delete("/v1/projects/{project_id}")
def remove_project(project_id:str,x_project_token:str|None=Header(default=None)):
    _require_project(project_id,x_project_token)
    delete_project(project_id)  # FK cascade removes all stored image/model artifacts.
    logger.info("project_deleted id=%s",project_id)
    return {"deleted":True,"project_id":project_id}
