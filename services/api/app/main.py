import json, uuid
from io import BytesIO
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from .config import UPLOAD_DIR, MAX_UPLOAD_MB, MAX_IMAGES, CORS_ORIGINS
from .anthropometry import baseline_dimensions, validate_height
from .geometry import build_proxy
from .blueprint import build_blueprint_svg

app=FastAPI(title="HumanForge API",version="0.1.0",description="Evidence-aware CPU geometry foundation.")
app.add_middleware(CORSMiddleware,allow_origins=CORS_ORIGINS,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])

@app.get("/")
def root():
    return {"name":"HumanForge API","version":"0.1.0","docs":"/docs","health":"/health"}

@app.get("/health")
def health():
    return {"status":"ok","engine":"cpu-parametric-proxy","image_reconstruction":"not-enabled"}

@app.post("/v1/projects/reconstruct")
async def reconstruct(height_cm:float=Form(...),age_band:str=Form(...),sex:str=Form("unspecified"),style:str=Form("realistic-proxy"),notes:str=Form(""),measurements_json:str=Form("{}"),images:list[UploadFile]=File(...)):
    if not 30<=height_cm<=250: raise HTTPException(422,"Stature must be between 30 and 250 cm.")
    if age_band not in {"0-2","2-5","6-11","12-17","18-29","30-44","45-59","60-74","75+"}: raise HTTPException(422,"Unsupported age band.")
    if sex not in {"unspecified","female","male","custom"}: raise HTTPException(422,"Unsupported anatomical configuration.")
    if style not in {"realistic-proxy","animation","game","anime"}: raise HTTPException(422,"Unsupported output target.")
    if not images or len(images)>MAX_IMAGES: raise HTTPException(422,f"Upload between 1 and {MAX_IMAGES} images.")
    try:
        supplied=json.loads(measurements_json or "{}")
        allowed={"shoulder_width_cm","chest_circumference_cm","waist_circumference_cm","hip_circumference_cm","hip_width_cm","inseam_cm","hand_length_cm","foot_length_cm"}
        if not isinstance(supplied,dict) or set(supplied)-allowed: raise ValueError()
        for value in supplied.values():
            if not isinstance(value,(int,float)) or not 1<=value<=250: raise ValueError()
    except (ValueError,TypeError,json.JSONDecodeError):
        raise HTTPException(422,"Measurements must be a JSON object of supported positive centimetre values.")
    project_id=str(uuid.uuid4()); folder=UPLOAD_DIR/project_id; folder.mkdir(parents=True,exist_ok=True)
    records=[]; total=0
    for i,upload in enumerate(images):
        raw=await upload.read(); total+=len(raw)
        if len(raw)>MAX_UPLOAD_MB*1024*1024 or total>MAX_UPLOAD_MB*1024*1024:
            raise HTTPException(413,f"Combined upload limit is {MAX_UPLOAD_MB} MB.")
        try:
            with Image.open(BytesIO(raw)) as im:
                im.verify()
            with Image.open(BytesIO(raw)) as im:
                width,height=im.size; fmt=im.format or "IMG"
        except (UnidentifiedImageError,OSError):
            raise HTTPException(415,f"{upload.filename or 'Upload'} is not a valid image.")
        ext=fmt.lower().replace("jpeg","jpg")
        path=folder/f"evidence_{i}.{ext}"; path.write_bytes(raw)
        records.append({"filename":upload.filename,"stored_name":path.name,"width":width,"height":height,"bytes":len(raw),"evidence_class":"observed-image"})
    height_m=validate_height(height_cm)
    dimensions=baseline_dimensions(height_m,supplied)
    scene=build_proxy(height_m,supplied); scene.export(folder/"model.glb")
    report={
      "project_id":project_id,"status":"proxy-generated",
      "subject":{"height_cm":height_cm,"age_band":age_band,"sex":sex,"style":style,"notes":notes,"supplied_measurements_cm":supplied},
      "images":records,
      "measurements":{d.name:{"value_m":round(d.value_m,4),"evidence_class":d.evidence_class,"confidence":d.confidence,"provenance":d.provenance} for d in dimensions},
      "evidence_summary":{"supplied":1+len(supplied),"observed":len(records),"derived":0,"inferred":sum(d.evidence_class=="inferred" for d in dimensions),"unknown":1},
      "warnings":[
        "Photographs are stored as evidence but are not yet processed by a landmark or multi-view reconstruction model.",
        "The GLB is a generic stature-scaled proxy; individual anatomy and hidden geometry have not been reconstructed.",
        "Age and anatomical configuration are metadata only; detailed developmental morphology is not yet synthesized."
      ]
    }
    (folder/"report.json").write_text(json.dumps(report,indent=2))
    return {**report,"mesh_url":f"/v1/projects/{project_id}/model.glb"}

@app.get("/v1/projects/{project_id}")
def get_project(project_id:str):
    path=UPLOAD_DIR/project_id/"report.json"
    if not path.exists(): raise HTTPException(404,"Project not found.")
    return json.loads(path.read_text())

@app.get("/v1/projects/{project_id}/blueprint.svg")
def get_blueprint(project_id:str):
    folder=UPLOAD_DIR/project_id
    report_path=folder/"report.json"
    if not report_path.exists(): raise HTTPException(404,"Project not found.")
    report=json.loads(report_path.read_text())
    subject=report["subject"]
    svg=build_blueprint_svg(subject["height_cm"],subject.get("supplied_measurements_cm",{}))
    from fastapi.responses import Response
    return Response(content=svg,media_type="image/svg+xml",headers={"Content-Disposition":"attachment; filename=humanforge-measurement-sheet.svg"})

@app.get("/v1/projects/{project_id}/model.glb")
def get_model(project_id:str):
    path=UPLOAD_DIR/project_id/"model.glb"
    if not path.exists(): raise HTTPException(404,"Model not found.")
    return FileResponse(path,media_type="model/gltf-binary",filename="humanforge-proxy.glb")
