"""Agreement metrics between predicted and measured contact forces (RQ1)."""
from __future__ import annotations

import numpy as np


def align(t_ref: np.ndarray, y_ref: np.ndarray, t_pred: np.ndarray, y_pred: np.ndarray, t0: float, t1: float, n: int = 101):
    """Resample both series onto a common grid of n points over [t0, t1] (e.g. stance)."""
    tg = np.linspace(t0, t1, n)
    ok_r = np.isfinite(y_ref)
    ok_p = np.isfinite(y_pred)
    return tg, np.interp(tg, t_ref[ok_r], y_ref[ok_r]), np.interp(tg, t_pred[ok_p], y_pred[ok_p])


def agreement(measured: np.ndarray, predicted: np.ndarray, body_weight_N: float | None = None) -> dict:
    """RMSE, bias, Pearson r and first/second-half peak errors (series on the same grid)."""
    m = np.asarray(measured, float)
    p = np.asarray(predicted, float)
    d = p - m
    half = len(m) // 2
    out = {
        "rmse_N": float(np.sqrt(np.mean(d ** 2))),
        "bias_N": float(np.mean(d)),
        "pearson_r": float(np.corrcoef(m, p)[0, 1]),
        "peak1_err_N": float(p[:half].max() - m[:half].max()),
        "peak2_err_N": float(p[half:].max() - m[half:].max()),
    }
    if body_weight_N:
        for k in ("rmse_N", "bias_N", "peak1_err_N", "peak2_err_N"):
            out[k.replace("_N", "_BW")] = out[k] / body_weight_N
    return out
