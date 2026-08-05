import time
import tracemalloc
import numpy as np
from src.terrain_matching import compute_ncc

def generate_synthetic_data(H=512, W=512):
    rng = np.random.default_rng(42)
    y, x = np.mgrid[0:1:H * 1j, 0:1:W * 1j]
    terrain = (
        200 * np.exp(-((x - 0.5)**2 + (y - 0.5)**2) / 0.05)
        + 100 * np.sin(10 * x) * np.cos(10 * y)
        + rng.normal(0, 5, (H, W))
    )
    terrain = (terrain - terrain.min()) / (terrain.max() - terrain.min()) * 255.0
    return terrain, rng

def run_benchmark():
    print("Setting up benchmark...")
    terrain, rng = generate_synthetic_data(512, 512)
    lat_bounds = (46.5, 47.5)
    lon_bounds = (7.0, 8.5)
    truth_lat = 47.0
    truth_lon = 7.75

    patch_sizes = [50, 100, 200]
    results = []

    for size in patch_sizes:
        print(f"\nBenchmarking patch size: {size}x{size}")
        # Extract patch and add noise
        obs_patch = terrain[100:100+size, 100:100+size].copy()
        obs_patch += rng.normal(0, 3, obs_patch.shape)
        obs_patch = (obs_patch - obs_patch.min()) / (obs_patch.max() - obs_patch.min()) * 255.0

        # Warmup
        compute_ncc(obs_patch, terrain, threshold=0.7, lat_bounds=lat_bounds, lon_bounds=lon_bounds, truth_lat=truth_lat, truth_lon=truth_lon)

        tracemalloc.start()
        start_time = time.time()
        
        # Run iterations
        iterations = 5
        for _ in range(iterations):
            res = compute_ncc(obs_patch, terrain, threshold=0.7, lat_bounds=lat_bounds, lon_bounds=lon_bounds, truth_lat=truth_lat, truth_lon=truth_lon)
            
        end_time = time.time()
        current, peak_mem = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        avg_time = (end_time - start_time) / iterations
        peak_mem_mb = peak_mem / (1024 * 1024)
        
        best_score = res["candidates"][0]["ncc_score"] if res["candidates"] else 0.0
        n_evaluated = res["n_evaluated"]
        
        results.append({
            "size": size,
            "avg_time_sec": avg_time,
            "peak_mem_mb": peak_mem_mb,
            "best_score": best_score,
            "n_evaluated": n_evaluated
        })
        print(f"Avg Time: {avg_time:.4f} sec, Peak Mem: {peak_mem_mb:.2f} MB, Best Score: {best_score:.4f}, Evaluated: {n_evaluated}")

    # Write results
    import os
    os.makedirs("results", exist_ok=True)
    with open("results/ncc_benchmark.txt", "w") as f:
        f.write("# NCC Performance Benchmark\n\n")
        f.write("## Benchmark Table\n\n")
        f.write("| Patch Size | Avg Runtime (s) | Peak Mem (MB) | Best NCC Score | Windows Evaluated |\n")
        f.write("|------------|-----------------|---------------|----------------|-------------------|\n")
        for r in results:
            f.write(f"| {r['size']}x{r['size']} | {r['avg_time_sec']:.4f} | {r['peak_mem_mb']:.2f} | {r['best_score']:.4f} | {r['n_evaluated']} |\n")
        
        f.write("\n## Conclusion\n")
        f.write("The current `compute_ncc()` implementation utilizes `scipy.signal.correlate2d` combined with an integral image trick for fast local normalization. ")
        
        max_time = max(r['avg_time_sec'] for r in results)
        if max_time < 1.0:
            f.write(f"The maximum average runtime observed across tested sizes was {max_time:.4f} seconds, which is well below the 1.0 second threshold requirement. ")
            f.write("Therefore, the implementation is already sufficiently fast and does not require further optimization or rewriting. ")
        else:
            f.write(f"The maximum average runtime observed was {max_time:.4f} seconds. Further optimization may be needed to consistently stay under 1 second.")
            
        f.write("Memory usage is well bounded, and the number of evaluated windows scales with the map size rather than the patch size, making this approach highly scalable.\n")
        
    print("Benchmark complete. Results saved to results/ncc_benchmark.txt")

if __name__ == "__main__":
    run_benchmark()
