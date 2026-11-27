"""Statistical shape models (PCA of corresponded point sets) and MAP fitting."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree


def procrustes(X: np.ndarray, Y: np.ndarray, scaling: bool = False):
    """Similarity (or rigid) transform mapping point set Y onto X (Umeyama/Kabsch).

    Returns (s, R, t) with X ~ s * Y @ R.T + t; reflections are excluded.
    """
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    mx, my = X.mean(0), Y.mean(0)
    Xc, Yc = X - mx, Y - my
    U, S, Vt = np.linalg.svd(Xc.T @ Yc)
    D = np.diag([1.0, 1.0, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = float(np.trace(np.diag(S) @ D) / np.sum(Yc ** 2)) if scaling else 1.0
    t = mx - s * my @ R.T
    return s, R, t


def apply(s, R, t, Y):
    return s * np.asarray(Y, float) @ R.T + t


def generalized_procrustes(shapes: np.ndarray, scaling: bool = False, iters: int = 20, tol: float = 1e-10):
    """Align (N, P, 3) corresponded shapes to their evolving mean. Returns (aligned, mean)."""
    S = np.array(shapes, float)
    mean = S[0].copy()
    for _ in range(iters):
        S = np.array([apply(*procrustes(mean, x, scaling), x) for x in S])
        new = S.mean(0)
        if scaling:
            new *= np.sqrt(np.sum((mean - mean.mean(0)) ** 2) / np.sum((new - new.mean(0)) ** 2))
        if np.sum((new - mean) ** 2) < tol:
            mean = new
            break
        mean = new
    return S, mean


@dataclass
class SSM:
    mean: np.ndarray        # (P, 3)
    modes: np.ndarray       # (3P, k) orthonormal
    variances: np.ndarray   # (k,) eigenvalues

    @property
    def n_points(self) -> int:
        return self.mean.shape[0]

    @property
    def explained(self) -> np.ndarray:
        return self.variances / self.variances.sum()

    @classmethod
    def build(cls, aligned: np.ndarray, n_modes: int | None = None, var_keep: float | None = 0.95) -> "SSM":
        """PCA of aligned (N, P, 3) shapes. Keeps n_modes, or enough modes for var_keep."""
        N = aligned.shape[0]
        X = aligned.reshape(N, -1)
        mean = X.mean(0)
        U, S, Vt = np.linalg.svd(X - mean, full_matrices=False)
        var = S ** 2 / (N - 1)
        keep = var > 1e-12 * var[0]
        var, Vt = var[keep], Vt[keep]
        if n_modes is None:
            n_modes = int(np.searchsorted(np.cumsum(var) / var.sum(), var_keep) + 1) if var_keep else len(var)
        return cls(mean.reshape(-1, 3), Vt[:n_modes].T, var[:n_modes])

    @classmethod
    def from_arrays(cls, mean, modes, variances) -> "SSM":
        return cls(np.asarray(mean, float).reshape(-1, 3), np.asarray(modes, float), np.asarray(variances, float))

    def instance(self, z: np.ndarray) -> np.ndarray:
        """Shape for mode scores z in standard-deviation units."""
        z = np.asarray(z, float)
        return (self.mean.ravel() + self.modes[:, :len(z)] @ (np.sqrt(self.variances[:len(z)]) * z)).reshape(-1, 3)

    def sample(self, n: int, seed: int | None = 0, max_sd: float = 3.0) -> np.ndarray:
        rng = np.random.default_rng(seed)
        z = np.clip(rng.standard_normal((n, len(self.variances))), -max_sd, max_sd)
        return np.array([self.instance(zi) for zi in z])

    # ------------------------------------------------------------------ fitting
    def _rows(self, idx):
        idx = np.asarray(idx, int)
        return (3 * idx[:, None] + np.arange(3)).ravel()

    def fit_points(self, obs: np.ndarray, idx: np.ndarray, noise_sd: float = 1.0, rigid: bool = True,
                   iters: int = 10) -> "Fit":
        """MAP fit to observed positions of a subset of model points.

        obs: (m, 3) observed points corresponding to model points idx. noise_sd: observation
        noise (same units as coordinates) balancing data fit against the shape prior. With
        rigid=True a rigid pose is estimated jointly (alternating). The fitted instance gives
        all P points, i.e. unobserved structures are predicted from observed ones.
        """
        obs = np.asarray(obs, float)
        rows = self._rows(idx)
        A = self.modes[rows] * np.sqrt(self.variances)[None]
        k = A.shape[1]
        s, R, t = 1.0, np.eye(3), np.zeros(3)
        z = np.zeros(k)
        lam = noise_sd ** 2
        for _ in range(iters if rigid else 1):
            if rigid:
                model_pts = self.instance(z)[idx]
                s, R, t = procrustes(model_pts, obs)          # obs -> model frame
            o = apply(s, R, t, obs).ravel()
            r = o - self.mean.ravel()[rows]
            z = np.linalg.solve(A.T @ A + lam * np.eye(k), A.T @ r)
        cov_z = lam * np.linalg.inv(A.T @ A + lam * np.eye(k))
        shape_model_frame = self.instance(z)
        # back to the observation frame
        Rinv, sinv = R.T, 1.0 / s
        shape_obs_frame = (shape_model_frame - t) @ Rinv.T * sinv
        resid = np.linalg.norm(shape_obs_frame[idx] - obs, axis=1)
        return Fit(z=z, cov_z=cov_z, points=shape_obs_frame, residual_rms=float(np.sqrt(np.mean(resid ** 2))),
                   pose=(s, R, t), ssm=self)

    def fit_surface(self, target: np.ndarray, noise_sd: float = 1.0, iters: int = 20, max_dist: float | None = None,
                    tol: float = 1e-4) -> "Fit":
        """Iterative closest-point fit of the full model to an unordered target point cloud."""
        tree = cKDTree(np.asarray(target, float))
        fit = None
        idx_all = np.arange(self.n_points)
        cur = self.mean.copy()
        prev = np.inf
        for _ in range(iters):
            d, j = tree.query(cur)
            keep = np.ones_like(d, bool) if max_dist is None else d < max_dist
            fit = self.fit_points(tree.data[j[keep]], idx_all[keep], noise_sd=noise_sd)
            cur = fit.points
            if abs(prev - fit.residual_rms) < tol:
                break
            prev = fit.residual_rms
        return fit


@dataclass
class Fit:
    z: np.ndarray
    cov_z: np.ndarray
    points: np.ndarray
    residual_rms: float
    pose: tuple
    ssm: SSM

    def point_sd(self) -> np.ndarray:
        """Posterior SD of each fitted point (P,), in the observation frame units.

        Uncertainty of predicted (unobserved) structures, e.g. cartilage predicted from bone.
        """
        s = self.pose[0]
        Phi = self.ssm.modes * np.sqrt(self.ssm.variances)[None]
        C = Phi @ self.cov_z @ Phi.T
        var = np.diag(C).reshape(-1, 3).sum(1)
        return np.sqrt(var) / s
