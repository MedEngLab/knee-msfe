"""EMG envelopes for EMG-informed muscle force estimation (RQ3).

CAMS-Knee EMG is raw at 2000 Hz with a 48 ms wireless transmission delay that was not
corrected in the data (description v1.1). Processing: band-pass, full-wave rectification,
low-pass envelope, delay correction, normalisation to the peak across the supplied trials
(no maximum voluntary contraction trials are available in the requested data).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..signal import bandpass, lowpass

CAMS_EMG_DELAY_S = 0.048


def envelope(raw: np.ndarray, fs: float, band=(20.0, 450.0), fc_env: float = 6.0) -> np.ndarray:
    hi = min(band[1], 0.45 * fs)
    x = bandpass(raw, fs, band[0], hi)
    return lowpass(np.abs(x), fs, fc_env)


def correct_delay(t: np.ndarray, delay_s: float = CAMS_EMG_DELAY_S) -> np.ndarray:
    """EMG sample recorded at t reflects activity at t - delay; shift the time base."""
    return np.asarray(t, float) - delay_s


def envelopes_for_trials(trials: dict[str, pd.DataFrame], fs: float, delay_s: float = CAMS_EMG_DELAY_S,
                         **kw) -> dict[str, pd.DataFrame]:
    """Envelopes per trial, normalised per channel to the peak across all trials.

    trials: {trial_name: DataFrame with 'time' + EMG channel columns (raw)}.
    """
    env = {}
    for name, df in trials.items():
        chans = [c for c in df.columns if c != "time"]
        E = envelope(df[chans].to_numpy(float), fs, **kw)
        env[name] = pd.DataFrame(E, columns=chans).assign(time=correct_delay(df["time"].to_numpy(), delay_s))
    chans = [c for c in next(iter(env.values())).columns if c != "time"]
    peak = np.max([e[chans].to_numpy().max(axis=0) for e in env.values()], axis=0)
    peak[peak <= 0] = np.nan
    return {k: e[["time"] + chans].assign(**{c: e[c] / p for c, p in zip(chans, peak)}) for k, e in env.items()}
