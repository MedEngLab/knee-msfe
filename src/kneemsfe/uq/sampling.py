"""Uncertain parameters, sampling designs and sensitivity estimators."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import stats


@dataclass(frozen=True)
class Param:
    """An uncertain input.

    dist: "normal" (a=mean, b=sd), "uniform" (a=low, b=high), "lognormal" (a=median, b=sigma of
    log), "truncnormal" (a=mean, b=sd, truncated to [lo, hi]). ``source`` documents where the
    distribution comes from (paper, dataset, or "assumption").
    """
    name: str
    dist: str
    a: float
    b: float
    lo: float = -np.inf
    hi: float = np.inf
    unit: str = ""
    source: str = "assumption"
    target: dict = field(default_factory=dict, compare=False)   # where to apply it (model-specific)

    def ppf(self, u: np.ndarray) -> np.ndarray:
        u = np.asarray(u, float)
        if self.dist == "normal":
            x = stats.norm.ppf(u, self.a, self.b)
        elif self.dist == "uniform":
            x = self.a + u * (self.b - self.a)
        elif self.dist == "lognormal":
            x = self.a * np.exp(self.b * stats.norm.ppf(u))
        elif self.dist == "truncnormal":
            lo = (self.lo - self.a) / self.b
            hi = (self.hi - self.a) / self.b
            x = stats.truncnorm.ppf(u, lo, hi, loc=self.a, scale=self.b)
        else:
            raise ValueError(f"unknown distribution '{self.dist}'")
        return x


def _transform(params: list[Param], U: np.ndarray) -> np.ndarray:
    return np.column_stack([p.ppf(U[:, j]) for j, p in enumerate(params)])


def monte_carlo(params: list[Param], n: int, seed: int | None = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return _transform(params, rng.random((n, len(params))))


def latin_hypercube(params: list[Param], n: int, seed: int | None = 0) -> np.ndarray:
    """One sample per equal-probability stratum in every dimension, randomly paired."""
    rng = np.random.default_rng(seed)
    d = len(params)
    U = (rng.random((n, d)) + np.arange(n)[:, None]) / n
    for j in range(d):
        U[:, j] = U[rng.permutation(n), j]
    return _transform(params, U)


@dataclass
class SaltelliDesign:
    A: np.ndarray
    B: np.ndarray
    AB: np.ndarray   # (d, n, d): A with column i taken from B

    def stacked(self) -> np.ndarray:
        """All rows to evaluate, ordered A, B, AB_1 ... AB_d (n*(d+2) rows)."""
        return np.vstack([self.A, self.B] + [self.AB[i] for i in range(self.AB.shape[0])])

    def split(self, y: np.ndarray):
        n, d = self.A.shape
        y = np.asarray(y, float)
        return y[:n], y[n:2 * n], y[2 * n:].reshape(d, n, *y.shape[1:])


def saltelli(params: list[Param], n: int, seed: int | None = 0, lhs: bool = True) -> SaltelliDesign:
    """Two independent base samples A, B and the d radial matrices AB_i (Saltelli et al. 2010)."""
    sampler = latin_hypercube if lhs else monte_carlo
    s = 0 if seed is None else seed
    A = sampler(params, n, s)
    B = sampler(params, n, s + 1)
    AB = np.repeat(A[None], len(params), axis=0)
    for i in range(len(params)):
        AB[i][:, i] = B[:, i]
    return SaltelliDesign(A, B, AB)


def sobol_indices(yA, yB, yAB, n_boot: int = 0, seed: int | None = 0) -> dict:
    """First-order (Saltelli 2010) and total (Jansen 1999) Sobol indices.

    yA, yB: (n,) or (n, k) outputs; yAB: (d, n) or (d, n, k). For time-series outputs the
    indices are returned per column. Optional bootstrap gives 95 % intervals.
    """
    yA, yB, yAB = (np.asarray(v, float) for v in (yA, yB, yAB))

    def est(a, b, ab):
        V = np.var(np.concatenate([a, b], axis=0), axis=0, ddof=1)
        S1 = np.mean(b[None] * (ab - a[None]), axis=1) / V
        ST = 0.5 * np.mean((a[None] - ab) ** 2, axis=1) / V
        return S1, ST

    S1, ST = est(yA, yB, yAB)
    out = {"S1": S1, "ST": ST}
    if n_boot:
        rng = np.random.default_rng(seed)
        n = yA.shape[0]
        b1, bt = [], []
        for _ in range(n_boot):
            idx = rng.integers(0, n, n)
            s1, st = est(yA[idx], yB[idx], yAB[:, idx])
            b1.append(s1)
            bt.append(st)
        out["S1_ci95"] = np.percentile(b1, [2.5, 97.5], axis=0)
        out["ST_ci95"] = np.percentile(bt, [2.5, 97.5], axis=0)
    return out


def rank_correlation(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Spearman rank correlation of each input column with a scalar output (screening)."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    return np.array([stats.spearmanr(X[:, j], y).statistic for j in range(X.shape[1])])


def bounds(Y: np.ndarray, q=(5.0, 95.0)) -> dict:
    """Percentile bounds and mean across samples (axis 0), e.g. for time series (n, t)."""
    Y = np.asarray(Y, float)
    lo, hi = np.nanpercentile(Y, q, axis=0)
    return {"mean": np.nanmean(Y, axis=0), "lo": lo, "hi": hi, "q": q}
