"""
flight_sim.py
-------------
Synthetic flight simulator for Terrain-Aided Navigation (TAN) testing.

Simulates a straight-line flight at 600 m AGL, 100 m/s over a terrain map
and writes a CSV with all sensor readings + INS drift errors.

Output CSV columns
------------------
timestamp           : elapsed time in seconds
true_lat            : true latitude (decimal degrees)
true_lon            : true longitude (decimal degrees)
true_alt            : true MSL altitude (m)
barometer_alt       : barometric altimeter reading (m) — Gaussian ±2 m noise
radar_alt           : radar altimeter reading above ground (m) — Gaussian ±5% noise
ins_error_lat       : INS position error in latitude (m) — 0.5 m/s drift
ins_error_lon       : INS position error in longitude (m) — 0.5 m/s drift
"""

import numpy as np
import pandas as pd
from pathlib import Path


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

METERS_PER_DEG_LAT = 111_111.0          # 1° lat ≈ 111 km


# ---------------------------------------------------------------------------
# Main simulator
# ---------------------------------------------------------------------------

def simulate_flight(
    terrain_map: np.ndarray,
    lat_bounds: tuple,                   # (lat_min, lat_max)
    lon_bounds: tuple,                   # (lon_min, lon_max)
    flight_duration: float = 600.0,      # seconds
    altitude_agl: float = 600.0,         # m above ground level
    velocity_ms: float = 100.0,          # m/s (≈ 360 km/h)
    heading_deg: float = 90.0,           # degrees from North (east)
    dt: float = 1.0,                     # time step (s)
    baro_noise_std: float = 2.0,         # ±2 m Gaussian
    radar_noise_frac: float = 0.05,      # ±5% of true radar alt
    ins_drift_rate: float = 0.5,         # m/s accumulating error
    seed: int = 42,
    output_path: str = None,             # if given, CSV is saved here
) -> pd.DataFrame:
    """
    Run the flight simulation and return a DataFrame.

    Parameters
    ----------
    terrain_map : np.ndarray, shape (H, W)
        Elevation array (metres MSL).  Rows = latitude (S->N), cols = longitude (W->E).
    lat_bounds : (lat_min, lat_max)
        Geographic bounds of the terrain_map in decimal degrees.
    lon_bounds : (lon_min, lon_max)
        Geographic bounds of the terrain_map in decimal degrees.
    flight_duration : float
        Total simulated flight time in seconds.
    altitude_agl : float
        Constant flight altitude above ground level (m).
    velocity_ms : float
        Aircraft ground speed in m/s.
    heading_deg : float
        True heading in degrees clockwise from north.
    dt : float
        Simulation time step in seconds.
    baro_noise_std : float
        Standard deviation of barometric altimeter Gaussian noise (m).
    radar_noise_frac : float
        Fractional Gaussian noise applied to radar altimeter readings.
    ins_drift_rate : float
        INS error accumulation rate (m/s) applied independently per axis.
    seed : int
        NumPy random seed for reproducibility.
    output_path : str or None
        If provided, the DataFrame is saved to this CSV path.

    Returns
    -------
    pd.DataFrame
        Simulation results with columns described in module docstring.
    """
    rng = np.random.default_rng(seed)

    lat_min, lat_max = lat_bounds
    lon_min, lon_max = lon_bounds
    H, W = terrain_map.shape

    # Derived constants
    lat_range = lat_max - lat_min
    lon_range = lon_max - lon_min
    meters_per_deg_lon = METERS_PER_DEG_LAT * np.cos(np.radians((lat_min + lat_max) / 2.0))

    heading_rad = np.radians(heading_deg)
    v_lat_ms = velocity_ms * np.cos(heading_rad)   # m/s northward
    v_lon_ms = velocity_ms * np.sin(heading_rad)   # m/s eastward

    v_lat_deg = v_lat_ms / METERS_PER_DEG_LAT      # deg/s
    v_lon_deg = v_lon_ms / meters_per_deg_lon       # deg/s

    # Start near the western edge of the map (centred vertically)
    start_lat = (lat_min + lat_max) / 2.0
    start_lon = lon_min + 0.1 * lon_range          # 10% from western edge

    n_steps = int(flight_duration / dt)
    timestamps = np.arange(n_steps, dtype=float) * dt

    records = []

    # Cumulative INS drift (random walk seeded per axis)
    ins_err_lat = 0.0   # metres
    ins_err_lon = 0.0   # metres
    ins_walk_lat = 0.0
    ins_walk_lon = 0.0

    for i, t in enumerate(timestamps):
        # --- True position ---
        true_lat = start_lat + i * v_lat_deg * dt
        true_lon = start_lon + i * v_lon_deg * dt

        # Clamp to map bounds
        true_lat = np.clip(true_lat, lat_min, lat_max)
        true_lon = np.clip(true_lon, lon_min, lon_max)

        # --- Terrain elevation at current position ---
        row_frac = (true_lat - lat_min) / lat_range          # 0 -> 1
        col_frac = (true_lon - lon_min) / lon_range          # 0 -> 1
        row_idx = int(np.clip(row_frac * (H - 1), 0, H - 1))
        col_idx = int(np.clip(col_frac * (W - 1), 0, W - 1))
        ground_elev = float(terrain_map[row_idx, col_idx])   # metres MSL

        # --- True MSL altitude ---
        true_alt_msl = ground_elev + altitude_agl

        # --- Barometric altimeter (MSL altitude + Gaussian noise) ---
        baro_alt = true_alt_msl + rng.normal(0.0, baro_noise_std)

        # --- Radar altimeter (AGL altitude + fractional Gaussian noise) ---
        radar_agl_true = altitude_agl
        radar_alt = radar_agl_true * (1.0 + rng.normal(0.0, radar_noise_frac))
        radar_alt = max(radar_alt, 0.0)   # physical floor

        # --- INS drift (random walk that accumulates over time) ---
        # Each step adds a small Gaussian perturbation to the walk velocity
        ins_walk_lat += rng.normal(0.0, ins_drift_rate * dt)
        ins_walk_lon += rng.normal(0.0, ins_drift_rate * dt)
        ins_err_lat  += ins_walk_lat * dt
        ins_err_lon  += ins_walk_lon * dt

        records.append({
            "timestamp":     round(t, 3),
            "true_lat":      round(true_lat, 8),
            "true_lon":      round(true_lon, 8),
            "true_alt":      round(true_alt_msl, 4),
            "barometer_alt": round(baro_alt, 4),
            "radar_alt":     round(radar_alt, 4),
            "ins_error_lat": round(ins_err_lat, 6),
            "ins_error_lon": round(ins_err_lon, 6),
        })

    df = pd.DataFrame(records)

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out, index=False)
        print("[flight_sim] Saved %d rows -> %s" % (len(df), out))

    return df


# ---------------------------------------------------------------------------
# Standalone entry point (quick smoke test)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Generate a synthetic 200×200 terrain map (Gaussian hills) for testing
    H, W = 200, 200
    y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
    terrain = (
        1800 * np.exp(-(x**2 + y**2) / 0.3)
        + 1200 * np.exp(-((x - 0.4)**2 + (y + 0.3)**2) / 0.15)
        + 900  * np.exp(-((x + 0.5)**2 + (y - 0.4)**2) / 0.2)
        + 500  * np.abs(np.sin(5 * x) * np.cos(5 * y))
    )

    lat_bounds = (46.5, 47.5)    # roughly Swiss Alps latitude strip
    lon_bounds = (7.0,  8.5)

    df = simulate_flight(
        terrain_map=terrain,
        lat_bounds=lat_bounds,
        lon_bounds=lon_bounds,
        flight_duration=600.0,
        altitude_agl=600.0,
        velocity_ms=100.0,
        heading_deg=90.0,
        output_path="data/synthetic_flight.csv",
    )

    print(df.head(10).to_string(index=False))
    print(f"\nTotal steps: {len(df)}")
    print(f"INS drift at end: lat={df['ins_error_lat'].iloc[-1]:.1f} m, "
          f"lon={df['ins_error_lon'].iloc[-1]:.1f} m")
