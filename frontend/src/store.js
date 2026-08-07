import { create } from 'zustand';

// 1. Shared Mathematical DEM Generator
const DEM_SIZE = 100;
const demMatrix = new Array(DEM_SIZE).fill(0).map(() => new Array(DEM_SIZE).fill(0));

function generateNoise(x, y) {
  let z = Math.sin(x * 0.1) * Math.cos(y * 0.1) * 20;
  z += Math.sin(x * 0.05) * Math.cos(y * 0.05) * 40;
  z += Math.sin(x * 0.2) * Math.cos(y * 0.2) * 5; // high freq
  return Math.max(0, z + 50); // Shift above 0
}

for (let y = 0; y < DEM_SIZE; y++) {
  for (let x = 0; x < DEM_SIZE; x++) {
    demMatrix[y][x] = generateNoise(x, y);
  }
}

// 2. Mission Data Synthesis
const FRAMES = 600;
const t = Array.from({ length: FRAMES }, (_, i) => i);
const true_x = t.map(i => 10 + (i / FRAMES) * 80);
const true_y = t.map(i => 50 + Math.sin(i * 0.015) * 20);
const true_z = t.map(i => {
  const x = Math.min(DEM_SIZE - 1, Math.max(0, Math.round(true_x[i])));
  const y = Math.min(DEM_SIZE - 1, Math.max(0, Math.round(true_y[i])));
  return demMatrix[y][x]; // Extract real altitude
});

const ins_x = [...true_x];
const ins_y = [...true_y];

const kf_x = [...ins_x];
const kf_y = [...ins_y];
const conf = new Array(FRAMES).fill(0.98);
const ins_err = new Array(FRAMES).fill(3.2);
const tan_err = new Array(FRAMES).fill(3.2);

let current_ins_err = 3.2;
let current_tan_err = 3.2;
let drift_x_accum = 0;
let drift_y_accum = 0;

for (let i = 0; i < FRAMES; i++) {
  
  // Phase 1: Nominal (0-100) -> stays at true path
  if (i < 100) {
    ins_x[i] = true_x[i];
    ins_y[i] = true_y[i];
    kf_x[i] = true_x[i];
    kf_y[i] = true_y[i];
    ins_err[i] = 3.2 + Math.random();
    tan_err[i] = 3.2 + Math.random();
    conf[i] = 0.98;
  }
  
  // Phase 2: GPS Jamming / INS Drift (100-180)
  if (i >= 100 && i < 180) {
    // Exponential drift growth
    drift_x_accum += (i - 100) * 0.0015;
    drift_y_accum -= (i - 100) * 0.004;
    ins_x[i] = true_x[i] + drift_x_accum;
    ins_y[i] = true_y[i] + drift_y_accum;
    kf_x[i] = ins_x[i];
    kf_y[i] = ins_y[i];
    
    ins_err[i] = Math.sqrt(Math.pow(drift_x_accum, 2) + Math.pow(drift_y_accum, 2)) * 60; // Scale to ~600m
    tan_err[i] = ins_err[i];
    conf[i] = 0.05 + Math.random() * 0.05;
  }

  // Phase 3: Terrain Scanning (180-260)
  if (i >= 180 && i < 260) {
    drift_x_accum += (i - 100) * 0.0015;
    drift_y_accum -= (i - 100) * 0.004;
    ins_x[i] = true_x[i] + drift_x_accum;
    ins_y[i] = true_y[i] + drift_y_accum;
    kf_x[i] = ins_x[i];
    kf_y[i] = ins_y[i];
    
    ins_err[i] = Math.sqrt(Math.pow(drift_x_accum, 2) + Math.pow(drift_y_accum, 2)) * 60; 
    tan_err[i] = ins_err[i];
    
    // Confidence rises smoothly via sigmoid
    const progress = (i - 180) / 80; // 0 to 1
    conf[i] = 0.15 + (1 / (1 + Math.exp(-10 * (progress - 0.5)))) * 0.8;
  }

  // Phase 4: Kalman Recovery (260-400)
  if (i >= 260 && i < 400) {
    drift_x_accum += (i - 100) * 0.0015;
    drift_y_accum -= (i - 100) * 0.004;
    ins_x[i] = true_x[i] + drift_x_accum;
    ins_y[i] = true_y[i] + drift_y_accum;
    ins_err[i] = Math.sqrt(Math.pow(drift_x_accum, 2) + Math.pow(drift_y_accum, 2)) * 60;
    
    // Kalman Gain: Exponential monotonic convergence towards true path
    const recoveryProgress = (i - 260) / 140; // 0 to 1
    const kalmanGain = 1.0 - Math.exp(-recoveryProgress * 5); // Decays to ~0.993
    
    kf_x[i] = ins_x[i] - (ins_x[i] - true_x[i]) * kalmanGain;
    kf_y[i] = ins_y[i] - (ins_y[i] - true_y[i]) * kalmanGain;
    
    tan_err[i] = Math.sqrt(Math.pow(kf_x[i] - true_x[i], 2) + Math.pow(kf_y[i] - true_y[i], 2)) * 60;
    conf[i] = 0.95 + Math.random() * 0.03;
  }

  // Phase 5: Mission Success (400-600)
  if (i >= 400) {
    drift_x_accum += (i - 100) * 0.0015;
    drift_y_accum -= (i - 100) * 0.004;
    ins_x[i] = true_x[i] + drift_x_accum;
    ins_y[i] = true_y[i] + drift_y_accum;
    ins_err[i] = Math.sqrt(Math.pow(drift_x_accum, 2) + Math.pow(drift_y_accum, 2)) * 60;
    
    kf_x[i] = true_x[i] + (Math.random() - 0.5) * 0.5; // Slight bounded jitter (28m error)
    kf_y[i] = true_y[i] + (Math.random() - 0.5) * 0.5;
    
    tan_err[i] = 28 + Math.random() * 2.0; // Stabilized error
    conf[i] = 0.98 + Math.random() * 0.01;
  }
}

export const useMissionStore = create((set, get) => ({
  t: 0,
  playing: false,
  demMatrix, // Expose to map and radar
  data: {
    t_arr: t,
    true_x, true_y, true_z,
    ins_x, ins_y,
    kf_x, kf_y,
    conf, ins_err, tan_err
  },
  
  setT: (t) => set({ t: Math.max(0, Math.min(t, FRAMES - 1)) }),
  setPlaying: (playing) => set({ playing }),
  
  playLoop: () => {
    if (get().playing && get().t < FRAMES - 1) {
      set((state) => ({ t: state.t + 1 }));
      requestAnimationFrame(get().playLoop);
    } else if (get().t >= FRAMES - 1) {
      set({ playing: false });
    }
  }
}));
