"use client";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Grid, ContactShadows } from "@react-three/drei";
import { Suspense } from "react";
import * as THREE from "three";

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
export default function ModelViewer({ modelUrl }: { modelUrl?: string }) {
  return <div className="h-[430px] w-full overflow-hidden rounded-xl bg-[#11161b]">
    <Canvas camera={{ position: [2.8, 1.9, 3.2], fov: 35 }} shadows>
      <color attach="background" args={["#11161b"]} />
      <ambientLight intensity={1.4} />
      <directionalLight position={[3,5,4]} intensity={2.2} castShadow />
      <Suspense fallback={null}>
        {modelUrl ? <ModelFromUrl url={modelUrl} /> : <ProxyFigure />}
        <Grid position={[0,0,0]} args={[8,8]} cellColor="#303942" sectionColor="#53615f" fadeDistance={10} />
        <ContactShadows position={[0,.005,0]} opacity={.35} scale={4} blur={2} />
      </Suspense>
      <OrbitControls makeDefault target={[0,1,0]} />
    </Canvas>
  </div>;
}
function ModelFromUrl({ url }: { url: string }) {
  const { useGLTF } = require("@react-three/drei") as typeof import("@react-three/drei");
  const gltf = useGLTF(url);
  return <primitive object={gltf.scene} />;
}
