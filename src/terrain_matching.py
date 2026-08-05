"""
terrain_matching.py
-------------------
Terrain matching via Normalized Cross-Correlation (NCC).

Primary function
----------------
compute_ncc(observed_patch, terrain_map, threshold=0.7,
            lat_bounds=None, lon_bounds=None,
            truth_lat=None, truth_lon=None)
  -> dict with key 'candidates': list of top-5 peak dicts

Each candidate dict contains:
    lat          : latitude of NCC peak (decimal degrees)
    lon          : longitude of NCC peak (decimal degrees)
    ncc_score    : normalized cross-correlation score in [-1, 1]
    row_idx      : array row index of the peak
    col_idx      : array column index of the peak
    distance_from_truth : great-circle distance from truth position (m),
                          or None if truth_lat/truth_lon not provided
"""

import numpy as np
from scipy.signal import correlate2d
from scipy.ndimage import maximum_filter


# ---------------------------------------------------------------------------
# Coordinate helpers
# ---------------------------------------------------------------------------

def _array_idx_to_latlon(
    row: int, col: int,
    map_shape: tuple,
    lat_bounds: tuple,
    lon_bounds: tuple,
) -> tuple:
    """Convert (row, col) array indices to (lat, lon) decimal degrees."""
    H, W = map_shape
    lat_min, lat_max = lat_bounds
    lon_min, lon_max = lon_bounds

    lat = lat_min + (row / (H - 1)) * (lat_max - lat_min)
    lon = lon_min + (col / (W - 1)) * (lon_max - lon_min)
    return float(lat), float(lon)


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in metres between two WGS-84 points."""
    R = 6_371_000.0   # Earth radius (m)
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi  = np.radians(lat2 - lat1)
    dlam  = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


# ---------------------------------------------------------------------------
# NCC computation
# ---------------------------------------------------------------------------

def compute_ncc(
    observed_patch: np.ndarray,
    terrain_map: np.ndarray,
    threshold: float = 0.7,
    lat_bounds: tuple = None,           # (lat_min, lat_max)
    lon_bounds: tuple = None,           # (lon_min, lon_max)
    truth_lat: float = None,
    truth_lon: float = None,
    n_candidates: int = 5,
    peak_min_distance: int = 10,        # minimum pixel separation between peaks
) -> dict:
    """
    Compute the NCC between *observed_patch* and every same-size window in
    *terrain_map*, return the top-N peaks above *threshold*.

    Parameters
    ----------
    observed_patch : np.ndarray, shape (Hp, Wp)
        Terrain elevation patch observed by the aircraft sensors
        (combined barometer + radar measurement, normalized to [0, 255]).
    terrain_map : np.ndarray, shape (H, W)
        Full SRTM reference terrain (normalized to [0, 255]).
    threshold : float
        Minimum NCC score to include a candidate (default 0.7).
    lat_bounds : (lat_min, lat_max) or None
        Geographic bounds of *terrain_map*.  Required for lat/lon conversion.
    lon_bounds : (lon_min, lon_max) or None
        Geographic bounds of *terrain_map*.  Required for lat/lon conversion.
    truth_lat, truth_lon : float or None
        True aircraft position for computing distance_from_truth.
    n_candidates : int
        Maximum number of candidate peaks to return (default 5).
    peak_min_distance : int
        Minimum separation (pixels) between distinct peaks.

    Returns
    -------
    dict
        {
          'candidates': [
              {
                  'lat': float,
                  'lon': float,
                  'ncc_score': float,
                  'row_idx': int,
                  'col_idx': int,
                  'distance_from_truth': float | None,  # metres
              },
              ...  (up to n_candidates)
          ],
          'ncc_map': np.ndarray,   # full NCC correlation surface
          'n_evaluated': int,      # number of positions evaluated
          'threshold': float,
        }
    """
    observed_patch = np.asarray(observed_patch, dtype=float)
    terrain_map    = np.asarray(terrain_map,    dtype=float)

    if observed_patch.ndim != 2 or terrain_map.ndim != 2:
        raise ValueError("Both observed_patch and terrain_map must be 2-D arrays.")

    Hp, Wp = observed_patch.shape
    H,  W  = terrain_map.shape

    if Hp > H or Wp > W:
        raise ValueError(
            f"Patch ({Hp}×{Wp}) is larger than terrain map ({H}×{W})."
        )

    # ------------------------------------------------------------------
    # Zero-mean + unit-variance normalisation of the template patch
    # ------------------------------------------------------------------
    patch_mean = observed_patch.mean()
    patch_std  = observed_patch.std()
    if patch_std < 1e-9:
        raise ValueError(
            "observed_patch has near-zero variance — cannot compute NCC "
            "(flat patch with no terrain features)."
        )
    patch_norm = (observed_patch - patch_mean) / patch_std   # zero-mean, unit-std

    # ------------------------------------------------------------------
    # Sliding-window NCC via scipy.signal.correlate2d
    #
    # For each candidate position (r, c) the NCC score is:
    #
    #   NCC(r,c) = corr(patch_norm, window_norm) / (Hp*Wp)
    #
    # where window_norm is the zero-mean, unit-std version of the local
    # terrain window.  We compute this efficiently by:
    #   1. Correlating the normalised patch against the raw map.
    #   2. Correcting for local map statistics using integral-image tricks.
    # ------------------------------------------------------------------

    # Full cross-correlation (no mean/std correction yet)
    cross_corr = correlate2d(terrain_map, patch_norm, mode="valid")   # shape: (H-Hp+1, W-Wp+1)

    Oh, Ow = cross_corr.shape   # output map size

    # Integral images for fast local mean & variance of terrain_map windows
    map_sq = terrain_map ** 2
    ii_map    = _integral_image(terrain_map)
    ii_map_sq = _integral_image(map_sq)
    n_pix = Hp * Wp

    # Extract local sum and sum-of-squares for every valid window position
    local_sum    = _integral_query(ii_map,    Hp, Wp, Oh, Ow)
    local_sum_sq = _integral_query(ii_map_sq, Hp, Wp, Oh, Ow)

    local_mean = local_sum / n_pix
    local_var  = local_sum_sq / n_pix - local_mean ** 2
    local_std  = np.sqrt(np.maximum(local_var, 1e-12))

    # Normalised correlation coefficient ∈ [-1, 1]
    ncc_map = (cross_corr - local_mean * patch_norm.sum()) / (n_pix * local_std)
    ncc_map = np.clip(ncc_map, -1.0, 1.0)

    n_evaluated = int(Oh * Ow)

    # ------------------------------------------------------------------
    # Peak detection: local maxima separated by ≥ peak_min_distance pixels
    # ------------------------------------------------------------------
    neighborhood = 2 * peak_min_distance + 1
    local_max = maximum_filter(ncc_map, size=neighborhood)
    peak_mask  = (ncc_map == local_max) & (ncc_map >= threshold)

    peak_rows, peak_cols = np.where(peak_mask)
    peak_scores = ncc_map[peak_rows, peak_cols]

    # Sort by descending NCC score, take top-N
    order = np.argsort(peak_scores)[::-1][:n_candidates]
    peak_rows   = peak_rows[order]
    peak_cols   = peak_cols[order]
    peak_scores = peak_scores[order]

    # ------------------------------------------------------------------
    # Build candidate list
    # ------------------------------------------------------------------
    candidates = []
    for r, c, score in zip(peak_rows, peak_cols, peak_scores):
        # The NCC map row r corresponds to the top-left corner of the patch
        # at terrain row r.  The patch centre is at (r + Hp//2, c + Wp//2).
        centre_row = int(r) + Hp // 2
        centre_col = int(c) + Wp // 2

        if lat_bounds is not None and lon_bounds is not None:
            lat, lon = _array_idx_to_latlon(
                centre_row, centre_col, terrain_map.shape, lat_bounds, lon_bounds
            )
        else:
            lat, lon = None, None

        if (truth_lat is not None and truth_lon is not None
                and lat is not None and lon is not None):
            dist = _haversine_m(truth_lat, truth_lon, lat, lon)
        else:
            dist = None

        candidates.append({
            "lat":                  lat,
            "lon":                  lon,
            "ncc_score":            float(round(score, 6)),
            "row_idx":              centre_row,
            "col_idx":              centre_col,
            "distance_from_truth":  round(dist, 2) if dist is not None else None,
        })

    return {
        "candidates":   candidates,
        "ncc_map":      ncc_map,
        "n_evaluated":  n_evaluated,
        "threshold":    threshold,
    }


# ---------------------------------------------------------------------------
# Integral-image helpers (for O(1) local window statistics)
# ---------------------------------------------------------------------------

def _integral_image(arr: np.ndarray) -> np.ndarray:
    """Compute 2-D integral (summed-area) table with a one-pixel border of zeros."""
    H, W = arr.shape
    ii = np.zeros((H + 1, W + 1), dtype=np.float64)
    ii[1:, 1:] = np.cumsum(np.cumsum(arr, axis=0), axis=1)
    return ii


def _integral_query(ii: np.ndarray, Hp: int, Wp: int, Oh: int, Ow: int) -> np.ndarray:
    """
    Query the integral image for every (Oh × Ow) sliding window of size (Hp × Wp).

    Returns an (Oh, Ow) array of window sums.
    """
    # Top-left corners at (r, c), bottom-right at (r+Hp, c+Wp) — 1-indexed in ii
    r0 = np.arange(Oh, dtype=int)
    c0 = np.arange(Ow, dtype=int)
    R0, C0 = np.meshgrid(r0, c0, indexing="ij")   # (Oh, Ow)
    R1 = R0 + Hp
    C1 = C0 + Wp

    window_sum = (
        ii[R1, C1]
        - ii[R0, C1]
        - ii[R1, C0]
        + ii[R0, C0]
    )
    return window_sum


# ---------------------------------------------------------------------------
# Convenience: extract observed patch from simulated flight row
# ---------------------------------------------------------------------------

def build_observed_patch_from_flight(
    flight_row: dict,
    terrain_map: np.ndarray,
    lat_bounds: tuple,
    lon_bounds: tuple,
    patch_size: int = 100,
    baro_noise_std: float = 2.0,
    radar_noise_frac: float = 0.05,
    rng: np.random.Generator = None,
) -> np.ndarray:
    """
    Build a synthetic 100×100 observed elevation patch centred on the
    aircraft's true position, simulating what the sensor suite sees.

    The patch is constructed from the terrain map with sensor noise applied,
    then normalised to [0, 255] for NCC computation.

    Parameters
    ----------
    flight_row : dict
        One row from the flight simulation CSV (or DataFrame.itertuples).
    terrain_map : np.ndarray
        Reference SRTM terrain (raw or normalised).
    lat_bounds, lon_bounds : tuples
        Geographic extent of terrain_map.
    patch_size : int
        Patch size in pixels (square).
    baro_noise_std : float
        Gaussian noise std for barometer (m).
    radar_noise_frac : float
        Fractional noise for radar altimeter.
    rng : np.random.Generator or None
        Optional random generator for reproducibility.

    Returns
    -------
    np.ndarray, shape (patch_size, patch_size), dtype float64
        Observed elevation patch normalised to [0, 255].
    """
    if rng is None:
        rng = np.random.default_rng()

    H, W = terrain_map.shape
    lat_min, lat_max = lat_bounds
    lon_min, lon_max = lon_bounds

    true_lat = float(flight_row["true_lat"])
    true_lon = float(flight_row["true_lon"])

    row_frac = (true_lat - lat_min) / (lat_max - lat_min)
    col_frac = (true_lon - lon_min) / (lon_max - lon_min)
    cr = int(np.clip(row_frac * (H - 1), 0, H - 1))
    cc = int(np.clip(col_frac * (W - 1), 0, W - 1))

    half = patch_size // 2
    r0 = max(cr - half, 0)
    r1 = min(cr + half, H)
    c0 = max(cc - half, 0)
    c1 = min(cc + half, W)

    patch = terrain_map[r0:r1, c0:c1].astype(float).copy()

    # Pad if we hit map boundaries
    if patch.shape != (patch_size, patch_size):
        padded = np.zeros((patch_size, patch_size), dtype=float)
        ph, pw = patch.shape
        padded[:ph, :pw] = patch
        patch = padded

    # Add sensor noise
    patch += rng.normal(0.0, baro_noise_std, patch.shape)
    patch *= (1.0 + rng.normal(0.0, radar_noise_frac, patch.shape))

    # Normalize to [0, 255]
    p_min, p_max = patch.min(), patch.max()
    if p_max - p_min > 1e-9:
        patch = (patch - p_min) / (p_max - p_min) * 255.0

    return patch


# ---------------------------------------------------------------------------
# Standalone smoke test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    rng = np.random.default_rng(0)

    # Synthetic 300×400 terrain
    H, W = 300, 400
    y, x = np.mgrid[0:1:H * 1j, 0:1:W * 1j]
    terrain = (
        200 * np.exp(-((x - 0.5)**2 + (y - 0.5)**2) / 0.05)
        + 100 * np.sin(10 * x) * np.cos(10 * y)
        + rng.normal(0, 5, (H, W))
    )
    # Normalize to 0-255
    terrain = (terrain - terrain.min()) / (terrain.max() - terrain.min()) * 255.0

    # Extract a 100×100 patch near the centre as the "observed" measurement
    obs_patch = terrain[100:200, 150:250].copy()
    obs_patch += rng.normal(0, 3, obs_patch.shape)   # add sensor noise

    result = compute_ncc(
        observed_patch=obs_patch,
        terrain_map=terrain,
        threshold=0.7,
        lat_bounds=(46.5, 47.5),
        lon_bounds=(7.0, 8.5),
        truth_lat=47.0,
        truth_lon=7.75,
    )

    print(f"NCC candidates ({len(result['candidates'])} peaks above threshold={result['threshold']}):")
    for c in result["candidates"]:
        print(f"  lat={c['lat']:.5f}  lon={c['lon']:.5f}  "
              f"score={c['ncc_score']:.4f}  dist={c['distance_from_truth']:.0f} m")
