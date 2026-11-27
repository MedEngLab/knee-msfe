"""Ligament calibration against laxity data (Denver/KneeHub practice).

Objective (University of Denver KneeHub calibration specification for oks003, Sect. 5):
RMSE between simulated and measured laxity response per activity (anterior-posterior in
mm, varus-valgus and internal-external in degrees), combined as the sum of squared RMSEs,
unscaled unless the magnitudes differ, in which case weights are applied. Initial
convergence criterion in that specification: RMSE of 2 (mm or deg) per activity.

Optimiser: global search then Nelder-Mead, mirroring the Denver two-phase approach
(particle swarm then Nelder-Mead; Andreassen et al. 2025). SciPy has no particle swarm,
so differential evolution is used for the global phase.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.optimize import differential_evolution, minimize


def rmse_by_activity(sim: dict[str, np.ndarray], exp: dict[str, np.ndarray]) -> dict[str, float]:
    return {k: float(np.sqrt(np.mean((np.asarray(sim[k], float) - np.asarray(exp[k], float)) ** 2))) for k in exp}


def laxity_cost(sim: dict[str, np.ndarray], exp: dict[str, np.ndarray], weights: dict[str, float] | None = None) -> float:
    r = rmse_by_activity(sim, exp)
    w = weights or {}
    return float(sum(w.get(k, 1.0) * v ** 2 for k, v in r.items()))


@dataclass
class CalibrationResult:
    x: np.ndarray
    cost: float
    n_eval: int
    history: list


def calibrate(objective: Callable[[np.ndarray], float], bounds: list[tuple[float, float]], *,
              global_maxiter: int = 50, popsize: int = 15, local_maxiter: int = 500, seed: int = 0,
              workers: int = 1) -> CalibrationResult:
    """Global (differential evolution) then local (bounded Nelder-Mead) minimisation."""
    hist = []

    def f(x):
        c = objective(np.asarray(x, float))
        hist.append(c)
        return c

    g = differential_evolution(f, bounds, maxiter=global_maxiter, popsize=popsize, seed=seed, polish=False,
                               workers=workers, updating="deferred" if workers != 1 else "immediate")
    loc = minimize(f, g.x, method="Nelder-Mead", bounds=bounds,
                   options={"maxiter": local_maxiter, "xatol": 1e-6, "fatol": 1e-9})
    best = loc if loc.fun <= g.fun else g
    return CalibrationResult(np.asarray(best.x), float(best.fun), len(hist), hist)
