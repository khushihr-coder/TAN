"""
data_loader.py
--------------
SRTM data pipeline for Terrain-Aided Navigation (TAN).

Primary function
----------------
load_srtm(region='swiss_alps', local_tif=None, data_dir='data')
  -> (array: np.ndarray, metadata: dict)

The returned metadata dict contains:
    region       : str   — region label
    resolution   : float — pixel size in arc-seconds (90 m SRTM = 3 arc-sec)
    lat_bounds   : (lat_min, lat_max)
    lon_bounds   : (lon_min, lon_max)
    crs          : str   — coordinate reference system (e.g. 'EPSG:4326')
    shape        : (H, W)
    nodata       : float | None
    source       : str   — 'local_tif' | 'synthetic_fallback'

Saved artefacts
---------------
    <data_dir>/srtm_alps.tif           — original GeoTIFF (copy of local .tif or synthetic)
    <data_dir>/srtm_alps_array.npy     — normalized 8-bit uint8 array
"""

import warnings
import numpy as np
from pathlib import Path


# ---------------------------------------------------------------------------
# Region definitions
# ---------------------------------------------------------------------------

REGION_BOUNDS = {
    "swiss_alps": {
        "lat_bounds": (45.8, 47.8),
        "lon_bounds": (5.9, 10.5),
        "description": "Swiss Alps (SRTM tile N46E006 / N46E007 / N47E006 / N47E007)",
    },
    "himalayas": {
        "lat_bounds": (27.0, 36.0),
        "lon_bounds": (78.0, 96.0),
        "description": "Himalayan range",
    },
    "rockies": {
        "lat_bounds": (36.0, 50.0),
        "lon_bounds": (-120.0, -104.0),
        "description": "US Rocky Mountains",
    },
}


# ---------------------------------------------------------------------------
# Normalization helper
# ---------------------------------------------------------------------------

def _normalize_to_uint8(arr: np.ndarray, nodata: float = None) -> np.ndarray:
    """
    Normalize *arr* to the [0, 255] uint8 range used for NCC computation.

    No-data pixels (sea / voids) are clamped to 0 before normalization.
    """
    arr = arr.astype(np.float64)

    if nodata is not None:
        arr[arr == nodata] = np.nan

    # Replace NaN with the minimum valid value
    valid_mask = np.isfinite(arr)
    if valid_mask.any():
        arr_min = arr[valid_mask].min()
        arr_max = arr[valid_mask].max()
        arr[~valid_mask] = arr_min
    else:
        arr_min, arr_max = 0.0, 1.0

    if arr_max - arr_min < 1.0:
        return np.zeros_like(arr, dtype=np.uint8)

    normalized = (arr - arr_min) / (arr_max - arr_min) * 255.0
    return np.clip(normalized, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# rasterio loading path
# ---------------------------------------------------------------------------

def _load_with_rasterio(tif_path: Path) -> tuple:
    """
    Load a GeoTIFF with rasterio.

    Returns
    -------
    (raw_array: np.ndarray float64, profile: dict, nodata: float | None)
    """
    try:
        import rasterio
    except ImportError as e:
        raise ImportError(
            "rasterio is required to load .tif files.  Install with:\n"
            "    pip install rasterio\n"
        ) from e

    with rasterio.open(tif_path) as src:
        raw = src.read(1).astype(np.float64)   # band 1
        profile = dict(src.profile)
        nodata  = src.nodata
        transform = src.transform
        crs = str(src.crs) if src.crs else "EPSG:4326"

        # Derive geographic bounds from transform + shape
        H, W = raw.shape
        west  = transform.c
        north = transform.f
        res_x = transform.a   # degrees per pixel (longitude)
        res_y = transform.e   # degrees per pixel (latitude, negative)
        east  = west  + res_x * W
        south = north + res_y * H   # res_y is negative

        lat_bounds = (min(south, north), max(south, north))
        lon_bounds = (min(west, east),   max(west, east))

        # Resolution in arc-seconds
        res_arcsec = abs(res_x) * 3600.0

    return raw, nodata, crs, lat_bounds, lon_bounds, res_arcsec


# ---------------------------------------------------------------------------
# Synthetic fallback (no rasterio / no .tif available)
# ---------------------------------------------------------------------------

def _synthetic_swiss_alps(shape: tuple = (500, 600)) -> tuple:
    """
    Generate a plausible-looking synthetic Swiss Alps elevation model.

    Used as a fallback when no real SRTM data is available so that the
    full pipeline can be demonstrated without network access.

    Returns
    -------
    (raw_array: np.ndarray float64, nodata: None)
    """
    H, W = shape
    rng = np.random.default_rng(2024)

    y = np.linspace(0, 1, H)
    x = np.linspace(0, 1, W)
    XX, YY = np.meshgrid(x, y)

    # Main alpine ridge (SW -> NE)
    ridge = 3500 * np.exp(-((XX + YY - 1.0)**2) / 0.08)

    # Several major peaks
    peaks = (
        2800 * np.exp(-((XX - 0.3)**2 + (YY - 0.7)**2) / 0.01)   # Monte Rosa
        + 2900 * np.exp(-((XX - 0.5)**2 + (YY - 0.5)**2) / 0.008)  # Matterhorn-ish
        + 2600 * np.exp(-((XX - 0.7)**2 + (YY - 0.3)**2) / 0.012)  # Bernina-ish
    )

    # Valleys
    valleys = -800 * np.exp(-((XX - 0.2)**2 + (YY - 0.2)**2) / 0.04)

    # Mid-frequency terrain texture
    freq = 12
    texture = (
        150 * np.sin(freq * XX) * np.cos(freq * YY)
        + 80  * np.cos(freq * 1.3 * XX + 0.5) * np.sin(freq * 0.7 * YY)
    )

    # High-frequency roughness
    roughness = rng.normal(0, 30, (H, W))

    # Base elevation (Swiss lowland ≈ 400 m, Alps ≈ 800-4000 m)
    base = 400.0

    terrain = base + ridge + peaks + valleys + texture + roughness

    # Clamp to realistic elevations
    terrain = np.clip(terrain, 200.0, 4800.0)

    return terrain, None


# ---------------------------------------------------------------------------
# GeoTIFF writer (minimal, no rasterio dependency for writing)
# ---------------------------------------------------------------------------

def _save_synthetic_geotiff(array: np.ndarray, path: Path, lat_bounds: tuple, lon_bounds: tuple):
    """
    Save a synthetic terrain array as a minimal GeoTIFF using rasterio.
    Falls back to saving as .npy if rasterio unavailable.
    """
    try:
        import rasterio
        from rasterio.transform import from_bounds
        H, W = array.shape
        transform = from_bounds(
            lat_bounds[0], lon_bounds[0], lat_bounds[1], lon_bounds[1], W, H
        )
        profile = {
            "driver": "GTiff",
            "dtype": "float32",
            "width": W,
            "height": H,
            "count": 1,
            "crs": "EPSG:4326",
            "transform": transform,
            "compress": "lzw",
        }
        with rasterio.open(path, "w", **profile) as dst:
            dst.write(array.astype(np.float32), 1)
        print("[data_loader] Saved GeoTIFF -> %s" % path)
    except ImportError:
        alt = path.with_suffix(".npy")
        np.save(alt, array)
        warnings.warn(
            f"rasterio not available; saved raw array to {alt} instead of {path}",
            RuntimeWarning,
            stacklevel=3,
        )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_srtm(
    region: str = "swiss_alps",
    local_tif: str = None,
    data_dir: str = "data",
    synthetic_shape: tuple = (500, 600),
) -> tuple:
    """
    Load SRTM terrain data for the given region.

    Resolution priority:
      1. *local_tif* path (if provided and exists).
      2. Synthetic fallback with plausible topology (always available).

    Note: Direct SRTM download (NASA EarthData) requires authenticated
    credentials and browser sign-in.  For automated pipelines, pre-download
    the tile as a .tif and pass it via *local_tif*.

    Parameters
    ----------
    region : str
        One of 'swiss_alps', 'himalayas', 'rockies'.
    local_tif : str or None
        Absolute or relative path to a pre-downloaded .tif file.
        If None, a synthetic terrain is generated as a fallback.
    data_dir : str
        Directory where outputs are saved.
    synthetic_shape : (H, W)
        Size of the generated synthetic terrain (only used in fallback mode).

    Returns
    -------
    array : np.ndarray, uint8, shape (H, W)
        Elevation normalised to [0, 255] for NCC computation.
    metadata : dict
        Keys: region, resolution, lat_bounds, lon_bounds, crs, shape,
              nodata, source
    """
    if region not in REGION_BOUNDS:
        raise ValueError(
            f"Unknown region '{region}'.  Choose from: {list(REGION_BOUNDS.keys())}"
        )

    region_info = REGION_BOUNDS[region]
    data_path   = Path(data_dir)
    data_path.mkdir(parents=True, exist_ok=True)

    tif_out   = data_path / "srtm_alps.tif"
    array_out = data_path / "srtm_alps_array.npy"

    source = "unknown"

    # ------------------------------------------------------------------
    # Branch 1: local .tif file provided
    # ------------------------------------------------------------------
    if local_tif is not None:
        tif_src = Path(local_tif)
        if not tif_src.exists():
            raise FileNotFoundError(f"local_tif not found: {tif_src}")

        print(f"[data_loader] Loading from local GeoTIFF: {tif_src}")
        raw_array, nodata, crs, lat_bounds, lon_bounds, res_arcsec = (
            _load_with_rasterio(tif_src)
        )

        # Copy to canonical output path if different
        if tif_src.resolve() != tif_out.resolve():
            import shutil
            shutil.copy2(tif_src, tif_out)
            print("[data_loader] Copied -> %s" % tif_out)

        source = "local_tif"

    # ------------------------------------------------------------------
    # Branch 2: synthetic fallback
    # ------------------------------------------------------------------
    else:
        print(
            f"[data_loader] No local_tif provided.  "
            f"Generating synthetic '{region}' terrain {synthetic_shape}."
        )
        raw_array, nodata = _synthetic_swiss_alps(synthetic_shape)
        lat_bounds = region_info["lat_bounds"]
        lon_bounds  = region_info["lon_bounds"]
        crs         = "EPSG:4326"
        res_arcsec  = (
            (lon_bounds[1] - lon_bounds[0]) / synthetic_shape[1] * 3600.0
        )

        _save_synthetic_geotiff(raw_array, tif_out, lat_bounds, lon_bounds)
        source = "synthetic_fallback"

    # ------------------------------------------------------------------
    # Normalize to uint8 and save .npy
    # ------------------------------------------------------------------
    normalized = _normalize_to_uint8(raw_array, nodata=nodata)
    np.save(array_out, normalized)
    print("[data_loader] Saved normalised array -> %s  shape=%s" % (array_out, normalized.shape))

    # ------------------------------------------------------------------
    # Build metadata dict
    # ------------------------------------------------------------------
    metadata = {
        "region":      region,
        "resolution":  round(res_arcsec, 4),        # arc-seconds
        "lat_bounds":  lat_bounds,
        "lon_bounds":  lon_bounds,
        "crs":         crs,
        "shape":       normalized.shape,
        "nodata":      nodata,
        "source":      source,
        "tif_path":    str(tif_out.resolve()),
        "npy_path":    str(array_out.resolve()),
    }

    print(
        f"[data_loader] Done.  "
        f"Region={region}, shape={normalized.shape}, "
        f"lat={lat_bounds}, lon={lon_bounds}, crs={crs}"
    )

    return normalized, metadata


# ---------------------------------------------------------------------------
# Standalone smoke test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    arr, meta = load_srtm(region="swiss_alps", data_dir="data")
    print("\nMetadata:")
    for k, v in meta.items():
        print(f"  {k}: {v}")
    print(f"\nArray: dtype={arr.dtype}, shape={arr.shape}, "
          f"min={arr.min()}, max={arr.max()}")
