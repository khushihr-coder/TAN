"""
kalman_filter.py
----------------
Extended Kalman Filter for Terrain-Aided Navigation (TAN).

State vector:  x = [lat, lon, v_lat, v_lon]  (positions in degrees, velocities in deg/s)
Measurement:   z = [lat_from_ncc, lon_from_ncc]

Coordinate note:
  1 degree latitude  ≈ 111,111 m
  1 degree longitude ≈ 111,111 * cos(lat) m
"""

import numpy as np


class KalmanFilter:
    """
    Linear Kalman Filter for 2-D position + velocity navigation.

    Parameters
    ----------
    initial_state : array-like, shape (4,)
        [lat, lon, v_lat, v_lon]
    P : array-like, shape (4, 4)
        Initial state covariance matrix.
    Q : array-like, shape (4, 4)
        Process noise covariance matrix.
    R : array-like, shape (2, 2)
        Measurement noise covariance matrix.
    H : array-like, shape (2, 4)
        Measurement matrix  (maps state -> measurement space).
    dt : float
        Default time step in seconds.
    """

    def __init__(self, initial_state, P, Q, R, H, dt: float = 1.0):
        self.x = np.asarray(initial_state, dtype=float).reshape(4, 1)   # (4,1)
        self.P = np.asarray(P, dtype=float)                              # (4,4)
        self.Q = np.asarray(Q, dtype=float)                              # (4,4)
        self.R = np.asarray(R, dtype=float)                              # (2,2)
        self.H = np.asarray(H, dtype=float)                              # (2,4)
        self.dt = float(dt)

        self._validate_shapes()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_shapes(self):
        assert self.x.shape == (4, 1),  f"initial_state must be shape (4,), got {self.x.shape}"
        assert self.P.shape == (4, 4),  f"P must be (4,4), got {self.P.shape}"
        assert self.Q.shape == (4, 4),  f"Q must be (4,4), got {self.Q.shape}"
        assert self.R.shape == (2, 2),  f"R must be (2,2), got {self.R.shape}"
        assert self.H.shape == (2, 4),  f"H must be (2,4), got {self.H.shape}"

    def _build_F(self, dt: float) -> np.ndarray:
        """
        Constant-velocity state transition matrix.

            | 1  0  dt  0  |
        F = | 0  1  0   dt |
            | 0  0  1   0  |
            | 0  0  0   1  |
        """
        F = np.eye(4, dtype=float)
        F[0, 2] = dt   # lat  += v_lat  * dt
        F[1, 3] = dt   # lon  += v_lon  * dt
        return F

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def predict(self, dt: float = None) -> np.ndarray:
        """
        Kalman predict step.

        Propagates the state estimate and covariance forward by ``dt``
        seconds using the constant-velocity motion model.

        Parameters
        ----------
        dt : float, optional
            Time step override. Uses ``self.dt`` when not provided.

        Returns
        -------
        np.ndarray, shape (4,)
            Predicted state vector [lat, lon, v_lat, v_lon].
        """
        dt = float(dt) if dt is not None else self.dt
        F = self._build_F(dt)

        # State prediction:  x_k|k-1 = F @ x_k-1|k-1
        self.x = F @ self.x                                  # (4,1)

        # Covariance prediction:  P_k|k-1 = F @ P_k-1|k-1 @ F^T + Q
        self.P = F @ self.P @ F.T + self.Q                  # (4,4)

        return self.x.flatten()

    def update(self, measurement) -> np.ndarray:
        """
        Kalman update step (measurement fusion).

        Parameters
        ----------
        measurement : array-like, shape (2,)
            [lat_from_ncc, lon_from_ncc] — position fix from terrain matching.

        Returns
        -------
        np.ndarray, shape (4,)
            Updated (posterior) state vector [lat, lon, v_lat, v_lon].
        """
        z = np.asarray(measurement, dtype=float).reshape(2, 1)  # (2,1)

        # Innovation (residual):  y = z - H @ x_k|k-1
        y = z - self.H @ self.x                                  # (2,1)

        # Innovation covariance:  S = H @ P @ H^T + R
        S = self.H @ self.P @ self.H.T + self.R                 # (2,2)

        # Kalman gain:  K = P @ H^T @ S^{-1}
        K = self.P @ self.H.T @ np.linalg.inv(S)               # (4,2)

        # State update:  x = x + K @ y
        self.x = self.x + K @ y                                  # (4,1)

        # Covariance update (Joseph form for numerical stability):
        #   P = (I - K @ H) @ P @ (I - K @ H)^T + K @ R @ K^T
        I = np.eye(4, dtype=float)
        IKH = I - K @ self.H                                     # (4,4)
        self.P = IKH @ self.P @ IKH.T + K @ self.R @ K.T       # (4,4)

        return self.x.flatten()

    # ------------------------------------------------------------------
    # Convenience properties
    # ------------------------------------------------------------------

    @property
    def state(self) -> np.ndarray:
        """Current state vector [lat, lon, v_lat, v_lon] as a 1-D array."""
        return self.x.flatten()

    @property
    def position(self) -> tuple:
        """Current (lat, lon) position estimate."""
        return float(self.x[0]), float(self.x[1])

    @property
    def velocity(self) -> tuple:
        """Current (v_lat, v_lon) velocity estimate in deg/s."""
        return float(self.x[2]), float(self.x[3])

    def __repr__(self) -> str:
        lat, lon, v_lat, v_lon = self.state
        return (
            f"KalmanFilter(lat={lat:.6f}°, lon={lon:.6f}°, "
            f"v_lat={v_lat:.6e} deg/s, v_lon={v_lon:.6e} deg/s)"
        )


# ---------------------------------------------------------------------------
# Factory helpers
# ---------------------------------------------------------------------------

def build_default_kf(lat0: float, lon0: float, speed_ms: float = 100.0,
                     heading_deg: float = 90.0, dt: float = 1.0) -> KalmanFilter:
    """
    Convenience constructor with sensible defaults for Swiss-Alps TAN scenario.

    Parameters
    ----------
    lat0, lon0 : float
        Initial position in decimal degrees.
    speed_ms : float
        Aircraft speed in m/s (used to seed v_lat, v_lon).
    heading_deg : float
        True heading in degrees from North.
    dt : float
        Filter update interval in seconds.

    Returns
    -------
    KalmanFilter
    """
    # Convert speed to deg/s
    LAT_DEG_PER_M = 1.0 / 111_111.0
    LON_DEG_PER_M = 1.0 / (111_111.0 * np.cos(np.radians(lat0)))

    heading_rad = np.radians(heading_deg)
    v_lat = speed_ms * np.cos(heading_rad) * LAT_DEG_PER_M   # northward
    v_lon = speed_ms * np.sin(heading_rad) * LON_DEG_PER_M   # eastward

    initial_state = [lat0, lon0, v_lat, v_lon]

    # Initial covariance: generous position uncertainty (~100m), tight velocity
    p_pos = (100 * LAT_DEG_PER_M) ** 2          # 100 m -> degrees²
    p_vel = (0.5 * LAT_DEG_PER_M) ** 2          # 0.5 m/s uncertainty
    P = np.diag([p_pos, p_pos, p_vel, p_vel])

    # Process noise (models wind/turbulence -> velocity drift)
    q_pos = (1.0 * LAT_DEG_PER_M) ** 2          # 1 m/step position noise
    q_vel = (0.1 * LAT_DEG_PER_M) ** 2          # 0.1 m/s/step velocity noise
    Q = np.diag([q_pos, q_pos, q_vel, q_vel])

    # Measurement noise: NCC fix accuracy ~50m
    r_pos = (50 * LAT_DEG_PER_M) ** 2
    R = np.diag([r_pos, r_pos])

    # Measurement matrix: observe [lat, lon] only
    H = np.zeros((2, 4), dtype=float)
    H[0, 0] = 1.0   # lat
    H[1, 1] = 1.0   # lon

    return KalmanFilter(initial_state, P, Q, R, H, dt)
