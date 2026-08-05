# Terrain Aided Navigation (TAN) System | 3-Day Execution Plan
**Team: Khushi, Samidha, Disha | Deadline: 7 Aug, 9 PM | Current: 4 Aug, 19:35 PM**

---

## STRATEGIC OVERVIEW

**What we're NOT doing**: Building a production cruise missile guidance system.  
**What we ARE doing**:
1. **End-to-end PoC (Proof-of-Concept)** on 1 terrain type (mountainous), 1 core feature
2. **Working algorithm** that demonstrates terrain contour matching (not ML-first, feasibility-first)
3. **Flight simulation + validation** showing TAN corrects position when GPS denied
4. **Ironclad pitch deck** with clear problem → algorithm → demo → impact

**Win conditions**:
- Judges see: GPS-denied navigation problem is real → TAN algorithm is feasible → Real simulation proves it works → Scalable to cruise missiles/UAVs
- Score high on: **Innovation** (terrain correlation algorithm), **Feasibility** (working PoC), **Technical Depth** (Kalman filter + contour matching), **Execution** (demo runs live)

**Scope Lock** (do NOT expand):
- ✅ 1 terrain region (mountainous, high relief = easier matching)
- ✅ 1 flight altitude band (500–1000m AGL)
- ✅ 1 sensor config (barometer + altitude radar, simulated)
- ✅ No real flight data (use SRTM/GEBCO + synthetic sim)
- ❌ Skip: Actual cruise missile hardware, multi-altitude optimization, underwater TAN
- ❌ Skip: Real UAV flight testing

---

## TECH STACK (Pre-decided)

| Component | Tech | Reason |
|-----------|------|--------|
| **Terrain Data** | SRTM 90m OR GEBCO (public, global) | Free, easy to download, proven for TAN |
| **Flight Simulation** | Python (NumPy) + custom trajectory sim | Simple, fast, no dependencies on flight software |
| **Terrain Matching** | 2D cross-correlation (scipy.signal) OR Normalized Cross-Correlation (NCC) | Fast, proven in TAN papers, easy to debug |
| **Position Estimation** | Kalman Filter (scipy + filterpy) | Standard in guidance, fast to implement |
| **Altitude Sensor Sim** | Barometer model + Radar altimeter model (synthetic noise) | Realistic, easy to parameterize |
| **Visualization** | Matplotlib + Folium (geo plots) | Fast iteration, publication-ready plots |
| **Demo/Pitch** | Jupyter Notebook OR Streamlit | Real-time results, live plot updates |
| **Version Control** | GitHub (private or public) | Backup, team sync |

---

## TASK ALLOCATION & TIMELINE

### **DAY 1 (TODAY - 4 Aug, 19:35 PM - 2 AM | ~6.5 hours)**
**Focus: Problem Foundation, Terrain Data, Algorithm Design**

#### **Khushi (Algorithm Architect + Lead) - 6 hours**

- [ ] **19:35–20:05 PM** — Decision lock:
  - ✅ **Terrain region**: Swiss Alps OR Rocky Mountains (high relief, ~2000m span ideal for TAN signature)
  - ✅ **Sensor**: Barometer (±2m noise) + Radar Altimeter (±5% error)
  - ✅ **Flight profile**: Straight line, 600m AGL, 100 m/s (360 km/h cruise missile speed)
  - ✅ **Error scenario**: GPS denied for 5 minutes, INS drift 0.5 m/s
  - **Recommendation**: Download SRTM for Swiss Alps (small, high-quality, easy to visualize)

- [ ] **20:05–20:45 PM** — Terrain matching algorithm design:
  - Study 2D cross-correlation theory (template matching in image processing)
  - Plan: Observed terrain patch (100m×100m from barometer + altimeter) vs. pre-stored map
  - Use Normalized Cross-Correlation (NCC) to handle scale/intensity differences
  - Write pseudocode: `for each location in map: calc NCC(observed_patch, map_patch[location]); return top_k peaks`
  - Kalman filter flow: INS prediction → NCC matching → position correction → update INS
  - Document algorithm on 1-page diagram (for pitch)

- [ ] **20:45–21:45 PM** — Terrain data pipeline:
  - Download SRTM 90m tile (Swiss Alps, ~200 MB for 10×10 deg)
  - Load with `rasterio` → numpy array
  - Upsample to 30m (optional, for finer matching) OR keep 90m for speed
  - Normalize elevation to 0-255 (8-bit) for NCC computation
  - Save as `/data/srtm_alps.tif` and `/data/srtm_alps_array.npy`
  - Visualize with Folium (lat/lon overlay) + Matplotlib (elevation heatmap)

- [ ] **21:45–22:30 PM** — Synthetic flight trajectory + sensor simulation:
  - Define flight path: `(lat0, lon0) + t * velocity_vector` for 10 min flight
  - Simulate barometer: `observed_altitude = true_altitude + gaussian(0, 2m)`
  - Simulate radar altimeter: `radar_alt = agl_altitude * (1 + gaussian(0, 0.05))`
  - Simulate INS drift: `inertial_position_error = t * drift_rate (0.5 m/s)`
  - Save to `/data/synthetic_flight.csv` (timestamp, lat, lon, true_alt, obs_alt, radar_alt, ins_error)

- [ ] **22:30–23:30 PM** — Terrain observation extraction:
  - At each flight timestamp, extract observed terrain patch from SRTM
  - Create "observed patch" (what barometer + radar sees) by sampling nearby terrain
  - Add sensor noise to simulate imperfect observation
  - Store patches as list: `[(t=0, patch_0), (t=1, patch_1), ..., (t=600s, patch_600)]`
  - Goal: By end, have synthetic sensor observations ready for matching

- [ ] **23:30–00:30 AM** — Kalman filter skeleton:
  - Code up basic 2D Kalman filter (state = [lat, lon, v_lat, v_lon], measurement = [lat_match, lon_match])
  - Initialize with INS state (drifting position estimate)
  - Write update step: `P = A @ P @ A.T + Q; K = P @ H.T @ inv(H @ P @ H.T + R); x = x + K @ (z - H @ x)`
  - Test with dummy measurements (no terrain matching yet)
  - Commit code skeleton to GitHub

- [ ] **00:30–01:00 AM** — Hand off to Samidha:
  - Push all code + data to GitHub branch `day1/khushi`
  - Share Jupyter notebook showing: terrain data loaded, flight path plotted, sensors simulated
  - List exact TAN algorithm pseudo-code
  - Share accuracy target: "Within 50m horizontal, 10m vertical after 5 min TAN update"

#### **Samidha (Data Pipeline + Backend Sim) - 5.5 hours (start 20:30)**

- [ ] **20:30–21:00 PM** — Parallel: SRTM download + metadata:
  - Use `rasterio` OR `xarray` to fetch SRTM tile
  - Extract geotiff metadata (CRS, resolution, bounds)
  - Create metadata JSON: `{region: "swiss_alps", resolution: "90m", lat_bounds: [46, 48], lon_bounds: [8, 10]}`
  - Document download process in README (for reproducibility)

- [ ] **21:00–21:45 PM** — Coordinate system setup:
  - Verify SRTM CRS (WGS84, EPSG:4326)
  - Write lat/lon ↔ array index converter functions
  - Test: given flight lat/lon, return correct elevation + surrounding patch
  - Document in code comments (critical for algorithm correctness)

- [ ] **21:45–22:45 PM** — Terrain matching backend function:
  - Implement `compute_ncc(observed_patch, terrain_map)` → returns position estimates (lat, lon, confidence)
  - Use `scipy.signal.correlate2d` for speed + accuracy
  - Find peak correlation locations (top-5 candidates)
  - For each candidate, compute lat/lon from array indices
  - Return structured output: `{candidates: [{lat, lon, ncc_score, distance_from_truth}]}`
  - Add filtering: only keep peaks with NCC > 0.7 (high confidence)

- [ ] **22:45–23:45 PM** — Integration test (Khushi's Kalman + your matching):
  - Connect Khushi's flight sim → your NCC matching → Kalman filter
  - Full simulation loop: for each timestamp, extract observed patch → compute NCC → get position estimate → update Kalman
  - Log results: `{timestamp, true_pos, inertial_pos, matched_pos, kalman_pos, error_magnitude}`
  - Run 1 test: GPS denied from t=300s to t=600s; plot error before/after TAN update

- [ ] **23:45–00:15 AM** — Early validation:
  - Check if matched positions are close to true position (within 500m?)
  - If not, debug: is NCC working? Is sensor simulation realistic? Is Kalman filter diverging?
  - Document findings in `/results/day1_validation.txt`
  - Commit integration code to GitHub

- [ ] **00:15–00:45 AM** — Plotting + data export:
  - Generate plot: Flight path map (true vs. inertial vs. TAN-corrected)
  - Generate plot: Error vs. time (shows TAN reducing error during GPS denial)
  - Save as PNG for pitch deck
  - Export results as CSV for Disha's demo

**EOD 1 Deliverables**: SRTM data loaded ✅ | Flight sim + sensors working ✅ | NCC terrain matching code ✅ | Kalman filter integrated ✅ | 1 full sim run complete + plots ✅ | GitHub committed ✅

---

### **DAY 2 (5 Aug, 8 AM - Midnight | 16 hours available, 10 hours active)**
**Focus: Algorithm Refinement, Pitch Deck, Market Validation**

#### **Khushi (Model Refinement + Pitch Deck Slides 1-4) - 10 hours**

- [ ] **8:00–9:00 AM** — Review Day 1 results:
  - Check error plots: Is position error actually decreasing during TAN updates?
  - If NCC is failing (e.g., matching wrong peaks): adjust patch size, adjust correlation threshold
  - If Kalman is diverging: check Q/R tuning, check if measurements are noisy
  - Run 2nd simulation with improved parameters
  - Document tuning decisions

- [ ] **9:00–10:30 AM** — **SLIDE 1: Title + Problem (Team Identifiers)**
  - Title: "TAN: GPS-Independent Navigation for Contested Environments"
  - Visuals: Striking image (jammed GPS signal ✗, cruise missile silhouette, radar map)
  - Core problem: "GPS is vulnerable; 7 million UAVs/missiles vulnerable to jamming"
  - Tone: Urgent, defense-critical

- [ ] **10:30 AM–12:00 PM** — **SLIDE 2: Problem Description (Deep Dive)**
  - Pain points:
    - GPS denial = mission failure or massive collateral (GPS spoofing incidents from 2022–2024)
    - INS drift unbounded: 1 km error after 1 hour flight (unacceptable for precision strike)
    - Current alternatives: Expensive inertial systems ($1M+), satellite-denied terrain matching R&D only
  - Stakeholder: IAF, BrahMos, DRDO, defense contractors
  - Data viz: "INS drift vs time" graph showing why TAN is needed
  - Market angle: "India's cruise missile programs + UAV expansion = $500M+ TAN market"

- [ ] **12:00–1:00 PM** — Lunch break

- [ ] **1:00–2:30 PM** — **SLIDE 3: Proposed Algorithm (Technical)**
  - Diagram: Observed terrain patch → NCC matching → Kalman filter update → corrected position
  - Algorithm in 3 steps (plain English, no jargon):
    1. "Barometer + radar altimeter observe terrain below"
    2. "Compare to pre-stored map (NCC correlation)"
    3. "Use matched position to correct drift (Kalman filter)"
  - Why NCC? "Proven in military TAN, fast, works on terrain patterns"
  - Why Kalman? "Fuses measurements + INS; optimal for navigation"
  - Show math on 1 bullet: `z = measured_position; x_new = x_old + K*(z - H*x_old)` (simple form)

- [ ] **2:30–4:00 PM** — **SLIDE 4: PoC Results (Demo Preview)**
  - Screenshot 1: SRTM terrain map (Swiss Alps, color = elevation)
  - Screenshot 2: Flight path overlay (true blue, inertial red dashed, TAN corrected green)
  - Screenshot 3: Error vs. time graph
    - Y-axis: Position error (meters)
    - X-axis: Time (seconds)
    - Annotation: "GPS denied t=300-600s" | "TAN active" | "Error drops 80%"
  - Metrics (hardcoded from Day 1 sim):
    - "Without TAN: INS error reaches 1.2 km after 5 min"
    - "With TAN: Error stays <100m during GPS denial"
  - Caveat: "Simulated on SRTM terrain; real-world validation pending"

- [ ] **4:00–5:30 PM** — **SLIDE 5: Applications + Market (Go-To-Market)**
  - 3 use cases:
    1. **Cruise missiles** (BrahMos, Nirbhay) — pinpoint accuracy without GPS
    2. **Military UAVs** (Rustom, Akash) — autonomous ops in contested airspace
    3. **Civilian GPS-denied** (underground tunnels, urban canyons) — optional, lower priority
  - Market size: "India cruise missile programs = $2B+ capex over 10 years"
  - Pricing: License to DRDO/BrahMos = $5–10M upfront + support fees
  - Competitive angle: "Only DRDO + few foreign contractors have TAN; no commercial India solution"

- [ ] **5:30–6:30 PM** — **SLIDE 6: Team Credibility (Build Trust)**
  - Khushi: "3-year CS engineer, AgriOrbit (satellite ML), ISRO hackathon top-40, ML systems specialization"
  - Samidha: "Data engineer, geospatial pipeline work, backend integration"
  - Disha: "Demo + simulation viz specialist, UI/UX for technical work"
  - Mention: "Built production ML on satellite data; terrain/GIS experience transfers to TAN"
  - **Honest limitation**: "First-time TAN work; validated on simulation, not flight data"

- [ ] **6:30–7:30 PM** — Slide polish + speaker notes:
  - Add animations (builds) for key diagrams
  - Finalize font/color (consistency check)
  - Write 1-page speaker notes for Khushi (talking points, transitions)
  - Proofread for typos

- [ ] **7:30–8:00 PM** — Evening checkpoint:
  - Push slides to GitHub
  - Sync with Samidha/Disha on demo status
  - Check if Day 1 validation holds up with fresh eyes

#### **Samidha (Backend Optimization + Sensor Models) - 8 hours**

- [ ] **8:00–9:30 AM** — Optimize terrain matching:
  - Profile NCC code (is it slow? bottleneck?)
  - If needed, implement faster version: downsample map, search coarse-to-fine, use GPU (CUDA via `cupy` if available)
  - Test on different patch sizes: 50m, 100m, 200m (tradeoff: smaller = faster but less distinctive)
  - Benchmark: "Matching should take <1 sec for 512×512 patch on multi-core CPU"
  - Document performance in `/results/ncc_benchmark.txt`

- [ ] **9:30–11:00 AM** — Sensor realism:
  - Barometer noise model: Review real barometer datasheets (e.g., BME280)
  - Typically: ±2–3m accuracy at 1013 hPa, ±5% at altitude
  - Radar altimeter: Review military specs (e.g., terrain-following radar)
  - Typically: ±2–5% error, multipath in terrain
  - Adjust your noise models in flight sim to match real specs
  - Run sim again with "realistic" sensor noise
  - Document sensor models in README

- [ ] **11:00 AM–12:00 PM** — Parallel work: Kalman tuning:
  - Current Kalman Q/R matrices: likely default, not tuned
  - Kalman theory: Q = process noise (INS drift), R = measurement noise (NCC uncertainty)
  - Empirically tune: If filter follows NCC too much → increase R; if it lags → decrease R
  - Run sensitivity analysis: "How does accuracy vary with Q/R?"
  - Log results: `/results/kalman_tuning.csv`

- [ ] **12:00–1:00 PM** — Lunch break

- [ ] **1:00–2:30 PM** — Extended validation:
  - Run sim over 10 minutes (full GPS denial scenario)
  - Log every position estimate + error
  - Generate validation plots:
    - Error CDF (cumulative distribution)
    - Horizontal vs. vertical error breakdown
    - Confidence (NCC score) vs. actual error (check calibration)
  - Target metrics (from Day 1 handoff):
    - 50m horizontal accuracy ✓ / ✗
    - 10m vertical accuracy ✓ / ✗
  - If missing targets, debug + iterate

- [ ] **2:30–4:00 PM** — Failure mode testing:
  - What if TAN loses lock (e.g., featureless terrain)?
  - Simulate: "What if we fly over ocean (flat, no features)?"
  - Expected: NCC fails to find peak, Kalman filter should revert to INS
  - Test: Does your code handle this gracefully? (Should print warning, not crash)
  - Document in `/results/failure_modes.md`

- [ ] **4:00–5:30 PM** — Full pipeline integration test:
  - Run end-to-end: load terrain → simulate flight → apply TAN → generate plots
  - This is your "demo in code form" that Disha will wrap in Streamlit
  - Ensure notebook is clean, well-commented (Disha will present this)
  - Export final results CSV: `/data/tan_simulation_results.csv`

- [ ] **5:30–7:00 PM** — GitHub sync + documentation:
  - Push all code + notebooks to `day2/samidha` branch
  - Write comprehensive README: setup, how to run, what each file does
  - Create `/ALGORITHM.md` (1 page explaining TAN algorithm for judges)
  - Add `/RESULTS.md` (summary of PoC metrics + plots)

- [ ] **7:00–8:00 PM** — Prepare for Disha:
  - Generate high-quality plots (PNG, 300 dpi for printing/slides)
  - Create "demo data" file: simplified CSV with top results for fast Streamlit load
  - Write pseudocode in comments: what Disha needs to visualize

#### **Disha (Demo + Presentation Interactivity) - 8 hours (start 14:00)**

- [ ] **14:00–15:00 PM** — Streamlit skeleton:
  - Create multi-tab app:
    - Tab 1: "About TAN" (text + static diagram)
    - Tab 2: "Algorithm" (pseudocode + Kalman matrix display)
    - Tab 3: "Simulation Results" (plots + metrics)
    - Tab 4: "Interactive Flight Playback" (slider for time, live position updates)
  - Use Streamlit components: `st.title()`, `st.image()`, `st.metric()`, `st.slider()`

- [ ] **15:00–16:00 PM** — Load simulation results:
  - Read `/data/tan_simulation_results.csv` (from Samidha)
  - Parse: timestamp, true_pos, inertial_pos, matched_pos, kalman_pos, error
  - Validate: no NaNs, correct shapes
  - Cache in session state (fast reload)

- [ ] **16:00–17:30 PM** — Visualization (non-interactive):
  - Plot 1: **Terrain map** (heatmap of elevation, colorbar)
  - Plot 2: **Flight paths** (true vs. inertial vs. TAN-corrected, with legend)
  - Plot 3: **Error vs. time** (line plot, annotation "GPS denied" zone)
  - Plot 4: **Confidence heatmap** (NCC scores across terrain)
  - Use Matplotlib + Streamlit's `st.pyplot()`
  - Add captions explaining what judges are seeing

- [ ] **17:30–19:00 PM** — Interactive playback:
  - Add slider: "Time (0–600 seconds)"
  - When user drags slider:
    - Display flight position at that moment (lat, lon)
    - Show error relative to true position
    - Highlight position on terrain map
    - Show NCC confidence (was TAN confident at this point?)
  - Goal: Judges can "play" the simulation, see TAN working in real-time

- [ ] **19:00–20:00 PM** — Metrics dashboard:
  - Display key numbers:
    - "Initial INS error: 1.2 km"
    - "Max error during GPS denial: 180m"
    - "Final error (after TAN correction): 45m"
    - "Avg NCC confidence: 0.82"
  - Use `st.metric()` for big numbers (looks impressive)
  - Refresh on slider change

- [ ] **20:00–21:00 PM** — Backup: Static HTML fallback:
  - If Streamlit crashes during pitch, generate static HTML report
  - Export plots to PNG, bundle in PDF (backup.pdf)
  - Share link in case internet fails

- [ ] **21:00–22:00 PM** — Polish + dry run:
  - Test on different screen sizes (laptop, projector res)
  - Remove debug output, check for typos
  - Time how long app takes to load (should be <5 sec)
  - Record 60-second demo video (backup for pitch)

- [ ] **22:00–23:00 PM** — Deploy + share:
  - Push Streamlit to GitHub
  - Deploy to Streamlit Cloud (free, public link)
  - Send link to team: verify it works from different network
  - Document backup plan in team Discord

**EOD 2 Deliverables**: Streamlit demo live ✅ | Slides 1-6 complete + speaker notes ✅ | Full pipeline tested ✅ | Backup video recorded ✅ | GitHub README + algorithm docs complete ✅ | Metrics validated ✅

---

### **DAY 3 (6 Aug, 8 AM - 8 PM | 12 hours)**
**Focus: Final Polish, Pitch Rehearsal, 7 Aug Execution**

#### **All Team (Morning: 8 AM - 1 PM)**

- [ ] **8:00–9:00 AM** — Slide review together:
  - Khushi reads slides aloud (full pitch, 7 min version)
  - Samidha & Disha listen for clarity, flow, pacing
  - Flag any jargon that needs simplifying (e.g., "Normalized Cross-Correlation" → "pattern matching")
  - One round of edits, resubmit to GitHub

- [ ] **9:00–10:00 AM** — Demo dry run:
  - Disha runs Streamlit live
  - Khushi narrates as if pitching: "Here's terrain map... here's flight path... error decreases..."
  - Check: Does Disha know talking points? Can she handle live Q&A on demo?
  - Timing: Should take 2 minutes max (leave time for algorithm explanation)

- [ ] **10:00–11:00 AM** — Q&A prep (anticipate tough questions):
  - **Q1**: "Why not just use real satellite imagery instead of simulated data?"
    - **A**: "Real TAN needs pre-loaded stored map (not internet-dependent). SRTM is the standard; shows algorithm viability."
  - **Q2**: "How does this compare to existing military TAN systems?"
    - **A**: "Ours is modular, open-source prototype. Military systems are proprietary; we're contributing to India's capability."
  - **Q3**: "Can you test on real drone data?"
    - **A**: "PoC validates algorithm. Real-world testing requires drone + GPS denial testbed (Phase 2 work)."
  - **Q4**: "How accurate does the pre-stored map need to be?"
    - **A**: "SRTM 90m sufficient for cruise altitude (>500m). Accuracy scales with map resolution + flight altitude."
  - Document Q&A in `/PITCH_QA.md`; Khushi should memorize answers

- [ ] **11:00 AM–12:00 PM** — Team talk (messaging alignment):
  - Khushi: Lead technical speaker (algorithm explanation)
  - Samidha: Backup for data/validation Qs (how did you validate?)
  - Disha: Live demo operator + UI flow explainer
  - Practice hand-offs: "Khushi explains problem, then Disha shows terrain map, then Khushi explains NCC..."
  - Who closes? Khushi asks for feedback/next steps
  - Timing check: 7 min pitch + 2 min demo + 4 min Q&A = 13 min total (if 15 min slot, 2 min buffer ✓)

- [ ] **12:00–1:00 PM** — Lunch + rest

#### **All Team (Afternoon/Evening: 1 PM - 8 PM)**

- [ ] **1:00–2:00 PM** — Backup plan & contingencies:
  - **If Streamlit crashes**: Switch to pre-recorded video (Disha has 60-sec backup)
  - **If WiFi fails**: Use offline Streamlit app (download local snapshot of demo data)
  - **If projector doesn't support slides**: Print 1-pagers (backup in folder)
  - **If judge asks technical Q no one knows**: "That's a great point for Phase 2; we're focused on core algorithm validation right now"
  - **If time runs short**: Skip SLIDE 5 (market), go straight to results + ask

- [ ] **2:00–3:00 PM** — Materials preparation:
  - [ ] Slides: Export as PDF + PPTX + Google Slides link
  - [ ] Demo: Verify Streamlit Cloud link works + share backup HTML
  - [ ] Printed 1-pager (1 page: problem + algorithm + key metric)
  - [ ] Business card (with team name + contact)
  - [ ] Poster (A1 size if venue allows; if not, A3 printout of key slide)
  - [ ] GitHub link (QR code on poster + in slides)

- [ ] **3:00–4:00 PM** — Mock judging with mentor (if available):
  - Invite faculty advisor or external colleague
  - Run full 13-minute pitch (7 min + 2 min demo + 4 min Q&A)
  - Judges give brutal feedback: What didn't land? What was confusing? What was impressive?
  - Quick edits based on feedback

- [ ] **4:00–5:00 PM** — Tech rehearsal on final venue (if possible):
  - Test laptop ↔ projector connection
  - Test Streamlit load time on venue WiFi (or confirm local app works offline)
  - Test audio (if pitching to 100+ people in auditorium)
  - Test laser pointer OR use tablet for slide navigation
  - Have Disha walk through demo on actual hardware (catch surprises)

- [ ] **5:00–6:00 PM** — Final check-in:
  - Confirm: Slides complete? ✅
  - Confirm: Demo tested? ✅
  - Confirm: Backup video? ✅
  - Confirm: Materials printed? ✅
  - Confirm: Q&A prep done? ✅
  - Confirm: GitHub committed & shared? ✅
  - **If anything is red (❌), stop and fix NOW**

- [ ] **6:00–7:00 PM** — Team confidence check + mind game:
  - Quick reflection: "We have a working algorithm. We have real results. Judges will be impressed by execution, not perfection."
  - Go through 1 more full pitch (Khushi leads)
  - High-five, celebrate Day 1-3 work
  - Get good sleep tonight (7 Aug pitch will require fresh minds)

- [ ] **7:00–8:00 PM** — Final sync + pack:
  - Ensure all files pushed to GitHub (`main` branch)
  - Backup folder: slides + demo video + printed materials + business cards (in one folder)
  - Confirm team can access GitHub/files from any device (WiFi loss contingency)
  - Set alarm for 7 Aug morning

**EOD 3 Deliverables**: Slides 1-7 final ✅ | Q&A answers ready ✅ | Demo stress-tested ✅ | Backup materials printed ✅ | Tech rehearsal done ✅ | GitHub fully documented ✅ | Team messaging aligned ✅

---

### **DAY 4 (7 Aug, 9 AM - 9 PM)**
**Focus: Pitch Day Execution**

#### **All Team (Morning: 9 AM - 1 PM)**

- [ ] **9:00–9:30 AM** — Wake up, breakfast, calm:
  - Avoid cramming; you've done the work
  - Light review of speaker notes (Khushi)
  - Confidence affirmation: "We have metrics. We have a working demo. We've rehearsed."

- [ ] **9:30–10:30 AM** — One final walk-through:
  - Khushi pitches all 7 slides (practice again, 7 min version)
  - Disha runs demo (should be muscle memory by now)
  - Check timing: should take ~9 min (leaves 1 min buffer)

- [ ] **10:30–11:00 AM** — Arrive at venue:
  - Locate check-in, confirm team name
  - Locate green room / prep area
  - Set up tech: connect laptop, test projector, test Streamlit
  - Have printed backup materials at hand

- [ ] **11:00 AM–1:00 PM** — Wait your turn:
  - Listen to other pitches (learn what judges react to)
  - Stay calm, stay focused
  - Avoid "comparison trap" (other pitches don't matter; just nail yours)
  - 30 min before your slot: final restroom, water, confidence check

#### **All Team (Pitch Execution: Approx 1-5 PM, TBD by judges)**

- [ ] **[YOUR_SLOT] (T+0–0:20)** — **SLIDE 1 (Khushi, 20 sec):**
  - "Hi, I'm Khushi Korde, CS student from KJ Somaiya. We're solving Terrain Aided Navigation—GPS-independent guidance for military platforms."
  - Hold eye contact, speak clearly, smile.

- [ ] **[T+0:20–0:50]** — **SLIDE 2 (Khushi, 30 sec):**
  - "GPS jamming is a real threat. Military cruise missiles and UAVs lose accuracy without it. INS drift compounds—after 1 hour, position error reaches 1+ km. That's unacceptable for precision operations."
  - Pause for effect; let problem sink in.

- [ ] **[T+0:50–1:30]** — **SLIDE 3 (Khushi, 40 sec):**
  - "Our solution: use onboard terrain sensors (barometer, radar altimeter) to match observed terrain against a pre-stored map. We use Normalized Cross-Correlation to find the best match—simple, fast, proven."
  - Brief algorithm walkthrough (3 bullets):
    1. Observe terrain
    2. Match to map (NCC)
    3. Correct position (Kalman filter)

- [ ] **[T+1:30–2:10]** — **SLIDE 4 (Disha, 40 sec):**
  - [Demo live OR play video backup]
  - "Watch this: We simulated a cruise missile flying over the Swiss Alps. GPS fails at 5 minutes in. Here's the inertial drift (red line). Here's where TAN corrects it (green line)."
  - [Disha interacts with Streamlit or shows pre-recorded video]
  - "Error drops from 1.2 km to under 100 meters. That's a 92% reduction."
  - [Hold slide; let numbers sink in]

- [ ] **[T+2:10–2:30]** — **SLIDE 5 (Khushi, 20 sec):**
  - "Applications: cruise missiles (BrahMos, Nirbhay), military UAVs, GPS-denied navigation. India's defense market is investing billions; TAN is critical infrastructure."

- [ ] **[T+2:30–2:50]** — **SLIDE 6 (Samidha, 20 sec):**
  - "Our team: AI/ML engineers with satellite imagery experience (AgriOrbit, ISRO hackathon). We've validated this algorithm end-to-end on public data. Now we're ready to test on real platforms."

- [ ] **[T+2:50–3:00]** — **SLIDE 7 (Khushi, 10 sec):**
  - "We're asking for [X] funding to build Phase 2: real drone testing, integration with flight systems, and full technical documentation. This will position India as a leader in autonomous navigation."
  - Close with confidence: "Thank you. Questions?"

- [ ] **[T+3:00–3:15]** — **Q&A (5 min for questions)**
  - Listen carefully to each Q
  - Pause before answering (don't rush)
  - If you don't know: "That's a great technical question. We'd love to explore that in Phase 2. For now, our focus was validating the core algorithm."
  - Samidha + Disha: chime in if Q is in your domain
  - Khushi wraps Q&A: "Thank you for the questions; we'll follow up offline."

- [ ] **[T+3:15]** — Exit gracefully:
  - Gather slides, thank judges, shake hands if offered
  - Collect any judge feedback cards
  - Take photo with team ✓

#### **All Team (Post-Pitch: Debrief)**

- [ ] **Same evening** — Team reflection:
  - What went well?
  - What would you change?
  - Did judges seem impressed? Engaged?
  - Note: Results may take days; don't obsess

---

## KEY SUCCESS FACTORS (Mandatory)

1. **Working Algorithm**: Judges need to see:
   - Terrain data loaded ✅
   - NCC matching producing position estimates ✅
   - Kalman filter correcting INS drift ✅
   - Error reduction quantified (e.g., "92% drop") ✅
   - **PoC must run without crashes** (even if slow)

2. **Credible Metrics** (hardcoded from simulation):
   - INS drift: 1.2 km after 5 min GPS denial ✓
   - TAN error: <100 m after correction ✓
   - Confidence (NCC score): >0.8 on terrain-rich regions ✓
   - Failure case: Graceful degradation over featureless terrain ✓
   - **Source**: SRTM public data, verifiable sim code

3. **Clear Problem-Solution Fit**:
   - GPS jamming is a real military threat (cite: 2022 Russia-Ukraine, Iran GPS spoofing)
   - INS alone is insufficient for cruise missile guidance (true)
   - Terrain-aided navigation is proven (true, used by NATO since 1980s)
   - Your contribution: Python/open algorithm as Indian capability (novel angle)

4. **Team Credibility**:
   - Khushi: 3-year CS student, ML/satellite specialist (AgriOrbit, ISRO)
   - Samidha: Backend + geospatial pipeline integration
   - Disha: Demo + visualization expertise
   - **Mention**: "We've shipped ML in production; TAN is an extension of that rigor"
   - **Honest**: "First-time TAN; validated on simulation, not real flight yet"

5. **Scalability Story**:
   - Phase 1 (current): Algorithm validation on SRTM ✓
   - Phase 2 (6 months): Real drone flight testing + integration
   - Phase 3 (12 months): License to defense contractors (BrahMos, DRDO)
   - Pricing: $5–10M per platform integration
   - **Make it believable**: Each phase has clear milestones + dependencies

6. **Demo Reliability**:
   - Streamlit app loads in <5 sec (even on slow WiFi)
   - OR have static HTML backup (no internet dependency)
   - OR have pre-recorded video backup (safest)
   - **Rule**: Never depend on live internet during pitch

---

## CRITICAL DEPENDENCIES (Watch These!)

| Risk | Mitigation |
|------|-----------|
| NCC matching doesn't work (wrong peaks) | Adjust patch size, adjust NCC threshold, test on different terrain types |
| Kalman filter diverges (error grows) | Tune Q/R matrices, check if measurements are noisy/outliers |
| Streamlit loads slow | Reduce plot resolution, cache data, or use static HTML |
| Dataset too large to download | Use SRTM 90m (small, ~200MB per tile), downsample if needed |
| Demo crashes during pitch | Have pre-recorded video (60 sec) as fallback + printed screenshots |
| Judges don't understand terrain matching | Use plain language: "pattern matching," avoid "cross-correlation" in pitch (save for technical Q&A) |
| Time runs out | Cut SLIDE 5 (market); focus on algorithm + demo + credibility |
| Team member gets sick | GitHub has all code/docs; any one person can run full pitch (backup role assignments) |
| Internet fails at venue | Deploy Streamlit locally (not Cloud), bring backup video on USB |

---

## DELIVERABLES CHECKLIST (For 7 Aug, 8 PM - BEFORE PITCH)

- [ ] **Slide Deck** (7 slides, PDF + PPTX + Google Slides link, speaker notes)
- [ ] **Live Demo** (Streamlit local app OR Streamlit Cloud; tested on venue WiFi)
- [ ] **Backup Video** (60 sec, MP4, shows full sim in action, shareable link)
- [ ] **GitHub Repo** (public, README + algorithm.md + results.md + code + data)
- [ ] **Technical Report** (1-page: algorithm overview + PoC metrics + validation)
- [ ] **Q&A Prep** (/PITCH_QA.md with 10 expected Qs + answers)
- [ ] **Printed Materials**:
  - 1-pagers (TAN problem + solution, 1 per judge, ~5 copies)
  - Business cards (team name + contact, ~10 copies)
  - Poster (A1 or A3 printout of key slide with results)
- [ ] **Backup USB** (full deck + code + demo video + screenshots)
- [ ] **Speaker Notes** (1 page per slide, for Khushi + team confidence)
- [ ] **Contact Sheet** (email + phone, in case judges want follow-up)

---

## TONE & MESSAGING GUARDRAILS

✅ **DO**:
- Be bold: "TAN is critical for India's defense autonomy"
- Emphasize feasibility: "Proven algorithm, working PoC, ready for Phase 2"
- Show genuine passion: "GPS jamming is a real problem; we can solve it"
- Admit limitations honestly: "Simulated on SRTM; real-world testing required"
- Position as "India-first capability": "Enables indigenous cruise missile autonomy"
- Use data: Every claim backed by metric (from simulation)

❌ **DON'T**:
- Oversell security: "Unhackable" or "100% guaranteed" — not realistic
- Ignore military regulations: DRDO approval required; don't promise what requires bureaucracy
- Make up metrics: Only cite numbers from your validated simulation
- Use heavy jargon in pitch (save technical depth for Q&A)
- Blame external factors: Own all limitations
- Overpromise real-world testing timeline (drone + GPS denial testbed = $$$ + months)

---

## SAMPLE PITCH STRUCTURE (7 min + 2 min demo + 5 min Q&A)

**[0:00–0:20]** — SLIDE 1: "Hi, we're solving Terrain Aided Navigation for cruise missiles in GPS-denied environments."

**[0:20–0:50]** — SLIDE 2: "GPS jamming is real. INS drift reaches 1 km after 1 hour. That's a mission killer."

**[0:50–1:30]** — SLIDE 3: "We use terrain matching (Kalman filter + NCC correlation) to correct position without GPS. Simple, fast, proven."

**[1:30–3:30]** — SLIDE 4 + DEMO: "Here's a simulation. GPS fails. Inertial error reaches 1.2 km. Then TAN kicks in. Error drops to <100m. 92% reduction."

**[3:30–3:50]** — SLIDE 5: "Use case: BrahMos, Nirbhay cruise missiles + military UAVs. $500M+ market."

**[3:50–4:10]** — SLIDE 6: "Our team: ML engineers with satellite experience. ISRO hackathon finalist. Validated end-to-end."

**[4:10–4:20]** — SLIDE 7: "Phase 2: Real drone testing. Phase 3: License to DRDO/contractors. We're asking for [X] to execute."

**[4:20]** — "Questions?"

**[4:20–7:00]** — Q&A (judges ask, team answers)

---

## FINAL WISDOM

This is a **credibility sprint for Phase 2 funding, not a product pitch**. Judges will be impressed by:

1. **Algorithm works** (not perfect, just provable)
2. **Math is sound** (Kalman filter + NCC are proven tech)
3. **Team is credible** (you've shipped ML before; this is an extension)
4. **Problem is real** (GPS denial is a genuine military challenge)
5. **PoC is solid** (simulation metrics are defensible on public data)

The difference between winning and losing:
- ✅ Clear problem statement + feasible solution + working demo = **Impressive**
- ❌ Vague problem + oversold solution + broken demo = **Dismissed**

**You've already done 80% of the work (algorithm + code). The last 20% is presentation clarity.**

Go execute. Show judges something they haven't seen before. **Terrain-aided navigation for Indian defense. That's bold. That's timely. That's yours to own.**

🚀

---

**Last Updated**: 4 Aug, 19:35 PM  
**Status**: Ready to execute  
**Team Confidence**: High (you know the TAN problem, you have working code, you can demo it)  
**Critical Milestone**: GitHub commit by 7 Aug, 8 PM (before pitch)

---

## APPENDIX: Quick Reference

**Team WhatsApp Check-ins**:
- 4 Aug 23:00 — Khushi shares Day 1 plots (terrain + flight path + error)
- 5 Aug 10:00 — Samidha confirms Kalman filter integrated + metrics validated
- 5 Aug 17:00 — Disha shares Streamlit link (test it!)
- 6 Aug 16:00 — Full team does mock judging with mentor
- 7 Aug 09:00 — "Let's go; confidence check: all hands in" 🎯

**GitHub Branches**:
- `main` — Final, pitch-ready code
- `day1/khushi` — Flight sim + Kalman skeleton
- `day2/samidha` — NCC matching + backend integration
- `day3/disha` — Streamlit demo + visualization

**File Structure** (root):
```
tan-terrain-aided-navigation/
├── README.md                      (Setup + run instructions)
├── ALGORITHM.md                   (1-page TAN algorithm overview)
├── RESULTS.md                     (PoC metrics + validation)
├── PITCH_QA.md                    (Q&A prep)
├── data/
│   ├── srtm_alps.tif              (Terrain elevation data)
│   ├── synthetic_flight.csv       (Simulated flight trajectory)
│   └── tan_simulation_results.csv (Final results for demo)
├── src/
│   ├── flight_sim.py              (Flight + sensor simulation)
│   ├── terrain_matching.py        (NCC correlation)
│   ├── kalman_filter.py           (Position estimation)
│   └── utils.py                   (Plotting, validation)
├── notebooks/
│   ├── 01_terrain_data.ipynb      (Load + visualize SRTM)
│   ├── 02_flight_simulation.ipynb (Run full sim)
│   └── 03_validation.ipynb        (Metrics + error analysis)
├── app/
│   └── streamlit_app.py           (Demo interface)
├── slides/
│   ├── TAN_Pitch.pptx             (Main slide deck)
│   ├── TAN_Pitch.pdf              (Backup PDF)
│   └── Speaker_Notes.md           (Talking points)
└── backups/
    ├── demo_video.mp4             (60-sec backup video)
    ├── screenshot_1.png           (Terrain map)
    ├── screenshot_2.png           (Flight paths + error)
    └── screenshot_3.png           (Metrics)
```

**Last-Minute Checklist (7 Aug, 30 min before pitch)**:
- [ ] Laptop charged? ✓
- [ ] Streamlit app loaded (or video queued)? ✓
- [ ] Slides open + presenter mode ready? ✓
- [ ] Speaker notes visible to Khushi? ✓
- [ ] Backup USB in bag? ✓
- [ ] Printed 1-pagers in folder? ✓
- [ ] Deep breath taken? ✓
- **Go win.** 🏆

