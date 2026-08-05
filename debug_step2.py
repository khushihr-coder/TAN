import pandas as pd

try:
    df_flight = pd.read_csv('data/synthetic_flight.csv')
    df_tan = pd.read_csv('data/tan_results.csv')
    
    print(f"{'Time':>5} | {'True Pos (Lat, Lon)':>22} | {'INS Pos (Lat, Lon)':>22} | {'NCC Pos (Lat, Lon)':>22} | {'Kalman Pos (Lat, Lon)':>22} | {'Horiz Err (m)':>15} | {'NCC Score':>9}")
    print("-" * 135)
    
    LAT_M = 111_111.0
    
    for i in range(10, 50, 10): # Look at a few timestamps where NCC might have been used
        row_flight = df_flight[df_flight['timestamp'] == float(i)].iloc[0]
        row_tan = df_tan[df_tan['timestamp'] == float(i)].iloc[0]
        
        LON_M = 111_111.0 * __import__('numpy').cos(__import__('numpy').radians(row_flight['true_lat']))
        
        # Calculate INS pos
        ins_lat = row_flight['true_lat'] + row_flight['ins_error_lat'] / LAT_M
        ins_lon = row_flight['true_lon'] + row_flight['ins_error_lon'] / LON_M
        
        # NCC pos
        if row_tan['ncc_used']:
            ncc_lat, ncc_lon = "MATCHED", "MATCHED" # Actually we don't have NCC matched lat/lon saved explicitly in tan_results, wait. We have kf_lat/kf_lon which got updated.
            ncc_score = f"{row_tan['ncc_score']:.4f}"
        else:
            ncc_lat, ncc_lon = "NONE", "NONE"
            ncc_score = "N/A"
            
        print(f"{i:>5} | {row_flight['true_lat']:.6f}, {row_flight['true_lon']:.6f} | {ins_lat:.6f}, {ins_lon:.6f} | {ncc_lat:>10}, {ncc_lon:>10} | {row_tan['kf_lat']:.6f}, {row_tan['kf_lon']:.6f} | {row_tan['err_total_m']:15.2f} | {ncc_score:>9}")

except Exception as e:
    print(e)
