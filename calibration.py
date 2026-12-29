"""Least-squares mapping from normalized iris features to screen coordinates."""
from __future__ import annotations
import numpy as np

class GazeCalibration:
    def __init__(self):
        self.coefficients = None

    @property
    def calibrated(self):
        return self.coefficients is not None

    def fit(self, features, points):
        if len(features) < 5 or len(features) != len(points):
            raise ValueError("At least five matched calibration samples are required")
        x = np.asarray(features, dtype=float)
        y = np.asarray(points, dtype=float)
        if x.ndim != 2 or x.shape[1] != 4 or not np.isfinite(x).all():
            raise ValueError("Invalid eye landmark samples")
        self.coefficients, *_ = np.linalg.lstsq(np.c_[x, np.ones(len(x))], y, rcond=None)

    def project(self, features):
        if not self.calibrated:
            return None
        result = np.r_[np.asarray(features, dtype=float), 1.0] @ self.coefficients
        return float(result[0]), float(result[1])
