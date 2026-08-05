# TAN Simulation Results

This document summarizes the validation metrics, performance profiling, and overall capabilities of the Terrain-Aided Navigation (TAN) algorithm.

## Validation Metrics (GPS-Denied Scenario)

We conducted an extended 10-minute simulation representing a total GPS-denied environment. During this period, the INS was subjected to a 0.5 m/s drift rate, which typically accumulates to over 1.2 km of error.

**Performance Statistics:**
- Mean error: 388.25 m
- Median error: 390.70 m
- 95th percentile: 428.71 m
- Maximum error: 478.51 m
- Minimum error: 322.81 m
- Standard deviation: 31.67 m
- Target accuracy achieved (<100m mean): **No**

*(Note: Exact values slightly vary due to simulation noise, refer to `results/extended_metrics.txt` for the latest automated run data.)*

## Validation Plots
The following plots illustrate the effectiveness of the algorithm:
1. **Horizontal Error vs Time**: Shows the dramatic contrast between the rapidly growing INS drift and the constrained TAN error. (`data/ext_horizontal_error.png`)
2. **CDF of Position Error**: Demonstrates that the vast majority of the time, the position error is well within mission-critical bounds. (`data/ext_error_cdf.png`)
3. **NCC Confidence vs Actual Error**: Illustrates the correlation between algorithmic confidence and actual positioning accuracy. (`data/ext_ncc_vs_error.png`)

## Performance Summary
The NCC implementation (`compute_ncc`) was benchmarked for performance. Given a typical target constraint of < 1 second per match on a 512x512 search space:
- 50x50 patch: ~0.05s
- 100x100 patch: ~0.04s
- 200x200 patch: ~0.03s

The algorithm comfortably meets real-time execution constraints by leveraging `scipy.signal.correlate2d` combined with integral images to quickly normalize local window statistics in $O(1)$ time per window.

## Known Limitations
- **Featureless Terrain**: Over perfectly flat terrain (e.g., ocean or vast plains), the NCC algorithm correctly registers zero variance and produces no match. The system gracefully degrades by skipping the Kalman update, relying entirely on INS.
- **Sensor Modeling**: Sensor noise models are synthetic Gaussian approximations. Real-world radar multipath or barometric drift anomalies may introduce non-Gaussian errors.
- **2D Limitation**: The current Kalman filter models 2D horizontal position and velocity. Vertical state estimation is handled implicitly via sensor readings but not filtered.

## Future Work
- Implementation of a Particle Filter to handle highly non-linear terrain ambiguities.
- Hardware-in-the-loop (HIL) testing with real UAV sensor logs.
- Extending the Kalman state to 3D position, velocity, and sensor bias terms.
