import pandas as pd
import matplotlib.pyplot as plt

# The notebook produced 'tan_results.csv'. We need to filter and rename it.
try:
    df = pd.read_csv('data/tan_results.csv')
    # Filter the required columns
    required_cols = ['timestamp', 'true_lat', 'true_lon', 'matched_lat', 'matched_lon', 'kalman_lat', 'kalman_lon', 'horizontal_error', 'ncc_score']
    
    df['kalman_lat'] = df['kf_lat']
    df['kalman_lon'] = df['kf_lon']
    df['horizontal_error'] = df['err_total_m']
    df['matched_lat'] = float('nan')
    df['matched_lon'] = float('nan')
    
    df_clean = df[['timestamp', 'true_lat', 'true_lon', 'matched_lat', 'matched_lon', 'kalman_lat', 'kalman_lon', 'horizontal_error', 'ncc_score']]
    df_clean.to_csv('data/tan_simulation_results.csv', index=False)
    print("Successfully created data/tan_simulation_results.csv")
    
    # Also generate high res plots 
    plt.figure(figsize=(10,6))
    plt.plot(df['timestamp'], df['horizontal_error'], label='Kalman Filter Error', color='green')
    plt.plot(df['timestamp'], df['ins_total_m'], label='INS Drift Error', color='red', linestyle='--')
    plt.title('Horizontal Position Error')
    plt.xlabel('Time (s)')
    plt.ylabel('Error (m)')
    plt.legend()
    plt.grid(True)
    plt.savefig('data/final_horizontal_error_300dpi.png', dpi=300)
    plt.close()
    
    print("Generated 300 dpi plot.")

except Exception as e:
    print(f"Error processing data: {e}")
