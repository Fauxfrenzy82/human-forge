"use client";
import { useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { Upload, ScanLine, Ruler, ShieldAlert, FileDown, ImagePlus, Activity } from "lucide-react";
const ModelViewer = dynamic(() => import("../components/ModelViewer"), { ssr: false });
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type PixelImage = { filename?: string; pixel_analysis: { signals: Record<string, number>; segmentation: { status: string; candidate_confidence_heuristic: number; foreground_ratio: number | null; silhouette?: { height_to_width_ratio: number } | null } } };
type Result = { project_id: string; status: string; mesh_url?: string; measurements: Record<string, unknown>; evidence_summary: Record<string, number>; warnings: string[]; images: PixelImage[]; mathematical_fit: { method: string; status: string; segments: Record<string, number>; constraints: { max_constraint_residual_m: number } } };
export default function Home() {
  const [files, setFiles] = useState<File[]>([]);
  const [height, setHeight] = useState("170");
  const [age, setAge] = useState("18-29");
  const [sex, setSex] = useState("unspecified");
  const [style, setStyle] = useState("realistic-proxy");
  const [notes, setNotes] = useState("");
  const [measurements, setMeasurements] = useState<Record<string,string>>({});
  const measurementFields = [["shoulder_width_cm","Shoulder width"],["chest_circumference_cm","Chest circumference"],["waist_circumference_cm","Waist circumference"],["hip_circumference_cm","Hip circumference"],["hip_width_cm","Hip width"],["inseam_cm","Inseam"],["hand_length_cm","Hand length"],["foot_length_cm","Foot length"]];
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);
  const canSubmit = Number(height) > 0 && files.length > 0 && !busy;
  const totalSize = useMemo(() => (files.reduce((n,f)=>n+f.size,0)/1024/1024).toFixed(1), [files]);

  async function generate() {
    setBusy(true); setError(""); setResult(null);
    try {
      const form = new FormData();
      form.append("height_cm", height); form.append("age_band", age); form.append("sex", sex);
      form.append("style", style); form.append("notes", notes);
      form.append("measurements_json", JSON.stringify(Object.fromEntries(Object.entries(measurements).filter(([,v])=>v.trim()!=="").map(([k,v])=>[k,Number(v)]))));
      files.forEach(f => form.append("images", f));
      const response = await fetch(`${API}/v1/projects/reconstruct`, { method: "POST", body: form });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Reconstruction request failed.");
      setResult(data);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not reach the HumanForge API."); }
    finally { setBusy(false); }
  }
  function addFiles(list: FileList | null) {
    if (!list) return;
    const valid = Array.from(list).filter(f => f.type.startsWith("image/"));
    setFiles(prev => [...prev, ...valid].slice(0, 8));
  }

  return <main className="min-h-screen">
    <header className="border-b border-line px-5 py-4 md:px-10 flex items-center justify-between">
      <div className="flex items-center gap-3"><div className="h-9 w-9 rounded-lg bg-accent text-[#111816] grid place-items-center font-black">H</div><div><div className="font-semibold tracking-wide">HUMANFORGE</div><div className="smallcaps">Human reconstruction workspace</div></div></div>
      <div className="hidden sm:flex items-center gap-2 text-xs text-muted"><span className="h-2 w-2 rounded-full bg-emerald-400"/> CPU geometry engine · Research build 0.1</div>
    </header>
    <section className="max-w-[1500px] mx-auto px-5 md:px-10 py-8">
      <div className="mb-8 max-w-3xl"><div className="smallcaps mb-3">Evidence-led digital human construction</div><h1 className="text-3xl md:text-5xl font-semibold leading-tight tracking-tight">From human evidence<br/><span className="text-accent">to editable geometry.</span></h1><p className="text-muted mt-4 leading-relaxed max-w-2xl">Provide photographs and known measurements. HumanForge anchors the model to real-world scale, records what is known versus estimated, and prepares geometry for downstream reconstruction.</p></div>
      <div className="grid xl:grid-cols-[430px_minmax(0,1fr)] gap-5 items-start">
        <section className="panel p-5 space-y-5">
          <div className="flex items-center justify-between"><h2 className="font-semibold">01 / Subject evidence</h2><span className="smallcaps">Required inputs</span></div>
          <div onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);addFiles(e.dataTransfer.files)}} className={`rounded-xl border border-dashed p-5 text-center transition ${drag?"border-accent bg-accent/5":"border-[#46515c] bg-[#11151a]"}`}>
            <input id="photos" type="file" accept="image/*" multiple className="hidden" onChange={e=>addFiles(e.target.files)} />
            <label htmlFor="photos" className="cursor-pointer flex flex-col items-center gap-2"><div className="rounded-full bg-[#29332f] p-3 text-accent"><ImagePlus size={22}/></div><span className="text-sm font-medium">Drop photographs or browse</span><span className="text-xs text-muted">Front, side and rear views improve constraints · up to 8 images</span></label>
          </div>
          {files.length>0 && <div className="space-y-2">{files.map((f,i)=><div key={i} className="flex items-center justify-between text-xs bg-[#11151a] rounded-lg px-3 py-2"><span className="truncate mr-3">{f.name}</span><button className="text-muted hover:text-white" onClick={()=>setFiles(p=>p.filter((_,j)=>j!==i))}>Remove</button></div>)}<div className="text-[11px] text-muted">{files.length} image(s) · {totalSize} MB</div></div>}
          <div className="grid grid-cols-2 gap-3">
            <label><span className="label">Stature (cm) *</span><input className="field" type="number" min="30" max="250" step=".1" value={height} onChange={e=>setHeight(e.target.value)}/></label>
            <label><span className="label">Age band</span><select className="field" value={age} onChange={e=>setAge(e.target.value)}>{["0-2","2-5","6-11","12-17","18-29","30-44","45-59","60-74","75+"].map(x=><option key={x}>{x}</option>)}</select></label>
            <label><span className="label">Anatomical configuration</span><select className="field" value={sex} onChange={e=>setSex(e.target.value)}><option value="unspecified">Unspecified</option><option value="female">Feminine morphology</option><option value="male">Masculine morphology</option><option value="custom">Custom / other</option></select></label>
            <label><span className="label">Output target</span><select className="field" value={style} onChange={e=>setStyle(e.target.value)}><option value="realistic-proxy">Realistic proxy</option><option value="animation">Animation base</option><option value="game">Game asset base</option><option value="anime">Anime proportion base</option></select></label>
          </div>
          <div className="space-y-3"><div><div className="label">Additional measured dimensions (cm)</div><p className="text-[11px] text-muted">Optional. Enter only measurements you actually know; blank values remain inferred.</p></div><div className="grid grid-cols-2 gap-3">{measurementFields.map(([key,label])=><label key={key}><span className="label">{label}</span><input className="field" type="number" min="1" max="250" step=".1" placeholder="—" value={measurements[key]||""} onChange={e=>setMeasurements(p=>({...p,[key]:e.target.value}))}/></label>)}</div></div>\n          <label><span className="label">Clothing / pose / camera notes</span><textarea className="field min-h-[90px] resize-y" value={notes} onChange={e=>setNotes(e.target.value)} placeholder="Optional: hoodie, trousers, standing pose, camera angle, lens details, occluded regions..."/></label>
          <button disabled={!canSubmit} onClick={generate} className="btn btn-primary w-full flex justify-center items-center gap-2">{busy?<><Activity size={16} className="animate-pulse"/> Processing evidence…</>:<><ScanLine size={16}/> Build scaled geometry</>}</button>
          {error && <p className="text-sm text-red-300">{error}</p>}
          <div className="text-[11px] text-muted leading-relaxed flex gap-2"><ShieldAlert size={15} className="shrink-0 mt-0.5"/> Photographs are sensitive data. Upload only images you have permission to use. This prototype does not perform hidden-anatomy recovery.</div>
        </section>
        <section className="space-y-5">
          <div className="panel p-4 md:p-5">
            <div className="flex items-center justify-between mb-3"><div><div className="smallcaps">02 / Geometry viewport</div><h2 className="font-semibold mt-1">3D subject preview</h2></div><span className="text-xs text-muted">Orbit · zoom · inspect</span></div>
            <ModelViewer modelUrl={result?.mesh_url ? `${API}${result.mesh_url}` : undefined}/>
            <div className="flex flex-wrap gap-2 mt-3">{["Front","Side","Rear","3/4"].map(v=><span key={v} className="text-xs px-3 py-1.5 rounded-md bg-[#252c34] text-[#c7d0d7]">{v}</span>)}</div>
          </div>
          <div className="grid md:grid-cols-3 gap-3">
            {[["Scale anchor",height+" cm","User supplied"],["Image evidence",String(files.length),"Uploaded"],["Geometry state",result?"Generated":"Awaiting input",result?"CPU proxy":"Not generated"]].map(([a,b,c])=><div className="panel p-4" key={a}><div className="smallcaps">{a}</div><div className="text-xl font-semibold mt-2">{b}</div><div className="text-xs text-muted mt-1">{c}</div></div>)}
          </div>
          {result && <div className="panel p-5 space-y-4"><div className="flex items-center justify-between"><div><div className="smallcaps">03 / Reconstruction report</div><h3 className="font-semibold mt-1">Evidence and generated assets</h3></div><div className="flex gap-2"><a className="btn btn-secondary flex items-center gap-2 text-sm" href={`${API}/v1/projects/${result.project_id}/blueprint.svg`}>Blueprint SVG</a><a className="btn btn-secondary flex items-center gap-2 text-sm" href={`${API}/v1/projects/${result.project_id}/model.glb`}><FileDown size={15}/> GLB</a></div></div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">{Object.entries(result.evidence_summary).map(([k,v])=><div className="bg-[#11151a] p-3 rounded-lg" key={k}><div className="text-xl font-semibold">{v}</div><div className="text-xs text-muted capitalize">{k}</div></div>)}</div>
            <div className="text-xs text-muted">Project ID: {result.project_id} · Status: {result.status}</div>
            <div className="rounded-lg bg-[#11151a] p-4 space-y-3">
              <div><div className="smallcaps">Mathematical geometry fit</div><div className="text-sm mt-1">Bounded weighted least-squares · stature constraint residual {result.mathematical_fit.constraints.max_constraint_residual_m.toExponential(2)} m</div></div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">{Object.entries(result.mathematical_fit.segments).map(([name,value])=><div key={name} className="text-xs"><span className="text-muted">{name.replaceAll("_"," ")}</span><div className="font-semibold">{(value*100).toFixed(1)} cm</div></div>)}</div>
              <p className="text-[11px] text-muted">Prior-regularized inferred segment lengths. The fitted chain closes to the supplied stature; it is not a direct pixel measurement.</p>
            </div>
            <div className="space-y-3">
              <div className="smallcaps">Pixel-field diagnostics</div>
              {result.images.map((image,index)=><div key={index} className="rounded-lg border border-line p-3 space-y-2">
                <div className="text-sm font-medium">{image.filename || `Image ${index+1}`} · {image.pixel_analysis.segmentation.status}</div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                  {Object.entries(image.pixel_analysis.signals).map(([name,value])=><div key={name}><div className="text-muted">{name.replaceAll("_"," ")}</div><div className="font-semibold">{value.toFixed(3)}</div></div>)}
                </div>
                {image.pixel_analysis.segmentation.silhouette && <div className="text-xs text-muted">Candidate silhouette height/width: {image.pixel_analysis.segmentation.silhouette.height_to_width_ratio.toFixed(2)} · heuristic confidence: {image.pixel_analysis.segmentation.candidate_confidence_heuristic.toFixed(2)}</div>}
                <p className="text-[11px] text-muted">Candidate foreground extraction only; not yet a validated human-body mask.</p>
              </div>)}
            </div>
            {result.warnings.map((w,i)=><p key={i} className="text-xs text-amber-200 bg-amber-950/30 p-3 rounded-lg">{w}</p>)}
          </div>}
        </section>
      </div>
    </section>
    <footer className="border-t border-line px-5 md:px-10 py-5 text-xs text-muted flex justify-between"><span>HUMANFORGE / evidence before inference</span><span>Prototype 0.1 · SI units</span></footer>
  </main>;
}
