import numpy as np
import pandas as pd
import os
import matplotlib.pyplot as plt
from src.flight_sim import simulate_flight
from src.terrain_matching import compute_ncc, build_observed_patch_from_flight
from src.kalman_filter import build_default_kf

def haversine(lat1, lon1, lat2, lon2):
    r = 6371000.0
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlam = np.radians(lon2 - lon1)
    a = np.sin(dphi/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlam/2)**2
    return 2 * r * np.arcsin(np.sqrt(a))

def run_extended_validation():
    print("Running extended validation...")
    from src.data_loader import load_srtm
    
    terrain, _ = load_srtm()
    
    # We must determine lat_bounds and lon_bounds matching the SRTM data.
    # From TAN_Integration.ipynb, we know srtm_alps.tif bounds:
    # Actually load_srtm returns (array, bounds) if we read properly, but load_srtm signature:
    # def load_srtm(region='swiss_alps', local_tif=None, data_dir='../data'):
    # Let's just use the known bounds for alps
    lat_bounds = (45.71972222222222, 47.904444444444444)
    lon_bounds = (5.823611111111111, 10.601944444444445)
    
    # 10 minute GPS denied scenario
    df_flight = simulate_flight(
        terrain_map=terrain,
        lat_bounds=lat_bounds,
        lon_bounds=lon_bounds,
        flight_duration=600.0,
        altitude_agl=600.0,
        velocity_ms=100.0,
        seed=42
    )
    
    kf = build_default_kf(lat0=df_flight.iloc[0]['true_lat'], lon0=df_flight.iloc[0]['true_lon'])
    
    times = []
    horiz_errors = []
    ncc_confidences = []
    
    # Subsample to speed up (every 10s)
    for i, row in df_flight.iloc[::10].iterrows():
        if i > 0:
            kf.predict(dt=10.0)
            
        patch = build_observed_patch_from_flight(row, terrain, lat_bounds, lon_bounds, patch_size=100)
        res = compute_ncc(patch, terrain, threshold=0.7, lat_bounds=lat_bounds, lon_bounds=lon_bounds, truth_lat=row['true_lat'], truth_lon=row['true_lon'])
        
        score = 0.0
        if res["candidates"]:
            kf.update((res["candidates"][0]["lat"], res["candidates"][0]["lon"]))
            score = res["candidates"][0]["ncc_score"]
            
        kf_lat, kf_lon = kf.position
        err = haversine(row['true_lat'], row['true_lon'], kf_lat, kf_lon)
        
        print(f"t={row['timestamp']} True=({row['true_lat']:.6f}, {row['true_lon']:.6f}) KF=({kf_lat:.6f}, {kf_lon:.6f}) Err={err:.2f}m NCC_Score={score:.2f}")
        
        times.append(row['timestamp'])
        horiz_errors.append(err)
        ncc_confidences.append(score)
        
    print(f"Mean error: {np.mean(horiz_errors):.2f}m")
        
    os.makedirs("results", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    
    # Plotting
    # 1. Horizontal position error vs time
    plt.figure(figsize=(8,4))
    plt.plot(times, horiz_errors, color='green', label='TAN Error')
    plt.title('Horizontal Position Error vs Time (GPS Denied)')
    plt.xlabel('Time (s)')
    plt.ylabel('Error (m)')
    plt.grid(True)
    plt.legend()
    plt.savefig('data/ext_horizontal_error.png', dpi=300)
    plt.close()
    
    # 2. CDF of position error
    plt.figure(figsize=(8,4))
    sorted_errs = np.sort(horiz_errors)
    cdf = np.arange(1, len(sorted_errs)+1) / len(sorted_errs)
    plt.plot(sorted_errs, cdf, color='blue', label='Error CDF')
    plt.title('CDF of Position Error')
    plt.xlabel('Error (m)')
    plt.ylabel('Cumulative Probability')
    plt.grid(True)
    plt.legend()
    plt.savefig('data/ext_error_cdf.png', dpi=300)
    plt.close()
    
    # 3. NCC confidence vs actual error
    plt.figure(figsize=(8,4))
    plt.scatter(ncc_confidences, horiz_errors, color='purple', alpha=0.5)
    plt.title('NCC Confidence vs Position Error')
    plt.xlabel('NCC Confidence Score')
    plt.ylabel('Position Error (m)')
    plt.grid(True)
    plt.savefig('data/ext_ncc_vs_error.png', dpi=300)
    plt.close()
    
    # Summary stats
    mean_err = np.mean(horiz_errors)
    med_err = np.median(horiz_errors)
    p95_err = np.percentile(horiz_errors, 95)
    max_err = np.max(horiz_errors)
    min_err = np.min(horiz_errors)
    std_err = np.std(horiz_errors)
    target_achieved = "Yes" if mean_err < 100 else "No"
    
    print(f"Mean: {mean_err:.2f}m, Median: {med_err:.2f}m, 95th: {p95_err:.2f}m")
    
    # Generate RESULTS.md partial content
    with open("results/extended_metrics.txt", "w") as f:
        f.write(f"Mean error: {mean_err:.2f} m\n")
        f.write(f"Median error: {med_err:.2f} m\n")
        f.write(f"95th percentile: {p95_err:.2f} m\n")
        f.write(f"Maximum error: {max_err:.2f} m\n")
        f.write(f"Minimum error: {min_err:.2f} m\n")
        f.write(f"Standard deviation: {std_err:.2f} m\n")
        f.write(f"Target accuracy achieved (<100m): {target_achieved}\n")
        
    print("Extended validation complete.")

if __name__ == "__main__":
    run_extended_validation()
