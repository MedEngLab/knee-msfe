"""Evaluate a model over a sample matrix: serially, in parallel, or as an exported job table."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from .sampling import Param


def evaluate(func: Callable[[dict], object], params: list[Param], X: np.ndarray, n_jobs: int = 1) -> list:
    """Call func({name: value}) for every row of X. func must be picklable when n_jobs > 1."""
    rows = [{p.name: float(v) for p, v in zip(params, x)} for x in X]
    if n_jobs == 1:
        return [func(r) for r in rows]
    with ProcessPoolExecutor(max_workers=n_jobs) as ex:
        return list(ex.map(func, rows))


def export_job_table(path: str | Path, params: list[Param], X: np.ndarray) -> Path:
    """CSV with one row per sample (column 'sample' + parameter names) for HPC array jobs."""
    df = pd.DataFrame(X, columns=[p.name for p in params])
    df.insert(0, "sample", np.arange(len(df)))
    path = Path(path)
    df.to_csv(path, index=False)
    return path


def parameter_table(params: list[Param]) -> pd.DataFrame:
    """Reporting table: name, distribution, values, unit, source."""
    return pd.DataFrame([{"name": p.name, "dist": p.dist, "a": p.a, "b": p.b, "lo": p.lo, "hi": p.hi,
                          "unit": p.unit, "source": p.source} for p in params])
