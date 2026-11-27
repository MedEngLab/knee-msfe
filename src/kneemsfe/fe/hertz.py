"""Analytical Hertz solutions used for code verification.

Line (cylinder) contact, plane strain, elastic cylinder of radius R on a rigid flat,
load P per unit length (Johnson, Contact Mechanics, 1985, Sect. 4.2):
    1/E* = (1 - nu^2)/E               (rigid counter-face)
    a    = sqrt(4 P R / (pi E*))      contact half-width
    p0   = 2 P / (pi a) = sqrt(P E* / (pi R))
    p(x) = p0 sqrt(1 - x^2/a^2),  |x| <= a
Consistent units are required (e.g. mm, N, MPa; then P in N/mm).
"""
from __future__ import annotations

import numpy as np


def e_star_rigid(E: float, nu: float) -> float:
    return E / (1.0 - nu ** 2)


def line_contact(P_per_length: float, R: float, E: float, nu: float) -> dict:
    Es = e_star_rigid(E, nu)
    a = np.sqrt(4.0 * P_per_length * R / (np.pi * Es))
    p0 = 2.0 * P_per_length / (np.pi * a)
    return {"a": float(a), "p0": float(p0), "E_star": float(Es)}


def line_pressure(x: np.ndarray, a: float, p0: float) -> np.ndarray:
    x = np.asarray(x, float)
    return np.where(np.abs(x) < a, p0 * np.sqrt(np.clip(1.0 - (x / a) ** 2, 0.0, None)), 0.0)


def load_for_halfwidth(a: float, R: float, E: float, nu: float) -> float:
    """Line load P giving contact half-width a."""
    return np.pi * e_star_rigid(E, nu) * a ** 2 / (4.0 * R)


def relative_errors(a_fe: float, p0_fe: float, P_fe: float, R: float, E: float, nu: float) -> dict:
    ref = line_contact(P_fe, R, E, nu)
    return {
        "a_ref": ref["a"], "p0_ref": ref["p0"],
        "a_rel_err": (a_fe - ref["a"]) / ref["a"],
        "p0_rel_err": (p0_fe - ref["p0"]) / ref["p0"],
    }
