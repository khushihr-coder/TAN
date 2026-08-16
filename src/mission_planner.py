"""
mission_planner.py
------------------
Route candidates scored by predicted TAN availability (terrain informativeness).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .terrain_informativeness import (
    DEFAULT_NOISE_FLOOR,
    sample_map_at_latlon,
    std_to_predicted_confidence,
)


def generate_candidate_paths(
    start_latlon: tuple,
    end_latlon: tuple,
    n_candidates: int = 3,
    n_samples: int = 250,
    offset_deg: float | None = None,
) -> list:
    """
    Build a straight-line path plus laterally offset (north/south-ish) variants.

    Parameters
    ----------
    start_latlon, end_latlon : (lat, lon)
    n_candidates : int
        Number of paths.  Always includes the great-circle-linear geodesic
        approximation (straight in lat/lon).  Remaining paths are offset along
        the perpendicular (approximately north/south for an eastbound route).
    n_samples : int
        Waypoints per path.
    offset_deg : float or None
        Peak lateral offset in degrees of latitude-equivalent.  Default is
        8% of the start–end latitude/longitude span.

    Returns
    -------
    list of dict
        Each dict has keys:
          name, offset_sign, waypoints (ndarray (N, 2) of lat, lon)
    """
    if n_candidates < 1:
        raise ValueError("n_candidates must be >= 1")

    start = np.asarray(start_latlon, dtype=float)
    end = np.asarray(end_latlon, dtype=float)
    delta = end - start  # (dlat, dlon)

    span = max(float(np.linalg.norm(delta)), 1e-6)
    if offset_deg is None:
        offset_deg = 0.08 * span

    # Unit perpendicular in (lat, lon).  Rotate (dlat, dlon) by +90° → (-dlon, dlat)
    # then scale so the lat component of the offset is `offset_deg` when possible.
    perp = np.array([-delta[1], delta[0]], dtype=float)
    perp_norm = np.linalg.norm(perp)
    if perp_norm < 1e-12:
        perp = np.array([offset_deg, 0.0])
    else:
        perp = perp / perp_norm * offset_deg

    # Signs: 0 = straight, then +1, -1, +0.5, -0.5, ...
    signs = [0.0]
    k = 1
    while len(signs) < n_candidates:
        signs.append(float(k))
        if len(signs) >= n_candidates:
            break
        signs.append(float(-k))
        k += 1

    t = np.linspace(0.0, 1.0, int(n_samples))
    # Bell-shaped offset: 0 at endpoints, 1 at mid-route (stay on-map at start/end)
    envelope = np.sin(np.pi * t)

    paths = []
    for sign in signs[:n_candidates]:
        if abs(sign) < 1e-12:
            name = "straight"
        elif sign > 0:
            name = f"offset_north_{sign:g}" if abs(sign) != 1.0 else "offset_north"
        else:
            name = f"offset_south_{abs(sign):g}" if abs(sign) != 1.0 else "offset_south"

        waypoints = start[None, :] + t[:, None] * delta[None, :]
        waypoints = waypoints + (sign * envelope)[:, None] * perp[None, :]
        paths.append({
            "name": name,
            "offset_sign": float(sign),
            "waypoints": waypoints,
        })
    return paths


def score_path(
    path,
    informativeness_map: np.ndarray,
    lat_bounds: tuple,
    lon_bounds: tuple,
    noise_floor: float = DEFAULT_NOISE_FLOOR,
) -> dict:
    """
    Average predicted TAN confidence along a path.

    Predicted confidence is ``std / (std + noise_floor)`` evaluated on the
    informativeness (local-std) map at each waypoint.

    High scores on alpine routes are expected in this PoC: NCC in the demo
    correlates a noisy crop of the *same* DEM used as the reference map,
    which is exactly how TAN works (live sensors vs a pre-stored DTED/SRTM
    map). Near-perfect synthetic NCC (~0.999) therefore does **not** mean
    the algorithm is overfit — it means map and measurement share a terrain
    source. Field confidence will be lower due to map staleness, seasonal
    change, and calibration drift not modeled here.

    Parameters
    ----------
    path : dict with ``waypoints`` (N, 2) or ndarray (N, 2)
    informativeness_map : 2-D array aligned with lat/lon bounds
    lat_bounds, lon_bounds : geographic extent of the map

    Returns
    -------
    dict
        mean_predicted_confidence, mean_local_std, n_waypoints, samples
    """
    waypoints = path["waypoints"] if isinstance(path, dict) else np.asarray(path)
    waypoints = np.asarray(waypoints, dtype=float)
    if waypoints.ndim != 2 or waypoints.shape[1] != 2:
        raise ValueError("path waypoints must have shape (N, 2) as (lat, lon)")

    stds = []
    for lat, lon in waypoints:
        stds.append(
            sample_map_at_latlon(
                informativeness_map, lat, lon, lat_bounds, lon_bounds
            )
        )
    stds = np.asarray(stds, dtype=float)
    conf = std_to_predicted_confidence(stds, noise_floor=noise_floor)

    return {
        "mean_predicted_confidence": float(conf.mean()),
        "mean_local_std": float(stds.mean()),
        "min_local_std": float(stds.min()),
        "max_local_std": float(stds.max()),
        "n_waypoints": int(len(stds)),
        "samples_std": stds,
        "samples_confidence": np.asarray(conf, dtype=float),
    }


def recommend_best_path(candidates: list, scores: list) -> dict:
    """
    Pick the path with the highest mean predicted TAN confidence.

    Parameters
    ----------
    candidates : list of path dicts from ``generate_candidate_paths``
    scores : list of dicts from ``score_path`` (same order)

    Returns
    -------
    dict
        best_index, best_path, best_score, table (DataFrame)
    """
    if len(candidates) != len(scores):
        raise ValueError("candidates and scores must have the same length")
    if not candidates:
        raise ValueError("no candidate paths")

    rows = []
    for i, (path, sc) in enumerate(zip(candidates, scores)):
        name = path.get("name", f"path_{i}") if isinstance(path, dict) else f"path_{i}"
        rows.append({
            "rank_placeholder": 0,
            "path_index": i,
            "path_name": name,
            "offset_sign": path.get("offset_sign", np.nan) if isinstance(path, dict) else np.nan,
            "mean_predicted_confidence": sc["mean_predicted_confidence"],
            "mean_local_std_m": sc["mean_local_std"],
            "min_local_std_m": sc["min_local_std"],
            "max_local_std_m": sc["max_local_std"],
            "n_waypoints": sc["n_waypoints"],
        })

    table = pd.DataFrame(rows)
    table = table.sort_values(
        "mean_predicted_confidence", ascending=False
    ).reset_index(drop=True)
    table.insert(0, "rank", np.arange(1, len(table) + 1))
    table = table.drop(columns=["rank_placeholder"])

    best_index = int(table.loc[0, "path_index"])
    return {
        "best_index": best_index,
        "best_path": candidates[best_index],
        "best_score": scores[best_index],
        "table": table,
    }
