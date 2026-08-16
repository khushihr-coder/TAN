"""
synthetic_terrain.py
--------------------
Synthetic elevation generators for TAN experiments.

The Swiss Alps profile reuses ``data_loader._synthetic_swiss_alps`` so it
stays bit-compatible with the existing fallback (that file is not modified).
A second profile — low-relief plains — is added here for TAN availability
comparisons across terrain types.
"""

from __future__ import annotations

import numpy as np

from .data_loader import REGION_BOUNDS, _synthetic_swiss_alps


PLAINS_BOUNDS = {
    "lat_bounds": (45.8, 47.8),
    "lon_bounds": (5.9, 10.5),
    "description": "Synthetic low-relief plains (same geographic frame as Swiss Alps)",
}


def generate_swiss_alps(shape: tuple = (500, 600)) -> np.ndarray:
    """Return the existing synthetic Swiss Alps elevation grid (metres MSL)."""
    raw, _nodata = _synthetic_swiss_alps(shape)
    return raw


def generate_low_relief_plains(
    shape: tuple = (500, 600),
    seed: int = 2024,
) -> np.ndarray:
    """
    Flat / low-relief plains: gentle tilt + long-wavelength rolls of a few
    metres, plus sub-metre roughness.

    Relief is intentionally comparable to (or smaller than) barometer/radar
    noise so NCC matching is expected to be unreliable — the contrast case
    for alpine terrain.

    A 0% NCC>0.7 rate on this generator is by design: it has no secondary
    matchable texture (roads, tree lines, drainage, built-up edges) that a
    real "flat" region still has. Real plains SRTM can therefore show a
    small non-zero match rate even when regional relief is only a few metres.
    Do not pitch 0% as a universal property of all low-relief Earth tiles.
    """
    H, W = shape
    rng = np.random.default_rng(seed)
    y = np.linspace(0.0, 1.0, H)
    x = np.linspace(0.0, 1.0, W)
    xx, yy = np.meshgrid(x, y)

    # Relief of a few metres total — below radar-altimeter noise (~5% of 600 m AGL).
    base = 180.0
    tilt = 1.5 * xx + 1.0 * yy
    rolls = 1.2 * np.sin(2.0 * np.pi * 0.7 * xx) * np.cos(2.0 * np.pi * 0.5 * yy)
    roughness = rng.normal(0.0, 0.25, (H, W))
    return base + tilt + rolls + roughness


def make_terrain_package(
    kind: str,
    shape: tuple = (500, 600),
    region: str = "swiss_alps",
) -> tuple:
    """
    Returns (elevation_m, metadata) with the same metadata keys as ``load_srtm``.

    kind : 'alps' | 'plains'
    """
    kind = kind.lower()
    if kind in ("alps", "swiss_alps", "mountains", "mountain"):
        array = generate_swiss_alps(shape)
        label = "swiss_alps_synthetic"
        bounds = REGION_BOUNDS[region]
    elif kind in ("plains", "plain", "low_relief"):
        array = generate_low_relief_plains(shape)
        label = "low_relief_plains"
        bounds = PLAINS_BOUNDS
    else:
        raise ValueError(f"Unknown terrain kind '{kind}'")

    lat_bounds = bounds["lat_bounds"]
    lon_bounds = bounds["lon_bounds"]
    H, W = array.shape
    res_arcsec = (lon_bounds[1] - lon_bounds[0]) / W * 3600.0

    metadata = {
        "region": label,
        "kind": kind if kind in ("plains",) else "alps",
        "resolution": round(float(res_arcsec), 4),
        "lat_bounds": lat_bounds,
        "lon_bounds": lon_bounds,
        "crs": "EPSG:4326",
        "shape": array.shape,
        "nodata": None,
        "source": "synthetic_terrain",
        "units": "metres_msl",
    }
    return array, metadata
