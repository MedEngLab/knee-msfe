"""Instrumented-implant load processing in CSJWI_TIB.

Loads are reported as anatomical components (description v1.1): X medial->lateral,
Y posterior->anterior, Z inferior->superior, moments as extension (X), adduction (Y)
and internal rotation (Z). Left-knee values can be read directly as right-knee values,
so the formulas below are side-independent and give anatomical positions
(x > 0 lateral, y > 0 anterior).

The CSJWI_TIB origin lies at the level of the lowest contact points of the inlay, so the
moment about the origin from a force acting at the plateau point (x, y, ~0) is
Mx = y*Fz, My = -x*Fz. The neglected z-offset of the actual contact on the congruent
insert is a stated approximation.
"""
from __future__ import annotations

import numpy as np


def plateau_center_of_pressure(F: np.ndarray, M: np.ndarray, min_axial_N: float = 100.0):
    """Center of pressure (x, y) on the tibial plateau, mm, from implant loads.

    F in N, M in N m, arrays of shape (..., 3). Samples with |Fz| < min_axial_N are NaN.
    """
    F = np.asarray(F, float)
    M = np.asarray(M, float)
    Fz = F[..., 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        x = -M[..., 1] / Fz * 1e3
        y = M[..., 0] / Fz * 1e3
    bad = ~(np.abs(Fz) >= min_axial_N)
    x = np.where(bad, np.nan, x)
    y = np.where(bad, np.nan, y)
    return x, y


def split_medial_lateral(Fz: np.ndarray, cop_x_mm: np.ndarray, x_medial_mm: float, x_lateral_mm: float):
    """Two-point lever split of the axial force between compartments.

    x_medial_mm < 0 < x_lateral_mm are the mediolateral contact-point positions in
    CSJWI_TIB (take them from the implant CAD). Returns (F_medial, F_lateral) with the
    sign of Fz. Values outside [0, Fz] indicate a CoP outside the contact-point span.
    """
    if not x_medial_mm < x_lateral_mm:
        raise ValueError("require x_medial_mm < x_lateral_mm")
    Fz = np.asarray(Fz, float)
    w_lat = (np.asarray(cop_x_mm, float) - x_medial_mm) / (x_lateral_mm - x_medial_mm)
    F_lat = Fz * w_lat
    return Fz - F_lat, F_lat


def body_weight_normalize(F: np.ndarray, body_mass_kg: float, g: float = 9.81) -> np.ndarray:
    return np.asarray(F, float) / (body_mass_kg * g)
