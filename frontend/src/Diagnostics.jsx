import React from 'react';
import Plot from 'react-plotly.js';
import { useMissionStore } from './store';

export default function Diagnostics() {
  const t = useMissionStore(state => state.t);
  const data = useMissionStore(state => state.data);
  const demMatrix = useMissionStore(state => state.demMatrix);

  const isJammed = t >= 100;
  const isScanning = t >= 180;
  const isFusing = t >= 260;

  // Radar Altimeter: Extract exact DEM values under the TRUE path over a trailing window
  const RADAR_WINDOW = 40;
  let radarY = [];
  if (isScanning) {
    const startIdx = Math.max(0, t - RADAR_WINDOW);
    for (let i = startIdx; i <= t; i++) {
      // Add a tiny bit of sensor noise to the true DEM altitude
      radarY.push(data.true_z[i] + (Math.random() * 2 - 1));
    }
  }

  // Realistic NCC Correlation Heatmap
  const HM_SIZE = 40;
  const hm = Array.from({length: HM_SIZE}, () => new Array(HM_SIZE).fill(0));
  let bestMatchX = null;
  let bestMatchY = null;

  if (isJammed) {
    for (let y = 0; y < HM_SIZE; y++) {
      for (let x = 0; x < HM_SIZE; x++) {
        // Base noise
        let val = Math.random() * 0.2;
        
        if (isScanning) {
          // As confidence grows, a true Gaussian peak emerges at the center
          const distSq = Math.pow(x - 20, 2) + Math.pow(y - 20, 2);
          const sigma = isFusing ? 1.5 : Math.max(1.5, 8.0 - (t - 180) * 0.08); // Sharpens over time
          const peakHeight = data.conf[t]; 
          
          val += Math.exp(-distSq / (2 * Math.pow(sigma, 2))) * peakHeight;
        }
        
        hm[y][x] = val;
      }
    }
    
    if (isScanning) {
      bestMatchX = [20]; // Center of heatmap patch
      bestMatchY = [20];
    }
  }

  return (
    <div className="w-full h-full flex flex-col gap-4">
      {/* Radar Altimeter */}
      <div className="glass-panel flex-1 flex flex-col overflow-hidden relative">
        <div className="absolute top-2 left-2 z-10 text-[0.6rem] text-priCyan tracking-widest font-bold">RADAR ALTIMETER (TERRAIN PROFILE)</div>
        <Plot
          data={[{ y: radarY, type: 'scatter', mode: 'lines', line: {color: '#10B981', width: 2}, fill: 'tozeroy', fillcolor: 'rgba(16,185,129,0.2)' }]}
          layout={{
            margin: {l:0, r:0, t:0, b:0},
            paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
            xaxis: {visible: false, range: [0, RADAR_WINDOW]}, yaxis: {visible: false, range: [40, 100]},
            uirevision: 'radar'
          }}
          config={{displayModeBar: false}}
          style={{width: '100%', height: '100%'}}
        />
      </div>

      {/* Heatmap */}
      <div className="glass-panel flex-1 flex flex-col overflow-hidden relative">
        <div className="absolute top-2 left-2 z-10 text-[0.6rem] text-priCyan tracking-widest font-bold">NCC CORRELATION HEATMAP</div>
        <Plot
          data={[
            { z: hm, type: 'heatmap', colorscale: 'Viridis', showscale: false },
            { x: bestMatchX, y: bestMatchY, type: 'scatter', mode: 'markers', marker: {color: '#EF4444', size: 8, symbol: 'cross'} }
          ]}
          layout={{
            margin: {l:0, r:0, t:0, b:0},
            paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
            xaxis: {visible: false}, yaxis: {visible: false},
            uirevision: 'heatmap'
          }}
          config={{displayModeBar: false}}
          style={{width: '100%', height: '100%'}}
        />
      </div>

      {/* Localization Error Curve */}
      <div className="glass-panel flex-1 flex flex-col overflow-hidden relative p-2">
        <div className="absolute top-2 left-2 z-10 text-[0.6rem] text-priCyan tracking-widest font-bold">LOCALIZATION ERROR HISTORY</div>
        <Plot
          data={[
            { x: data.t_arr.slice(0, t+1), y: data.ins_err.slice(0, t+1), type: 'scatter', mode: 'lines', line: {color: '#EF4444', width: 2}, name: 'INS Drift' },
            { x: data.t_arr.slice(0, t+1), y: data.tan_err.slice(0, t+1), type: 'scatter', mode: 'lines', line: {color: '#10B981', width: 3}, name: 'TAN Corrected' }
          ]}
          layout={{
            margin: {l:40, r:20, t:40, b:30},
            paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
            font: {color: '#94A3B8', size: 10, family: 'monospace'},
            yaxis: {title: 'Error (m)', type: 'log', gridcolor: '#1E3A5F', zeroline: false},
            xaxis: {title: 'Mission Time (s)', gridcolor: '#1E3A5F', range: [0, 600], zeroline: false},
            showlegend: true,
            legend: {x: 0.05, y: 0.95, bgcolor: 'rgba(15,23,42,0.8)', font: {color: 'white'}},
            uirevision: 'error'
          }}
          config={{displayModeBar: false}}
          style={{width: '100%', height: '100%'}}
        />
      </div>
    </div>
  );
}
