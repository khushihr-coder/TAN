# Terrain-Aided Navigation (TAN) Algorithm

The Terrain-Aided Navigation (TAN) system corrects Inertial Navigation System (INS) drift by comparing real-time terrain sensor readings against a pre-loaded digital elevation map. This allows for precise navigation in GPS-denied environments.

## 1. Terrain Loading
The system uses the Shuttle Radar Topography Mission (SRTM) dataset as its reference map. The `data_loader.py` module loads the SRTM GeoTIFF or a synthetic backup into a normalized numpy array, representing elevation points across the operating area. The elevation is mapped to a 0-255 scale to facilitate image processing techniques.

## 2. Flight Simulation
The `flight_sim.py` module simulates a constant-velocity cruise trajectory. The Inertial Navigation System (INS) is modeled with a continuous random walk drift of 0.5 m/s. Over time, this drift accumulates, causing the estimated position to diverge significantly from the true position.

## 3. Observed Patch
As the aircraft flies, its sensors (barometric altimeter and radar altimeter) continuously measure the terrain below. The barometer measures the aircraft's altitude relative to mean sea level (MSL), and the radar altimeter measures altitude above ground level (AGL). By subtracting AGL from MSL, we derive the ground elevation. A sequence of these measurements is assembled into a 100x100 spatial "patch." This patch represents the observed terrain signature beneath the aircraft.

## 4. Normalized Cross Correlation (NCC)
The core of the TAN algorithm is pattern matching. We compare the observed terrain patch against the pre-loaded SRTM map using Normalized Cross-Correlation (NCC). The `compute_ncc()` function efficiently slides the patch across the map (accelerated via integral images) to find locations where the terrain shapes match. The peak NCC score yields a set of candidate (lat, lon) coordinates representing the most probable aircraft positions.

## 5. Kalman Filter
To fuse the INS prediction with the NCC measurement, we use a 2D position and velocity Kalman Filter (`kalman_filter.py`). 
- **Predict Step**: Advances the state using the INS constant-velocity model.
- **Update Step**: When an NCC peak is found with high confidence (>0.7), the filter uses this coordinate to correct the drift, adjusting both position and velocity estimates based on tuned process (Q) and measurement (R) covariance matrices.

## 6. Integration Flow
The full pipeline operates iteratively:
1. Advance time step, INS predicts new position.
2. Read sensor data to form an observed patch.
3. Match patch to map using NCC.
4. If a strong match is found, apply Kalman update to correct the INS estimate.
5. Repeat.

This continuous cycle dramatically reduces position error, shrinking a 1+ km INS drift down to less than 100 meters.
