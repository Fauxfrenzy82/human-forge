"use client";
import { useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { ScanLine, ShieldAlert, FileDown, ImagePlus, Activity } from "lucide-react";
const ModelViewer = dynamic(() => import("../components/ModelViewer"), { ssr: false });
const configuredApi = process.env.NEXT_PUBLIC_API_URL?.trim().replace(/\/+$/, "") || "";
const API = configuredApi
  ? (/^https?:\/\//i.test(configuredApi) ? configuredApi : `https://${configuredApi}`)
  : (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");

type Result = { project_id: string; project_token: string; status: string; mesh_url?: string; images?: Array<{ stored_name?: string; view_label?: string; segmentation_preview_name?: string; quality_assessment?: { quality_class?: string; flags?: string[] }; segmentation_summary?: { status?: string; person_related_area_fraction?: number; category_area_fraction?: Record<string,number>; model?: string } }>; measurements: Record<string, { value_m: number; evidence_class: string; confidence: number | null; provenance: string }>; evidence_summary: Record<string, number | null>; image_pose_analysis?: Array<{ image: string; status: string; view_label?: string; landmark_count?: number }>; validation?: { mesh?: { mesh_count: number; height_m: number; validation: string }; measurement_warnings?: string[] }; warnings: string[] };
export default function Home() {
  const [files, setFiles] = useState<File[]>([]);
  const [photoViews, setPhotoViews] = useState<string[]>([]);
  const [height, setHeight] = useState("170");
  const [age, setAge] = useState("18-29");
  const [sex, setSex] = useState("unspecified");
  const [style, setStyle] = useState("realistic-proxy");
  const [notes, setNotes] = useState("");
  const [consentConfirmed, setConsentConfirmed] = useState(false);
  const [measurements, setMeasurements] = useState<Record<string,string>>({});
  const measurementFields = [["shoulder_width_cm","Shoulder width"],["chest_circumference_cm","Chest circumference"],["waist_circumference_cm","Waist circumference"],["hip_circumference_cm","Hip circumference"],["hip_width_cm","Hip width"],["inseam_cm","Inseam"],["hand_length_cm","Hand length"],["foot_length_cm","Foot length"]];
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);
  const totalBytes = useMemo(() => files.reduce((n,f)=>n+f.size,0), [files]);
  const totalSize = (totalBytes/1024/1024).toFixed(1);
  const canSubmit = Number(height) >= 30 && Number(height) <= 250 && files.length > 0 && totalBytes <= 80 * 1024 * 1024 && consentConfirmed && !busy;

  useEffect(() => {
    if (!API) return;
    const saved = sessionStorage.getItem("humanforge:last-project");
    if (!saved) return;
    try {
      const { project_id, project_token } = JSON.parse(saved);
      if (!project_id || !project_token) return;
      fetch(API + "/v1/projects/" + project_id, { headers: { "X-Project-Token": project_token } })
        .then(async response => {
          if (!response.ok) throw new Error("Saved project is no longer available.");
          return response.json();
        })
        .then(data => setResult({ ...data, project_token, mesh_url: "/v1/projects/" + project_id + "/model.glb" }))
        .catch(() => sessionStorage.removeItem("humanforge:last-project"));
    } catch { sessionStorage.removeItem("humanforge:last-project"); }
  }, []);

  async function generate() {
    if (!API) { setError("The HumanForge API is not configured. Check the Render API service configuration."); return; }
    setBusy(true); setError(""); setResult(null);
    try {
      const form = new FormData();
      form.append("height_cm", height); form.append("age_band", age); form.append("sex", sex);
      form.append("style", style); form.append("notes", notes); form.append("consent_confirmed", String(consentConfirmed));
      form.append("measurements_json", JSON.stringify(Object.fromEntries(Object.entries(measurements).filter(([,v])=>v.trim()!=="").map(([k,v])=>[k,Number(v)]))));
      form.append("image_views_json", JSON.stringify(photoViews));
      files.forEach(f => form.append("images", f));
      const response = await fetch(`${API}/v1/projects/reconstruct`, { method: "POST", body: form });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Reconstruction request failed.");
      setResult(data);
      sessionStorage.setItem("humanforge:last-project", JSON.stringify({ project_id: data.project_id, project_token: data.project_token }));
    } catch (e) { setError(e instanceof Error ? e.message : "Could not reach the HumanForge API."); }
    finally { setBusy(false); }
  }
  function addFiles(list: FileList | null) {
    if (!list) return;
    const accepted = ["image/jpeg", "image/png", "image/webp"];
    const incoming = Array.from(list);
    const invalid = incoming.filter(f => !accepted.includes(f.type));
    const oversized = incoming.filter(f => f.size > 20 * 1024 * 1024);
    const messages = [];
    if (files.length + incoming.length > 8) messages.push("A project can contain at most 8 photographs.");
    if (invalid.length) messages.push("Only JPEG, PNG and WebP photographs are accepted.");
    if (oversized.length) messages.push("Each image must be 20 MB or smaller.");
    setError(messages.join(" "));
    const valid = incoming.filter(f => accepted.includes(f.type) && f.size <= 20 * 1024 * 1024);
    setFiles(prev => [...prev, ...valid].slice(0, 8));
    setPhotoViews(prev => [...prev, ...valid.map(() => "unknown")].slice(0, 8));
  }
  async function deleteCurrentProject() {
    if (!result?.project_token || !window.confirm("Permanently delete this project, its photographs and generated files?")) return;
    try {
      const response = await fetch(API + "/v1/projects/" + result.project_id, {
        method: "DELETE", headers: { "X-Project-Token": result.project_token }
      });
      if (!response.ok) throw new Error("Project deletion failed.");
      sessionStorage.removeItem("humanforge:last-project");
      setResult(null);
      setError("");
    } catch (e) { setError(e instanceof Error ? e.message : "Project deletion failed."); }
  }
  async function downloadAsset(path: string, filename: string) {
    if (!result?.project_token) return;
    try {
      const response = await fetch(API + path, { headers: { "X-Project-Token": result.project_token } });
      if (!response.ok) throw new Error("Asset download failed.");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url; link.download = filename; link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1500);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not download the asset."); }
  }

  return <main className="min-h-screen">
    <header className="border-b border-line px-5 py-4 md:px-10 flex items-center justify-between">
      <div className="flex items-center gap-3"><div className="h-9 w-9 rounded-lg bg-accent text-[#111816] grid place-items-center font-black">H</div><div><div className="font-semibold tracking-wide">HUMANFORGE</div><div className="smallcaps">Human reconstruction workspace</div></div></div>
      <div className="hidden sm:flex items-center gap-2 text-xs text-muted"><span className="h-2 w-2 rounded-full bg-emerald-400"/> CPU geometry engine · Research build 0.1</div>
    </header>
    <section className="max-w-[1500px] mx-auto px-5 md:px-10 py-8">
      <div className="mb-8 max-w-3xl"><div className="smallcaps mb-3">Evidence-led digital human construction</div><h1 className="text-3xl md:text-5xl font-semibold leading-tight tracking-tight">From human evidence<br/><span className="text-accent">to inspectable geometry.</span></h1><p className="text-muted mt-4 leading-relaxed max-w-2xl">Provide photographs and known measurements. HumanForge anchors the model to real-world scale, records what is known versus estimated, and prepares geometry for downstream reconstruction.</p></div>
      <div className="grid xl:grid-cols-[430px_minmax(0,1fr)] gap-5 items-start">
        <section className="panel p-5 space-y-5">
          <div className="flex items-center justify-between"><h2 className="font-semibold">01 / Subject evidence</h2><span className="smallcaps">Required inputs</span></div>
          <div onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);addFiles(e.dataTransfer.files)}} className={`rounded-xl border border-dashed p-5 text-center transition ${drag?"border-accent bg-accent/5":"border-[#46515c] bg-[#11151a]"}`}>
            <input id="photos" type="file" accept="image/*" multiple className="hidden" onChange={e=>addFiles(e.target.files)} />
            <label htmlFor="photos" className="cursor-pointer flex flex-col items-center gap-2"><div className="rounded-full bg-[#29332f] p-3 text-accent"><ImagePlus size={22}/></div><span className="text-sm font-medium">Drop photographs or browse</span><span className="text-xs text-muted">Add distinct front, side and rear views; label each photograph after upload · up to 8 images</span></label>
          </div>
          {totalBytes > 80 * 1024 * 1024 && <p className="text-xs text-red-300">Combined image size exceeds the 80 MB project limit.</p>}
          {files.length>0 && <div className="space-y-2">{files.map((f,i)=><div key={`${f.name}-${i}`} className="grid grid-cols-[minmax(0,1fr)_130px_auto] gap-2 items-center text-xs bg-[#11151a] rounded-lg px-3 py-2"><span className="truncate">{f.name}</span><select aria-label={`View for ${f.name}`} className="field !py-1" value={photoViews[i] || "unknown"} onChange={e=>setPhotoViews(p=>p.map((v,j)=>j===i?e.target.value:v))}><option value="unknown">View unknown</option><option value="front">Front</option><option value="left_side">Left side</option><option value="right_side">Right side</option><option value="rear">Rear</option><option value="three_quarter">Three-quarter</option></select><button className="text-muted hover:text-white" onClick={()=>{setFiles(p=>p.filter((_,j)=>j!==i));setPhotoViews(p=>p.filter((_,j)=>j!==i));}}>Remove</button></div>)}<div className="text-[11px] text-muted">{files.length} image(s) · {totalSize} MB</div></div>}
          <div className="grid grid-cols-2 gap-3">
            <label><span className="label">Stature (cm) *</span><input className="field" type="number" min="30" max="250" step=".1" value={height} onChange={e=>setHeight(e.target.value)}/></label>
            <label><span className="label">Age band (metadata only)</span><select className="field" value={age} onChange={e=>setAge(e.target.value)}>{["0-2","2-5","6-11","12-17","18-29","30-44","45-59","60-74","75+"].map(x=><option key={x}>{x}</option>)}</select></label>
            <label><span className="label">Anatomical configuration (metadata only)</span><select className="field" value={sex} onChange={e=>setSex(e.target.value)}><option value="unspecified">Unspecified</option><option value="female">Feminine morphology</option><option value="male">Masculine morphology</option><option value="custom">Custom / other</option></select></label>
            <label><span className="label">Output target (metadata only)</span><select className="field" value={style} onChange={e=>setStyle(e.target.value)}><option value="realistic-proxy">Realistic proxy</option><option value="animation">Animation base</option><option value="game">Game asset base</option><option value="anime">Anime proportion base</option></select></label>
          </div>
          <div className="space-y-3"><div><div className="label">Additional measured dimensions (cm)</div><p className="text-[11px] text-muted">Optional. Enter only measurements you actually know; blank values remain inferred.</p></div><div className="grid grid-cols-2 gap-3">{measurementFields.map(([key,label])=><label key={key}><span className="label">{label}</span><input className="field" type="number" min="1" max="250" step=".1" placeholder="—" value={measurements[key]||""} onChange={e=>setMeasurements(p=>({...p,[key]:e.target.value}))}/></label>)}</div></div>
          <label><span className="label">Clothing / pose / camera notes</span><textarea className="field min-h-[90px] resize-y" maxLength={4000} value={notes} onChange={e=>setNotes(e.target.value)} placeholder="Optional: hoodie, trousers, standing pose, camera angle, lens details, occluded regions..."/></label>
          <button disabled={!canSubmit} onClick={generate} className="btn btn-primary w-full flex justify-center items-center gap-2">{busy?<><Activity size={16} className="animate-pulse"/> Processing evidence…</>:<><ScanLine size={16}/> Build scaled geometry</>}</button>
          {error && <p className="text-sm text-red-300">{error}</p>}
          <label className="flex items-start gap-2 text-xs text-muted leading-relaxed"><input type="checkbox" checked={consentConfirmed} onChange={e=>setConsentConfirmed(e.target.checked)} className="mt-0.5 accent-[#a7d7ca]"/><span>I confirm that I am the person shown or have permission from every person shown to upload and process these photographs.</span></label>
          <div className="text-[11px] text-muted leading-relaxed flex gap-2"><ShieldAlert size={15} className="shrink-0 mt-0.5"/> Photographs are sensitive data. Upload only images you have permission to use. This prototype does not perform hidden-anatomy recovery.</div>
        </section>
        <section className="space-y-5">
          <div className="panel p-4 md:p-5">
            <div className="flex items-center justify-between mb-3"><div><div className="smallcaps">02 / Geometry viewport</div><h2 className="font-semibold mt-1">3D subject preview</h2></div><span className="text-xs text-muted">Orbit · zoom · inspect</span></div>
            <ModelViewer modelUrl={result?.mesh_url ? `${API}${result.mesh_url}` : undefined} projectToken={result?.project_token}/>
            {!result && <p className="text-xs text-muted mt-2">Illustrative placeholder only — submit photographs and stature to generate the project proxy.</p>}
          </div>
          <div className="grid md:grid-cols-3 gap-3">
            {[["Scale anchor",height+" cm","User supplied"],["Image evidence",String(files.length),"Uploaded"],["Geometry state",result?"Generated":"Awaiting input",result?"CPU proxy":"Not generated"]].map(([a,b,c])=><div className="panel p-4" key={a}><div className="smallcaps">{a}</div><div className="text-xl font-semibold mt-2">{b}</div><div className="text-xs text-muted mt-1">{c}</div></div>)}
          </div>
          {result && <div className="panel p-5 space-y-4"><div className="flex items-center justify-between"><div><div className="smallcaps">03 / Geometry report</div><h3 className="font-semibold mt-1">Evidence and generated assets</h3></div><div className="flex flex-wrap gap-2"><button className="btn btn-secondary text-sm" onClick={deleteCurrentProject}>Delete project</button><button className="btn btn-secondary text-sm" onClick={()=>downloadAsset("/v1/projects/" + result.project_id + "/report.json","humanforge-report.json")}>Report JSON</button><button className="btn btn-secondary flex items-center gap-2 text-sm" onClick={()=>downloadAsset(`/v1/projects/${result.project_id}/blueprint.svg`,"humanforge-measurement-sheet.svg")}>Blueprint SVG</button><button className="btn btn-secondary flex items-center gap-2 text-sm" onClick={()=>downloadAsset(`/v1/projects/${result.project_id}/model.glb`,"humanforge-proxy.glb")}><FileDown size={15}/> GLB</button></div></div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">{Object.entries(result.evidence_summary).map(([k,v])=><div className="bg-[#11151a] p-3 rounded-lg" key={k}><div className="text-xl font-semibold">{v ?? "Not quantified"}</div><div className="text-xs text-muted capitalize">{k}</div></div>)}</div>
            <div className="text-xs text-muted">Project ID: {result.project_id} · Status: {result.status} · Level: parametric proxy</div>
            {result.image_pose_analysis && <div className="space-y-2"><div className="label">Image pose analysis</div>{result.image_pose_analysis.map(item=><div key={item.image} className="flex justify-between text-xs bg-[#11151a] rounded-lg px-3 py-2"><span>{item.image} · {item.view_label?.replaceAll("_"," ") || "view unknown"}</span><span className="text-muted">{item.status.replaceAll("_"," ")} · {item.landmark_count ?? 0} landmarks</span></div>)}</div>}
            {result.images && <div className="space-y-2"><div className="label">Photograph acquisition checks</div>{result.images.map((item,i)=><div key={item.stored_name || i} className="text-xs bg-[#11151a] rounded-lg px-3 py-3"><div className="flex justify-between gap-3"><span>{item.view_label?.replaceAll("_"," ") || "view unknown"}</span><span className="text-muted">{item.quality_assessment?.quality_class?.replaceAll("_"," ") || "not assessed"}</span></div><div className="text-muted mt-1">{item.quality_assessment?.flags?.length ? item.quality_assessment.flags.join(" · ").replaceAll("_"," ") : "No basic acquisition warning"}</div><div className="text-muted mt-1">These are image-quality heuristics, not anatomical accuracy scores.</div>{item.segmentation_summary?.category_area_fraction && <div className="mt-2"><div className="text-muted">Pixel-region proportions · {item.segmentation_summary.status?.replaceAll("_"," ")}</div><div className="grid grid-cols-2 gap-x-3 gap-y-1 mt-1">{Object.entries(item.segmentation_summary.category_area_fraction).filter(([name])=>name!=="background").map(([name,fraction])=><div key={name} className="flex justify-between gap-2"><span className="text-muted">{name.replaceAll("_"," ")}</span><span>{(fraction*100).toFixed(1)}%</span></div>)}</div><div className="text-muted mt-1">Semantic mask only; not body measurements or anatomy.</div>{item.segmentation_preview_name && <button className="text-xs text-accent underline mt-2" onClick={()=>downloadAsset(`/v1/projects/${result.project_id}/segmentation/${i}.png`,`humanforge-segmentation-${i}.png`)}>Download visual overlay</button>}</div>}</div>)}</div>}
            {result.validation?.mesh && <div className="text-xs text-muted">Mesh validation: {result.validation.mesh.validation} · {result.validation.mesh.mesh_count} components · {result.validation.mesh.height_m.toFixed(3)} m vertical extent</div>}
            {result.validation?.measurement_warnings?.map((w,i)=><p key={"measurement-"+i} className="text-xs text-amber-200 bg-amber-950/30 p-3 rounded-lg">{w}</p>)}
            <div className="space-y-2"><div className="label">Generated measurements</div>{Object.entries(result.measurements).map(([name,item])=><div key={name} className="grid grid-cols-[1fr_auto_auto] gap-3 text-xs bg-[#11151a] rounded-lg px-3 py-2"><span className="capitalize">{name.replaceAll("_"," ")}</span><span>{item.value_m.toFixed(3)} m</span><span className="text-muted" title={item.provenance}>{item.evidence_class} · {item.confidence === null ? "uncalibrated" : item.confidence}</span></div>)}</div>
            {result.warnings.map((w,i)=><p key={i} className="text-xs text-amber-200 bg-amber-950/30 p-3 rounded-lg">{w}</p>)}
          </div>}
        </section>
      </div>
    </section>
    <footer className="border-t border-line px-5 md:px-10 py-5 text-xs text-muted flex justify-between"><span>HUMANFORGE / evidence before inference</span><span>Build 0.2 · SI units</span></footer>
  </main>;
}
