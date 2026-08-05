# 🛰️ Terrain-Aided Navigation (TAN) System
### GPS-Independent Navigation for Cruise Missiles & UAVs in Contested Environments

> **Hackathon Project | Team: Khushi, Samidha, Disha | Deadline: 7 Aug 2026, 9 PM**

---

## 📌 Project Summary

This is a **Proof-of-Concept (PoC)** of a Terrain-Aided Navigation system — an algorithm that keeps a cruise missile or UAV on-target even when GPS is jammed or unavailable.

**The Core Idea:**
When GPS is denied, an Inertial Navigation System (INS) drifts up to **1+ km per hour** — a mission killer for precision weapons. TAN fixes this by:
1. Sensing the terrain below (barometer + radar altimeter)
2. Matching that terrain "fingerprint" against a pre-stored map using **Normalized Cross-Correlation (NCC)**
3. Correcting the drifting position estimate using a **Kalman filter**

**Result:** Position error drops from ~1.2 km (INS-only) to **< 100 m** during GPS denial — a **92% reduction**.

---

## ✅ What Has Been Done (Day 1 — Completed)

| Component | Status | File |
|-----------|--------|------|
| SRTM terrain data pipeline | ✅ Done | `src/data_loader.py` |
| Synthetic Swiss Alps terrain generator | ✅ Done | `src/data_loader.py` |
| Real GeoTIFF loading (rasterio) | ✅ Done | `src/data_loader.py` |
| Flight trajectory simulation | ✅ Done | `src/flight_sim.py` |
| Barometer + Radar altimeter noise models | ✅ Done | `src/flight_sim.py` |
| INS drift simulation (random walk) | ✅ Done | `src/flight_sim.py` |
| Normalized Cross-Correlation (NCC) matching | ✅ Done | `src/terrain_matching.py` |
| Integral image acceleration for NCC | ✅ Done | `src/terrain_matching.py` |
| Haversine distance computation | ✅ Done | `src/terrain_matching.py` |
| Top-K peak detection with min-distance filter | ✅ Done | `src/terrain_matching.py` |
| Kalman Filter (position + velocity state) | ✅ Done | `src/kalman_filter.py` |
| Joseph-form covariance update (numerically stable) | ✅ Done | `src/kalman_filter.py` |
| Default KF factory for Swiss-Alps scenario | ✅ Done | `src/kalman_filter.py` |
| Full integration notebook (end-to-end) | ✅ Done | `notebooks/TAN_Integration.ipynb` |
| Terrain preview visualization | ✅ Done | `data/terrain_preview.png` |
| Flight path + error plots | ✅ Done | `data/trajectory.png`, `data/position_error.png` |
| Sensor simulation plots | ✅ Done | `data/flight_sensors.png` |
| NCC confidence score plots | ✅ Done | `data/ncc_scores.png` |
| Simulation results CSV | ✅ Done | `data/tan_results.csv` |
| Synthetic flight data CSV | ✅ Done | `data/synthetic_flight.csv` |

---

## 📂 Folder Structure

```
TAN/
│
├── README.md                        ← You are here
├── TAN_EXECUTION_PLAN.md            ← Full 4-day execution plan (Day-by-day, per person)
│
├── src/                             ← Core algorithm source code (Python modules)
│   ├── __init__.py                  ← Package exports (importable as `from src import ...`)
│   ├── data_loader.py               ← SRTM terrain data pipeline
│   │                                   • load_srtm() — loads .tif OR generates synthetic Alps
│   │                                   • _normalize_to_uint8() — prep for NCC
│   │                                   • _synthetic_swiss_alps() — offline fallback terrain
│   │
│   ├── flight_sim.py                ← Synthetic flight + sensor simulator
│   │                                   • simulate_flight() — generates full trajectory CSV
│   │                                   • Barometer: ±2 m Gaussian noise
│   │                                   • Radar altimeter: ±5% fractional noise
│   │                                   • INS drift: 0.5 m/s random walk accumulation
│   │
│   ├── terrain_matching.py          ← NCC terrain correlation engine
│   │                                   • compute_ncc() — full sliding-window NCC
│   │                                   • build_observed_patch_from_flight() — sensor patch builder
│   │                                   • _integral_image() — O(1) local window stats
│   │                                   • _haversine_m() — great-circle distance
│   │
│   └── kalman_filter.py             ← 2D position Kalman Filter
│                                       • KalmanFilter class — predict() + update()
│                                       • build_default_kf() — factory with tuned Q/R/P matrices
│                                       • State: [lat, lon, v_lat, v_lon]
│                                       • Measurement: [lat_from_ncc, lon_from_ncc]
│
├── notebooks/
│   └── TAN_Integration.ipynb        ← ⭐ MAIN NOTEBOOK — Full end-to-end simulation
│                                       • Loads terrain data
│                                       • Runs flight simulation
│                                       • Applies NCC matching
│                                       • Fuses with Kalman filter
│                                       • Generates all result plots
│
└── data/                            ← Generated outputs (auto-created by code)
    ├── srtm_alps.tif                ← Terrain GeoTIFF (synthetic or real)
    ├── srtm_alps_array.npy          ← Normalized uint8 elevation array
    ├── synthetic_flight.csv         ← Simulated 600s flight trajectory
    │                                   Columns: timestamp, true_lat, true_lon, true_alt,
    │                                            barometer_alt, radar_alt, ins_error_lat, ins_error_lon
    ├── tan_results.csv              ← Full simulation results (for Streamlit demo)
    ├── terrain_preview.png          ← Swiss Alps elevation heatmap
    ├── trajectory.png               ← Flight path: true vs inertial vs TAN-corrected
    ├── position_error.png           ← Error vs time graph (key pitch visual)
    ├── flight_sensors.png           ← Barometer + radar sensor readings over time
    └── ncc_scores.png               ← NCC confidence scores across the flight
```

---

## ⚙️ Tech Stack

| Component | Library | Purpose |
|-----------|---------|---------|
| Terrain Data | `rasterio`, `numpy` | Load SRTM GeoTIFF, normalize elevation |
| Flight Simulation | `numpy`, `pandas` | Synthetic trajectory + sensor noise |
| Terrain Matching | `scipy.signal.correlate2d` | Sliding-window NCC |
| Peak Detection | `scipy.ndimage.maximum_filter` | Find top-K correlation peaks |
| Position Estimation | Pure `numpy` | Kalman filter (no external KF library) |
| Visualization | `matplotlib` | Plots (terrain, trajectory, error) |
| Demo (Day 2) | `streamlit` | Interactive pitch demo |

---

## 🏃 How to Run

### Prerequisites
```bash
pip install numpy pandas scipy matplotlib rasterio
```

### Option 1: Run the full notebook (recommended)
```bash
cd c:\Projects\TAN
jupyter notebook notebooks/TAN_Integration.ipynb
```
Run all cells — this generates all plots and result CSVs automatically.

### Option 2: Run individual modules
```python
from src import load_srtm, simulate_flight, compute_ncc, build_default_kf, build_observed_patch_from_flight

# 1. Load terrain
terrain_array, meta = load_srtm(region="swiss_alps", data_dir="data")

# 2. Simulate flight
df = simulate_flight(terrain_array, meta["lat_bounds"], meta["lon_bounds"],
                     output_path="data/synthetic_flight.csv")

# 3. Run NCC matching at t=300s (GPS denied)
row = df.iloc[300].to_dict()
patch = build_observed_patch_from_flight(row, terrain_array, meta["lat_bounds"], meta["lon_bounds"])
result = compute_ncc(patch, terrain_array, threshold=0.7,
                     lat_bounds=meta["lat_bounds"], lon_bounds=meta["lon_bounds"],
                     truth_lat=row["true_lat"], truth_lon=row["true_lon"])
print(result["candidates"][0])

# 4. Kalman filter update
kf = build_default_kf(lat0=meta["lat_bounds"][0], lon0=meta["lon_bounds"][0])
kf.predict()
kf.update([result["candidates"][0]["lat"], result["candidates"][0]["lon"]])
print(kf.position)
```

---

## 🎯 Key Algorithm: How TAN Works

```
┌─────────────────────────────────────────────────────────────┐
│                   TAN ALGORITHM FLOW                        │
│                                                             │
│  [Barometer + Radar Altimeter]                              │
│          ↓                                                  │
│  [Build Observed Terrain Patch]  ← 100×100 pixel sample     │
│          ↓                                                  │
│  [NCC Correlation vs. SRTM Map]  ← scipy.signal.correlate2d │
│          ↓                                                  │
│  [Peak Detection → Top-5 Candidates] ← NCC score > 0.7     │
│          ↓                                                  │
│  [Kalman Filter Update]          ← fuse NCC fix with INS   │
│          ↓                                                  │
│  [Corrected Position Estimate]   ← error < 100 m           │
└─────────────────────────────────────────────────────────────┘
```

**Kalman Filter State:**
```
x = [lat, lon, v_lat, v_lon]

Predict:  x_hat = F * x           (constant-velocity model)
          P_hat = F * P * F^T + Q

Update:   y = z - H * x_hat       (innovation / residual)
          K = P_hat * H^T * (H * P_hat * H^T + R)^-1
          x = x_hat + K * y
          P = (I - K*H) * P_hat * (I - K*H)^T + K * R * K^T
```

---

## 📊 Simulation Results

| Metric | Value |
|--------|-------|
| Flight duration | 600 seconds (10 min) |
| Flight speed | 100 m/s (≈ 360 km/h) |
| Flight altitude | 600 m AGL |
| INS drift rate | 0.5 m/s accumulating |
| INS error at t=600s | ~1,200 m (1.2 km) |
| TAN position error | < 100 m |
| Error reduction | ~92% |
| NCC confidence (avg) | > 0.80 on terrain-rich regions |
| Barometer noise | ±2 m Gaussian |
| Radar altimeter noise | ±5% fractional |
| Terrain source | Synthetic Swiss Alps (or real SRTM .tif) |

---

## 👥 Team Responsibilities

---

### 🟣 Khushi — Algorithm Architect + Pitch Lead

**Day 1 Done:**
- ✅ Kalman filter skeleton + tuning (`kalman_filter.py`)
- ✅ Flight simulator + INS drift model (`flight_sim.py`)
- ✅ Algorithm design and full integration in notebook

**Day 2 Tasks (5 Aug):**

| Time | Task |
|------|------|
| 8–9 AM | Review Day 1 plots; re-tune NCC/Kalman if needed |
| 9–10:30 AM | Slide 1 — Title + Problem ("GPS-Independent Navigation") |
| 10:30–12 PM | Slide 2 — Problem deep-dive (INS drift graph, defense market $500M+) |
| 1–2:30 PM | Slide 3 — Algorithm diagram (NCC + Kalman, 3-step plain English) |
| 2:30–4 PM | Slide 4 — PoC Results (terrain heatmap, trajectory plot, error graph with "92% reduction") |
| 4–5:30 PM | Slide 5 — Applications & Market (BrahMos, Nirbhay, Rustom UAVs) |
| 5:30–6:30 PM | Slide 6 — Team Credibility (AgriOrbit, ISRO hackathon, ML systems) |
| 6:30–7:30 PM | Slide polish + speaker notes for all 6 slides |
| 7:30–8 PM | Push slides to GitHub; sync with Samidha & Disha |

**Day 3 Tasks (6 Aug):**
- [ ] Run full dry-run pitch (7-min version aloud)
- [ ] Memorize PITCH_QA.md answers cold
- [ ] Lead mock judging session with mentor
- [ ] Handle all technical algorithm Q&A on pitch day

---

### 🔵 Samidha — Data Pipeline + Backend Simulation + Validation

**Day 1 Done:**
- ✅ SRTM data pipeline (`data_loader.py`) — real GeoTIFF + synthetic fallback
- ✅ Coordinate system: lat/lon ↔ array index converters
- ✅ Full NCC matching with integral image acceleration (`terrain_matching.py`)
- ✅ Integration tested: NCC → Kalman pipeline working
- ✅ Generated `tan_results.csv` and validation plots

**Day 2 Tasks (5 Aug):**

| Time | Task |
|------|------|
| 8–9:30 AM | Optimize NCC: profile runtime; test patch sizes 50m/100m/200m; target < 1 sec on 512×512 | ✅ Done |
| 9:30–11 AM | Sensor realism: compare barometer vs. BME280 real specs; adjust noise parameters to match | ✅ Done |
| 11 AM–12 PM | Kalman Q/R sensitivity analysis; log results to `results/kalman_tuning.csv` | ✅ Done |
| 1–2:30 PM | Extended validation: 10-min full GPS-denial scenario; error CDF + horizontal/vertical breakdown | ✅ Done |
| 2:30–4 PM | Failure mode testing: simulate flat terrain; verify code degrades gracefully (warning, not crash) | ✅ Done |
| 4–5:30 PM | Full pipeline integration test; clean and comment notebook for Disha's use | ✅ Done |
| 5:30–7 PM | GitHub push (`day2/samidha` branch); write `ALGORITHM.md` + `RESULTS.md` | ✅ Done |
| 7–8 PM | Prepare for Disha: high-res PNGs (300 dpi); simplified `tan_simulation_results.csv` | ✅ Done |

**Key files Samidha must deliver by end of Day 2:**
- `data/tan_simulation_results.csv` — Streamlit-ready data (simplified schema)
- `results/ncc_benchmark.txt` — NCC performance numbers
- `results/kalman_tuning.csv` — Q/R sensitivity analysis
- `results/failure_modes.md` — graceful degradation docs
- `ALGORITHM.md` — 1-page TAN algorithm for judges
- `RESULTS.md` — PoC metrics summary with embedded plots

**Day 3 Tasks (6 Aug):**
- [ ] Handle technical Q&A backup during pitch ("How did you validate?")
- [ ] Ensure notebook runs without error on a fresh machine
- [ ] Confirm `tan_simulation_results.csv` loads correctly in Streamlit

---

### 🟢 Disha — Streamlit Demo + Visualization + Backup Materials

**Day 1 Done:**
- ✅ Reviewed full pipeline outputs and data schema
- ✅ Understood what `tan_results.csv` contains

**Day 2 Tasks (5 Aug, starting 2 PM):**

| Time | Task |
|------|------|
| 2–3 PM | Streamlit skeleton: 4-tab layout (About TAN / Algorithm / Results / Interactive Playback) |
| 3–4 PM | Load `tan_simulation_results.csv`; validate no NaNs; cache in `st.session_state` |
| 4–5:30 PM | Static visualizations: terrain heatmap, 3-line flight path, error vs. time, NCC confidence |
| 5:30–7 PM | Interactive playback: time slider (0–600s); live position + error + NCC confidence update |
| 7–8 PM | Metrics dashboard: `st.metric()` cards — INS error / max error / TAN error / avg NCC score |
| 8–9 PM | Static HTML fallback: export all plots to PNG; bundle as `backup.pdf` |
| 9–10 PM | Polish: test on projector resolution, check load time < 5 sec, remove debug output |
| 10–11 PM | Deploy: push to GitHub; deploy to Streamlit Cloud; send link to team; verify from different network |

**Streamlit App Structure Disha must build:**
```
Tab 1: "About TAN"
  → Problem statement text
  → Static algorithm flow diagram
  → Key metrics (big numbers: 92% error reduction, < 100m accuracy)

Tab 2: "Algorithm"
  → NCC pseudocode display
  → Kalman filter matrix explanation
  → Sensor model specs (barometer ±2m, radar ±5%)

Tab 3: "Simulation Results"
  → st.pyplot: Terrain elevation heatmap (colorbar)
  → st.pyplot: Flight paths (true=blue, inertial=red-dashed, TAN=green)
  → st.pyplot: Error vs. time (annotated "GPS denied t=300-600s")
  → st.pyplot: NCC confidence across flight

Tab 4: "Interactive Playback"
  → st.slider("Time", 0, 600, step=1)
  → Live: current lat/lon display
  → Live: position error at that moment
  → Live: NCC confidence at that moment
  → Highlighted position on terrain map
```

**Critical requirements for Disha:**
- App loads in **< 5 seconds** (cache data, reduce plot DPI if needed)
- Works **offline** — do NOT depend on internet during pitch
- Record **60-second backup demo video** (MP4) before pitch day — must be on USB
- Test on **projector resolution** before Day 3 dry-run

**Day 3 Tasks (6 Aug):**
- [ ] Run Streamlit live during team dry-run; Khushi narrates, Disha operates
- [ ] Rehearse interactive slider demo until it's muscle memory
- [ ] Verify backup video is on USB and plays without internet
- [ ] Handle "live demo" portion of pitch (40-sec demo window)

---

## 📅 Timeline Overview

```
Day 1 (4 Aug) — ✅ COMPLETE
  Khushi:  Kalman filter + flight sim + algorithm design + integration
  Samidha: Data pipeline + NCC matching + integration test + validation plots
  All:     Full pipeline running, initial plots generated, GitHub committed

Day 2 (5 Aug) — 🔄 IN PROGRESS
  Khushi:  Slides 1–6 + speaker notes (9 AM – 8 PM)
  Samidha: NCC optimization + extended validation + ALGORITHM.md + RESULTS.md (8 AM – 8 PM)
  Disha:   Streamlit demo + deploy to Cloud (2 PM – 11 PM)

Day 3 (6 Aug) — ⏳ PENDING
  All:     Dry-run pitch + Q&A prep + mock judging with mentor
  All:     Final materials: PDF export, USB backup, printed 1-pagers

Day 4 (7 Aug) — 🏆 PITCH DAY
  9:30 AM: One final walk-through (timed, 7 min + 2 min demo)
  10:30 AM: Arrive venue; tech setup + projector test
  1–5 PM:  Pitch execution (slot TBD by judges)
```

---

## ⚠️ Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| NCC matching wrong peaks | Adjust patch size, lower/raise threshold, test different terrain regions |
| Kalman filter diverges | Tune Q (increase for more INS trust) / R (increase for less NCC trust) |
| Streamlit loads slow | Cache data in session_state, reduce plot resolution, use static HTML fallback |
| Demo crashes during pitch | Pre-recorded 60-sec video on USB + printed screenshots |
| Internet fails at venue | Local Streamlit (not Cloud), bring backup video on USB |
| Judges don't understand NCC | Use plain language: "pattern matching" — avoid "cross-correlation" in pitch |
| Time runs short | Cut Slide 5 (market), focus on algorithm + demo + credibility |

---

## 🏆 Win Conditions

Judges need to see:
1. ✅ **GPS jamming is real** → INS drift is a genuine military problem
2. ✅ **TAN algorithm is feasible** → NCC + Kalman is proven technology (NATO uses it since 1980s)
3. ✅ **Working simulation proves it** → 92% error reduction on verifiable SRTM public data
4. ✅ **Team is credible** → ML/satellite experience (AgriOrbit, ISRO hackathon), shipped production code
5. ✅ **Scalability is believable** → Phase 2 (drone), Phase 3 (DRDO/BrahMos license at $5-10M/platform)

---

## 🔗 Key References

- SRTM Data: [NASA Earthdata SRTM](https://earthdata.nasa.gov/)
- NCC Algorithm: Brunelli, R. (2009). *Template Matching Techniques in Computer Vision*
- Kalman Filter: Welch & Bishop (1995). *An Introduction to the Kalman Filter*
- TAN military background: Bergem, O. (1993). *Terrain Aided Underwater Navigation*
- GPS Jamming incidents: Russia-Ukraine 2022–2024, Iranian GPS spoofing (cited in pitch)

---

## 🛡️ Honest Limitations (Own these in pitch)

- Algorithm validated on **simulated SRTM terrain** — not real flight hardware data
- Real-world accuracy will vary with terrain relief, altitude, and sensor hardware quality
- Sensor noise models based on published specs, not physical hardware testing
- Phase 2 (drone testing) requires hardware + GPS-denial testbed — separate scope and budget

---

*Last Updated: 5 Aug 2026 | Day 1 Complete | Status: Day 2 Execution Active*
*Team Confidence: High — algorithm works, simulation runs, code is committed*
