import React from 'react';
import { useMissionStore } from './store';
import { Satellite, ShieldAlert, Crosshair, Map as MapIcon } from 'lucide-react';

export default function HUD() {
  const t = useMissionStore(state => state.t);
  const data = useMissionStore(state => state.data);
  
  const isJammed = t >= 100;
  const isScanning = t >= 180;
  const isFusing = t >= 260;
  const isSuccess = t >= 400;

  const phase = !isJammed ? "NOMINAL" : (!isScanning ? "GPS JAMMED / DRIFT" : (!isFusing ? "TERRAIN SCANNING" : (!isSuccess ? "KALMAN RECOVERY" : "MISSION SUCCESS")));
  const phaseColor = !isJammed ? "text-succGreen" : (!isScanning ? "text-critRed" : (!isFusing ? "text-warnOrange" : "text-priCyan"));
  
  const err = data.tan_err[t];
  const conf = data.conf[t];

  return (
    <div className={`h-16 w-full flex items-center justify-between px-6 border-b border-borderPanel ${isJammed && !isScanning ? 'bg-critRed/20' : (isSuccess ? 'bg-succGreen/20' : 'bg-bgPanel')} transition-colors duration-500 z-50 absolute top-0`}>
      <div className="flex items-center gap-2">
        <MapIcon className="text-priCyan" />
        <div>
          <div className="text-[0.6rem] text-slate-400 tracking-widest">MISSION TIME</div>
          <div className="font-mono text-xl text-priCyan font-bold">T+{t}s</div>
        </div>
      </div>
      
      <div className="flex items-center gap-2">
        <ShieldAlert className={phaseColor} />
        <div>
          <div className="text-[0.6rem] text-slate-400 tracking-widest">PHASE</div>
          <div className={`font-mono text-xl font-bold ${phaseColor}`}>{phase}</div>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <Satellite className={isJammed ? 'text-critRed animate-pulse' : 'text-succGreen'} />
        <div>
          <div className="text-[0.6rem] text-slate-400 tracking-widest">GPS STATUS</div>
          <div className={`font-mono text-xl font-bold ${isJammed ? 'text-critRed' : 'text-succGreen'}`}>{isJammed ? '0 (LOST)' : '12 (LOCKED)'}</div>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <Crosshair className={isScanning ? 'text-priCyan' : 'text-slate-600'} />
        <div>
          <div className="text-[0.6rem] text-slate-400 tracking-widest">NCC CONFIDENCE</div>
          <div className={`font-mono text-xl font-bold ${conf > 0.8 ? 'text-succGreen' : (conf > 0.4 ? 'text-warnOrange' : 'text-critRed')}`}>
            {conf.toFixed(2)}
          </div>
        </div>
      </div>

      <div>
        <div className="text-[0.6rem] text-slate-400 tracking-widest">LOCALIZATION ERROR</div>
        <div className={`font-mono text-xl font-bold ${err > 500 ? 'text-critRed' : 'text-succGreen'}`}>
          {err < 1000 ? err.toFixed(1) + ' m' : (err/1000).toFixed(2) + ' km'}
        </div>
      </div>
    </div>
  );
}
