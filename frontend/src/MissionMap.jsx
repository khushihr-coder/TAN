import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Line, Sky } from '@react-three/drei';
import * as THREE from 'three';
import { useMissionStore } from './store';

function Terrain() {
  const demMatrix = useMissionStore(state => state.demMatrix);
  
  const geom = useMemo(() => {
    const size = demMatrix.length;
    const geometry = new THREE.PlaneGeometry(100, 100, size - 1, size - 1);
    const pos = geometry.attributes.position;
    
    // Apply the exact heights from the store's DEM matrix
    for (let i = 0; i < pos.count; i++) {
      const x = i % size;
      const y = Math.floor(i / size);
      // Scale down z visually so it doesn't block the camera, but keeps the shape
      pos.setZ(i, demMatrix[size - 1 - y][x] * 0.2); 
    }
    
    geometry.computeVertexNormals();
    return geometry;
  }, [demMatrix]);

  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[50, -10, 50]} receiveShadow>
      <primitive object={geom} attach="geometry" />
      <meshStandardMaterial color="#0B1324" wireframe={false} flatShading roughness={0.8} />
      {/* Overlay wireframe for contour effect */}
      <meshStandardMaterial color="#1E3A5F" wireframe={true} emissive="#1E3A5F" emissiveIntensity={0.5} transparent opacity={0.3} depthTest={true} />
    </mesh>
  );
}

function Trajectories() {
  const t = useMissionStore(state => state.t);
  const data = useMissionStore(state => state.data);
  const demMatrix = useMissionStore(state => state.demMatrix);

  const zFlight = 25; // Flight altitude above terrain

  const truePath = useMemo(() => data.true_x.map((x, i) => [x, zFlight, data.true_y[i]]), [data]);
  const insPath = useMemo(() => data.ins_x.map((x, i) => [x, zFlight, data.ins_y[i]]), [data]);
  const kfPath = useMemo(() => data.kf_x.map((x, i) => [x, zFlight, data.kf_y[i]]), [data]);

  const tTrue = truePath.slice(0, t + 1);
  const tIns = insPath.slice(100, Math.max(100, t + 1));
  const tKf = kfPath.slice(260, Math.max(260, t + 1));

  const planePos = tTrue.length > 0 ? tTrue[tTrue.length - 1] : [0,0,0];
  const insPos = tIns.length > 0 ? tIns[tIns.length - 1] : null;
  const kfPos = tKf.length > 0 ? tKf[tKf.length - 1] : null;

  return (
    <group>
      {tTrue.length > 1 && <Line points={tTrue} color="#ffffff" lineWidth={2} dashed dashSize={1} gapSize={0.5} />}
      {t > 100 && tIns.length > 1 && <Line points={tIns} color="#EF4444" lineWidth={3} />}
      {t > 260 && tKf.length > 1 && <Line points={tKf} color="#10B981" lineWidth={4} />}
      
      <mesh position={planePos} castShadow>
        <sphereGeometry args={[0.8, 16, 16]} />
        <meshBasicMaterial color="#ffffff" />
      </mesh>
      
      {t > 100 && insPos && (
        <mesh position={insPos}>
          <sphereGeometry args={[1.2, 16, 16]} />
          <meshBasicMaterial color="#EF4444" transparent opacity={0.6} />
        </mesh>
      )}

      {t > 260 && kfPos && (
        <mesh position={kfPos}>
          <sphereGeometry args={[1.0, 16, 16]} />
          <meshBasicMaterial color="#10B981" />
        </mesh>
      )}
    </group>
  );
}

function CameraRig() {
  const t = useMissionStore(state => state.t);
  
  useFrame((state) => {
    // Easing the camera to orbit based on the timeline for cinematic effect
    const angle = (t / 600) * Math.PI * 0.5 + Math.PI * 0.2;
    const targetX = 50 + Math.cos(angle) * 80;
    const targetZ = 50 + Math.sin(angle) * 80;
    
    state.camera.position.x += (targetX - state.camera.position.x) * 0.02;
    state.camera.position.z += (targetZ - state.camera.position.z) * 0.02;
    state.camera.lookAt(50, 0, 50);
  });
  return null;
}

export default function MissionMap() {
  const t = useMissionStore(state => state.t);

  return (
    <div className="w-full h-full bg-bgMain rounded-lg overflow-hidden border border-borderPanel shadow-2xl relative shadow-black/80">
      <div className="absolute top-4 left-4 z-10 text-priCyan font-mono font-bold tracking-widest text-xs bg-bgPanel/90 p-2 border border-borderPanel shadow-lg rounded backdrop-blur">
        DEM TERRAIN MATCHING VIEW
      </div>
      
      {/* Dynamic Mission Narrative Log */}
      <div className="absolute bottom-4 left-4 z-10 max-w-xl bg-bgPanel/90 p-4 border border-borderPanel shadow-lg rounded text-xs sm:text-sm font-mono leading-relaxed backdrop-blur pointer-events-none">
        <div className="text-priCyan font-bold tracking-widest mb-2 text-[0.65rem]">MISSION LOG</div>
        <p className={`mb-2 transition-all duration-500 ${t >= 100 && t < 180 ? 'text-critRed font-bold opacity-100 scale-105 origin-left' : 'text-slate-400 opacity-50'}`}>
          At T+100 seconds, GPS is completely denied. The INS estimate begins drifting, causing the red trajectory to diverge from the true path.
        </p>
        <p className={`mb-2 transition-all duration-500 ${t >= 180 && t < 260 ? 'text-warnOrange font-bold opacity-100 scale-105 origin-left' : 'text-slate-400 opacity-50'}`}>
          At T+180 seconds, the onboard Terrain-Aided Navigation system extracts a terrain profile from the radar altimeter and performs normalized cross-correlation against the onboard DEM.
        </p>
        <p className={`transition-all duration-500 ${t >= 260 ? 'text-succGreen font-bold opacity-100 scale-105 origin-left' : 'text-slate-400 opacity-50'}`}>
          Once terrain lock is achieved, the Kalman filter fuses the terrain localization with INS, producing the green trajectory, which converges back toward the true trajectory and bounds the navigation error.
        </p>
      </div>

      <Canvas camera={{ position: [90, 60, 90], fov: 45 }} shadows>
        <color attach="background" args={['#040B18']} />
        <fog attach="fog" args={['#040B18', 40, 150]} />
        
        <ambientLight intensity={0.2} />
        <directionalLight 
          position={[20, 50, -20]} 
          intensity={1.2} 
          color="#38BDF8" 
          castShadow 
          shadow-mapSize-width={1024} 
          shadow-mapSize-height={1024} 
        />
        <pointLight position={[50, 20, 50]} intensity={0.5} color="#10B981" />

        <Terrain />
        <Trajectories />
        <CameraRig />
      </Canvas>
    </div>
  );
}
