"""Contact-pressure laws for fast and probabilistic simulations.

Three contact routes are planned in the pipeline:
1. deformable two-body contact (Nitsche, dolfinx-contact) for tissue stress and strain;
2. rigid-obstacle penalty contact (fe/hertz_dolfinx.py) for verification;
3. pressure-overclosure / elastic-foundation laws on rigid surfaces for runs where many
   evaluations are needed (calibration, uncertainty propagation, MS-FE coupling loops).
   This is the approach of the Denver explicit models (a tri-linear pressure-overclosure
   cartilage definition in Andreassen et al. 2025) and of OpenSim-JAM's
   Smith2018ArticularContactForce. Route 3 must be calibrated against route 1, which
   ``fit_piecewise_linear`` supports.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import nnls


def constrained_modulus(E: float, nu: float) -> float:
    """Confined-compression (P-wave) modulus E(1-nu)/((1+nu)(1-2nu))."""
    return E * (1.0 - nu) / ((1.0 + nu) * (1.0 - 2.0 * nu))


def elastic_foundation_pressure(penetration, thickness, E: float, nu: float):
    """Linear elastic-foundation pressure of a thin layer in confined compression: p = M d / h."""
    d = np.maximum(np.asarray(penetration, float), 0.0)
    return constrained_modulus(E, nu) * d / np.asarray(thickness, float)


@dataclass
class PiecewiseLinearOverclosure:
    """Pressure as a piecewise-linear function of overclosure (Abaqus-style table).

    overclosure must start at 0 with pressure 0; beyond the last point the last slope is
    extrapolated; negative overclosure (open gap) gives zero pressure.
    """
    overclosure: np.ndarray
    pressure: np.ndarray

    def __call__(self, d):
        d = np.asarray(d, float)
        x, y = self.overclosure, self.pressure
        slope_end = (y[-1] - y[-2]) / (x[-1] - x[-2])
        p = np.interp(d, x, y)
        p = np.where(d > x[-1], y[-1] + slope_end * (d - x[-1]), p)
        return np.where(d <= 0, 0.0, p)


def fit_piecewise_linear(d: np.ndarray, p: np.ndarray, breakpoints: list[float]) -> PiecewiseLinearOverclosure:
    """Least-squares monotone piecewise-linear p(d) through the origin with given breakpoints.

    Hinge basis max(0, d - b_k) with non-negative coefficients guarantees a convex,
    increasing law (stiffening), as expected for cartilage contact.
    """
    d = np.asarray(d, float)
    p = np.asarray(p, float)
    knots = np.r_[0.0, np.sort(breakpoints)]
    H = np.column_stack([np.maximum(0.0, d - k) for k in knots])
    c, _ = nnls(H, p)
    xs = np.r_[knots, max(d.max(), knots[-1] * 1.5)]
    ys = np.column_stack([np.maximum(0.0, xs - k) for k in knots]) @ c
    return PiecewiseLinearOverclosure(xs, ys)
