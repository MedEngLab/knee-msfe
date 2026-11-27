"""Signal processing helpers: gap filling and zero-lag Butterworth filtering."""
from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import butter, sosfiltfilt


def nan_runs(x: np.ndarray) -> list[tuple[int, int]]:
    """(start, stop) index pairs of consecutive NaN runs in a 1-D array (stop exclusive)."""
    isn = np.isnan(x).astype(int)
    d = np.diff(np.r_[0, isn, 0])
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def fill_gaps(x: np.ndarray, t: np.ndarray, max_gap: int) -> np.ndarray:
    """Fill interior NaN runs of length <= max_gap samples with PCHIP interpolation.

    Longer gaps and leading/trailing NaNs are left untouched. Works column-wise on 2-D input.
    """
    x = np.array(x, float, copy=True)
    if x.ndim == 2:
        for j in range(x.shape[1]):
            x[:, j] = fill_gaps(x[:, j], t, max_gap)
        return x
    ok = np.isfinite(x)
    if ok.sum() < 2:
        return x
    f = PchipInterpolator(t[ok], x[ok], extrapolate=False)
    for a, b in nan_runs(x):
        if a == 0 or b == len(x) or (b - a) > max_gap:
            continue
        x[a:b] = f(t[a:b])
    return x


def lowpass(x: np.ndarray, fs: float, fc: float, order: int = 4) -> np.ndarray:
    """Zero-lag Butterworth low-pass (second-order sections, forward-backward; effective order 2*order).

    Applied separately to each contiguous finite segment long enough for filtfilt;
    shorter segments are returned unfiltered. Works column-wise on 2-D input.
    """
    x = np.array(x, float, copy=True)
    if x.ndim == 2:
        for j in range(x.shape[1]):
            x[:, j] = lowpass(x[:, j], fs, fc, order)
        return x
    sos = butter(order, fc / (fs / 2.0), output="sos")
    padlen = 3 * (2 * len(sos) + 1)  # scipy default for sosfiltfilt
    ok = np.isfinite(x)
    d = np.diff(np.r_[0, ok.astype(int), 0])
    for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
        if e - s > padlen:
            x[s:e] = sosfiltfilt(sos, x[s:e])
    return x


def bandpass(x: np.ndarray, fs: float, f_lo: float, f_hi: float, order: int = 4) -> np.ndarray:
    sos = butter(order, [f_lo / (fs / 2.0), f_hi / (fs / 2.0)], btype="band", output="sos")
    x = np.nan_to_num(np.asarray(x, float))
    return sosfiltfilt(sos, x, axis=0)
