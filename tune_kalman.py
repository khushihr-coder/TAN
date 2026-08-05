import numpy as np
import pandas as pd
import os
from src.kalman_filter import build_default_kf
from src.flight_sim import simulate_flight
from src.terrain_matching import compute_ncc, build_observed_patch_from_flight

def run_kalman_tuning():
    print("Starting Kalman tuning...")
    # 1. Setup deterministic terrain and flight
    H, W = 200, 200
    y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
    terrain = (
        1800 * np.exp(-(x**2 + y**2) / 0.3)
        + 1200 * np.exp(-((x - 0.4)**2 + (y + 0.3)**2) / 0.15)
        + 900  * np.exp(-((x + 0.5)**2 + (y - 0.4)**2) / 0.2)
        + 100 * np.random.normal(0, 1, (H, W))
    )
    
    lat_bounds = (46.5, 47.5)
    lon_bounds = (7.0, 8.5)
    
    # 2. Simulate short flight for tuning (e.g. 100 seconds)
    df_flight = simulate_flight(
        terrain_map=terrain,
        lat_bounds=lat_bounds,
        lon_bounds=lon_bounds,
        flight_duration=100.0,
        altitude_agl=600.0,
        velocity_ms=100.0,
        seed=42
    )
    
    # 3. Tuning configurations for Q (process noise) and R (measurement noise)
    LAT_DEG_PER_M = 1.0 / 111_111.0
    
    q_scale_factors = [0.1, 1.0, 10.0]  # Base Q is 1.0 m/step pos, 0.1 m/s/step vel
    r_scale_factors = [0.5, 1.0, 5.0]   # Base R is 50m
    
    results = []
    
    # Precompute NCC candidates to save time across kalman iterations
    print("Precomputing NCC matches...")
    ncc_matches = []
    for idx, row in df_flight.iterrows():
        patch = build_observed_patch_from_flight(row, terrain, lat_bounds, lon_bounds, patch_size=100, seed=42) if 'seed' in build_observed_patch_from_flight.__code__.co_varnames else build_observed_patch_from_flight(row, terrain, lat_bounds, lon_bounds, patch_size=100)
        res = compute_ncc(patch, terrain, threshold=0.7, lat_bounds=lat_bounds, lon_bounds=lon_bounds, truth_lat=row['true_lat'], truth_lon=row['true_lon'])
        if res["candidates"]:
            ncc_matches.append((res["candidates"][0]["lat"], res["candidates"][0]["lon"]))
        else:
            ncc_matches.append(None)
            
    print("Running filter with different configurations...")
    for q_scale in q_scale_factors:
        for r_scale in r_scale_factors:
            
            # Setup matrices
            q_pos = (q_scale * 1.0 * LAT_DEG_PER_M) ** 2
            q_vel = (q_scale * 0.1 * LAT_DEG_PER_M) ** 2
            Q = np.diag([q_pos, q_pos, q_vel, q_vel])
            
            r_pos = (r_scale * 50.0 * LAT_DEG_PER_M) ** 2
            R = np.diag([r_pos, r_pos])
            
            # Init KF
            kf = build_default_kf(lat0=df_flight.iloc[0]['true_lat'], lon0=df_flight.iloc[0]['true_lon'])
            kf.Q = Q
            kf.R = R
            
            errors = []
            
            for i, row in df_flight.iterrows():
                if i > 0:
                    kf.predict()
                
                match = ncc_matches[i]
                if match is not None:
                    kf.update(match)
                
                # Compute error
                true_lat, true_lon = row['true_lat'], row['true_lon']
                kf_lat, kf_lon = kf.position
                
                def haversine(lat1, lon1, lat2, lon2):
                    r = 6371000.0
                    phi1, phi2 = np.radians(lat1), np.radians(lat2)
                    dphi = np.radians(lat2 - lat1)
                    dlam = np.radians(lon2 - lon1)
                    a = np.sin(dphi/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlam/2)**2
                    return 2 * r * np.arcsin(np.sqrt(a))
                
                err = haversine(true_lat, true_lon, kf_lat, kf_lon)
                errors.append(err)
            
            avg_err = np.mean(errors)
            max_err = np.max(errors)
            
            if q_scale == 1.0 and r_scale == 1.0:
                comment = "Baseline (Q=1m, R=50m)"
            elif avg_err < 50:
                comment = "Stable, excellent convergence"
            elif max_err > 200:
                comment = "Diverges or oscillates"
            else:
                comment = "Acceptable but not optimal"
                
            results.append({
                "Q values": f"pos: {q_scale*1.0}m, vel: {q_scale*0.1}m/s",
                "R values": f"pos: {r_scale*50.0}m",
                "Average error": round(avg_err, 2),
                "Maximum error": round(max_err, 2),
                "Comments": comment
            })
            
    df_res = pd.DataFrame(results)
    os.makedirs("results", exist_ok=True)
    df_res.to_csv("results/kalman_tuning.csv", index=False)
    print("Kalman tuning complete. Results saved to results/kalman_tuning.csv")

if __name__ == "__main__":
    run_kalman_tuning()
