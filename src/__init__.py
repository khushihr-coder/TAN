"""
TAN — Terrain-Aided Navigation
src package initialiser
"""
from .kalman_filter    import KalmanFilter, build_default_kf
from .flight_sim       import simulate_flight
from .terrain_matching import compute_ncc, build_observed_patch_from_flight
from .data_loader      import load_srtm

__all__ = [
    "KalmanFilter",
    "build_default_kf",
    "simulate_flight",
    "compute_ncc",
    "build_observed_patch_from_flight",
    "load_srtm",
]
