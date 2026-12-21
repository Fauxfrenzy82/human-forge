"use client";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Grid, ContactShadows, useGLTF } from "@react-three/drei";
import { Suspense, useEffect, useState } from "react";
import { useThree } from "@react-three/fiber";

function ProxyFigure() {
  const parts: [number, number, number, number, number, number][] = [
    [0, 1.66, 0, .13, .18, .12], [0, 1.43, 0, .24, .31, .14],
    [0, 1.05, 0, .27, .31, .15], [0, .78, 0, .22, .20, .13],
    [-.105, .43, 0, .105, .37, .11], [.105, .43, 0, .105, .37, .11],
    [-.31, 1.38, 0, .09, .31, .09], [.31, 1.38, 0, .09, .31, .09],
    [-.43, 1.09, 0, .065, .27, .065], [.43, 1.09, 0, .065, .27, .065],
    [-.46, .82, .015, .075, .055, .12], [.46, .82, .015, .075, .055, .12]
  ];
  return <group>{parts.map(([x,y,z,sx,sy,sz], i) =>
    <mesh key={i} position={[x,y,z]} scale={[sx,sy,sz]} castShadow receiveShadow>
      <sphereGeometry args={[1, 24, 18]} />
      <meshStandardMaterial color={i < 1 ? "#c5a58e" : "#b7a18f"} roughness={.78} />
    </mesh>
  )}</group>;
}
export default function ModelViewer({ modelUrl, projectToken }: { modelUrl?: string; projectToken?: string }) {
  const [view, setView] = useState("3/4");
  return <div className="w-full overflow-hidden rounded-xl bg-[#11161b]">
    <div className="h-[430px] w-full">
    <Canvas camera={{ position: [2.8, 1.9, 3.2], fov: 35 }} shadows>
      <color attach="background" args={["#11161b"]} />
      <ambientLight intensity={1.4} />
      <directionalLight position={[3,5,4]} intensity={2.2} castShadow />
      <Suspense fallback={null}>
        {modelUrl && projectToken ? <ModelFromUrl url={modelUrl} token={projectToken} /> : <ProxyFigure />}
        <Grid position={[0,0,0]} args={[8,8]} cellColor="#303942" sectionColor="#53615f" fadeDistance={10} />
        <ContactShadows position={[0,.005,0]} opacity={.35} scale={4} blur={2} />
      </Suspense>
      <CameraPreset view={view} />
      <OrbitControls makeDefault target={[0,1,0]} />
    </Canvas>
    </div>
    <div className="flex gap-2 p-3 border-t border-[#29313a]">
      {["Front","Side","Rear","3/4"].map((preset) => <button key={preset} onClick={() => setView(preset)} className={"text-xs px-3 py-1.5 rounded-md " + (view === preset ? "bg-[#a7d7ca] text-[#101816]" : "bg-[#252c34] text-[#c7d0d7]")}>{preset}</button>)}
    </div>
  </div>;
}
function CameraPreset({ view }: { view: string }) {
  const camera = useThree((state) => state.camera);
  useEffect(() => {
    const positions: Record<string, [number, number, number]> = {
      Front: [0, 1.6, 4], Side: [4, 1.6, 0], Rear: [0, 1.6, -4], "3/4": [2.8, 1.9, 3.2],
    };
    const position = positions[view] || positions["3/4"];
    camera.position.set(...position);
    camera.lookAt(0, 1, 0);
    camera.updateProjectionMatrix();
  }, [camera, view]);
  return null;
}
function ModelFromUrl({ url, token }: { url: string; token: string }) {
  const gltf = useGLTF(url, true, true, (loader) => loader.setRequestHeader({ "X-Project-Token": token }));
  return <primitive object={gltf.scene} />;
}
