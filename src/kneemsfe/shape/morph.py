"""Radial-basis-function morphing of template meshes (template -> subject).

Polyharmonic kernel phi(r) = r (the 3-D biharmonic spline) with an affine term, so
affine maps are reproduced exactly and landmark displacements are interpolated. A
non-negative ``smoothing`` turns interpolation into regularised approximation.
Always check element quality after morphing (``fe.meshing.tet_quality``): inverted
elements indicate landmarks too sparse for the deformation.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial.distance import cdist


@dataclass
class RBFMorph:
    src: np.ndarray
    w: np.ndarray
    a: np.ndarray

    @classmethod
    def fit(cls, src: np.ndarray, dst: np.ndarray, smoothing: float = 0.0) -> "RBFMorph":
        src = np.asarray(src, float)
        dst = np.asarray(dst, float)
        n = len(src)
        K = cdist(src, src) + smoothing * np.eye(n)
        P = np.hstack([np.ones((n, 1)), src])
        M = np.zeros((n + 4, n + 4))
        M[:n, :n], M[:n, n:], M[n:, :n] = K, P, P.T
        rhs = np.zeros((n + 4, 3))
        rhs[:n] = dst - src
        sol = np.linalg.solve(M, rhs)
        return cls(src, sol[:n], sol[n:])

    def displacement(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, float)
        return cdist(x, self.src) @ self.w + np.hstack([np.ones((len(x), 1)), x]) @ self.a

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return np.asarray(x, float) + self.displacement(x)
