"""Lab frame of the competition data and its mapping to OpenSim ground.

Lab frame (checked on the Oglobal/Xglobal/Yglobal/Zglobal markers and on force-plate data):
X along the walkway, Y horizontal-lateral, Z up; markers in mm. OpenSim ground: X forward,
Y up, Z to the subject's right.
"""
from __future__ import annotations

import numpy as np


def facing_angle(markers: dict[str, np.ndarray]) -> float:
    """Heading of the pelvis (ASIS mid minus PSIS mid) in the lab XY plane, degrees from +X_lab."""
    asis = 0.5 * (markers["R.Asis"] + markers["L.Asis"])
    psis = 0.5 * (markers["R.Psis"] + markers["L.Psis"])
    d = np.nanmedian(asis[:, :2] - psis[:, :2], axis=0)
    if not np.all(np.isfinite(d)) or np.hypot(*d) < 20:
        raise ValueError("pelvis heading undefined (ASIS-PSIS horizontal distance < 20 mm)")
    return float(np.degrees(np.arctan2(d[1], d[0])))


def lab_to_opensim(heading_deg: float, snap_deg: float = 90.0) -> np.ndarray:
    """Rotation R (v_os = R @ v_lab) with OpenSim X along the heading, Y = Z_lab up, Z to the right.

    The heading is snapped to the nearest multiple of snap_deg (default: lab axes), so that the
    OpenSim frame stays aligned with the walkway; pass snap_deg=0 to keep the measured heading.
    For a subject walking toward -X_lab this gives X_os = -X_lab, Z_os = +Y_lab.
    """
    a = np.radians(round(heading_deg / snap_deg) * snap_deg if snap_deg else heading_deg)
    f = np.array([np.cos(a), np.sin(a), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(f, up)
    R = np.vstack([f, up, right])
    R[np.abs(R) < 1e-12] = 0.0
    return R


def check_right_side(markers: dict[str, np.ndarray], R: np.ndarray) -> float:
    """Median OpenSim z of R.Asis minus L.Asis (mm); must be positive (right = +Z)."""
    d = (markers["R.Asis"] - markers["L.Asis"]) @ R.T
    return float(np.nanmedian(d[:, 2]))
