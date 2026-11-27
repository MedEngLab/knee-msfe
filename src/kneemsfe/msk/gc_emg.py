"""Grand Challenge EMG: envelopes, normalization and mapping to model muscles.

EMG of 15 muscles on the implanted side, synchronized with the motion data (competition data
descriptions). Envelope: mean removed, band-pass 20-450 Hz (4th-order Butterworth, zero lag),
full-wave rectified, low-pass 6 Hz. Normalization: each channel's largest envelope over all trials of
the subject in the competition zip (first and last 0.25 s of each trial excluded for filter
transients). Maximum-voluntary-contraction trials exist only for some muscle groups and subjects (none
in the released PS data), so the normalized envelope is a fraction of the largest activity observed.
If EMG amplitude is proportional to activation, the largest observed activity is at most the maximum,
so the normalized envelope is not below the true activation: as an upper bound on activation it is
conservative.
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt

EMG2MODEL = {"semimem": ["semimem"], "bifem": ["bifemlh"], "vasmed": ["vas_med"], "vaslat": ["vas_lat"],
             "rf": ["rect_fem"], "medgas": ["med_gas"], "latgas": ["lat_gas"], "tfl": ["tfl"],
             "tibant": ["tib_ant"], "peronl": ["per_long"], "soleus": ["soleus"],
             "addmagnus": ["add_mag1", "add_mag2", "add_mag3"], "gmax": ["glut_max1", "glut_max2", "glut_max3"],
             "gmed": ["glut_med1", "glut_med2", "glut_med3"], "sartorius": ["sar"]}
EDGE_S = 0.25


def envelope(t: np.ndarray, x: np.ndarray, lowpass_hz: float = 6.0) -> np.ndarray:
    fs = 1.0 / np.median(np.diff(t))
    x = np.nan_to_num(np.asarray(x, float) - np.nanmean(x))
    if fs > 2 * 450 * 1.05:
        b, a = butter(4, [20 / (fs / 2), 450 / (fs / 2)], "band")
    else:
        b, a = butter(4, 20 / (fs / 2), "high")
    x = np.abs(filtfilt(b, a, x))
    b, a = butter(4, lowpass_hz / (fs / 2))
    return filtfilt(b, a, x)


def read_emg(z: zipfile.ZipFile, name: str, bad_rows: dict | None = None) -> pd.DataFrame:
    """One EMG csv from the zip; rows with an extra trailing field (a few files) are skipped."""
    raw = z.read(name)
    e = pd.read_csv(io.BytesIO(raw), index_col=False, on_bad_lines="skip")
    if bad_rows is not None and raw.count(b"\n") - 1 - len(e) > 0:
        bad_rows[Path(name).name] = raw.count(b"\n") - 1 - len(e)
    e.columns = [c.strip() for c in e.columns]
    return e.rename(columns={e.columns[0]: "time"}).dropna(axis=1, how="all")


def emg_files(z: zipfile.ZipFile) -> dict[str, str]:
    return {Path(n).name[:-len("_emg.csv")]: n for n in z.namelist()
            if n.lower().endswith("_emg.csv") and "__MACOSX" not in n}


def normalization(zip_path: str | Path, cache: str | Path | None = None) -> dict:
    """{"peak": {channel: value}, "source": {channel: trial}, "bad_rows": {...}}; cached as JSON if given."""
    if cache and Path(cache).exists():
        c = json.loads(Path(cache).read_text())
        if c.get("zip") == str(zip_path):
            return c
    z = zipfile.ZipFile(zip_path)
    peak, src, bad = {}, {}, {}
    for trial, n in emg_files(z).items():
        e = read_emg(z, n, bad)
        t = e.time.to_numpy()
        if len(t) < 100 or t[-1] - t[0] < 3 * EDGE_S:
            continue
        k = (t >= t[0] + EDGE_S) & (t <= t[-1] - EDGE_S)
        for m in EMG2MODEL:
            if m in e:
                v = float(np.nanmax(envelope(t, e[m].to_numpy())[k]))
                if v > peak.get(m, 0):
                    peak[m], src[m] = v, trial
    out = {"zip": str(zip_path), "peak": peak, "source": src, "bad_rows": bad}
    if cache:
        Path(cache).write_text(json.dumps(out, indent=2))
    return out


def normalized_envelopes(zip_path: str | Path, trial: str, norm: dict, times) -> dict[str, np.ndarray]:
    """{channel: normalized envelope at `times`} for one trial."""
    z = zipfile.ZipFile(zip_path)
    e = read_emg(z, emg_files(z)[trial])
    t = e.time.to_numpy()
    return {m: np.interp(times, t, envelope(t, e[m].to_numpy())) / norm["peak"][m]
            for m in EMG2MODEL if m in e and m in norm["peak"]}


# ------------------------------------------------------------------ implant-blind selection rule
RULE_DEFAULTS = {"delta": 0.10, "fraction": 0.10, "trial_share": 0.5, "floor": 0.02}


def task_of(trial: str) -> str:
    """Task label used to pool trials for the selection rule: 'chairrise', 'gait' or the trial name."""
    t = trial.lower()
    if "chairrise" in t:
        return "chairrise"
    if "gait" in t:
        return "gait"
    return t


def _read_activations(path: Path) -> pd.DataFrame:
    lines = Path(path).read_text().splitlines()
    k = next(i for i, line in enumerate(lines) if line.strip() == "endheader")
    return pd.read_csv(path, sep=r"\s+", skiprows=k + 1)


def flagged_channels(activation_file: str | Path, zip_path: str | Path, trial: str, norm: dict, side: str,
                     delta: float = 0.10, fraction: float = 0.10, floor: float = 0.02) -> dict:
    """Per channel: share of frames in which the standard static-optimization activation exceeds the
    normalized EMG envelope (floored) by more than `delta`, and whether that share reaches `fraction`.

    For a channel with several model muscles (gluteus maximus, gluteus medius, adductor magnus), the
    largest activation among them is used. The implant force is not used.
    """
    a = _read_activations(Path(activation_file))
    t = a["time"].to_numpy()
    env = normalized_envelopes(zip_path, trial, norm, t)
    out = {}
    for ch, mus in EMG2MODEL.items():
        if ch not in env:
            continue
        act = np.max(np.vstack([a[f"{m}_{side}"].to_numpy() for m in mus]), axis=0)
        share = float(np.mean(act - np.maximum(env[ch], floor) > delta))
        out[ch] = {"share_exceeding": round(share, 4), "flagged": share >= fraction}
    return out


def rule_selection(reference_opensim_dir: str | Path, trials: list[str], zip_path: str | Path, norm: dict,
                   side: str, delta: float = 0.10, fraction: float = 0.10, trial_share: float = 0.5,
                   floor: float = 0.02, candidates: list[str] | None = None) -> dict:
    """EMG channels to bound for one task, chosen without the implant force.

    A channel is selected if it is flagged (flagged_channels) in at least `trial_share` of the task's
    trials, using the standard static-optimization activations of a reference run
    (<reference_opensim_dir>/so_<trial>/<trial>_StaticOptimization_activation.sto).
    `candidates` restricts the channels that can be selected (None: all channels).
    Returns {"selected": [...], "per_trial": {trial: {...}}, "activation_files": {trial: path}, "rule": {...}}.
    """
    ref = Path(reference_opensim_dir)
    per, files = {}, {}
    for tr in trials:
        f = ref / f"so_{tr}" / f"{tr}_StaticOptimization_activation.sto"
        if not f.exists():
            raise FileNotFoundError(f"reference activations missing for {tr}: {f}")
        files[tr] = f
        per[tr] = flagged_channels(f, zip_path, tr, norm, side, delta, fraction, floor)
    chans = sorted({c for d in per.values() for c in d if candidates is None or c in candidates})
    sel = [c for c in chans if np.mean([per[tr].get(c, {}).get("flagged", False) for tr in trials]) >= trial_share]
    return {"selected": sel, "per_trial": per, "activation_files": {k: str(v) for k, v in files.items()},
            "rule": {"delta": delta, "fraction": fraction, "trial_share": trial_share, "floor": floor,
                     "candidates": candidates}}


def channels_crossing(model_file: str | Path, coordinate: str, side: str, min_arm_m: float = 0.001,
                      angles_deg=(5.0, 45.0, 90.0)) -> list[str]:
    """EMG channels whose model muscles (implanted side) have a moment arm about `coordinate` larger than
    `min_arm_m` at any of the flexion angles (sign of the coordinate range respected)."""
    import opensim as osim
    m = osim.Model(str(model_file))
    s = m.initSystem()
    c = m.getCoordinateSet().get(coordinate)
    sign = 1.0 if c.getRangeMax() > abs(c.getRangeMin()) else -1.0
    mus = m.getMuscles()
    arm = {}
    for ang in angles_deg:
        c.setValue(s, sign * np.radians(ang))
        m.realizePosition(s)
        for ch, names in EMG2MODEL.items():
            for n in names:
                r = abs(mus.get(f"{n}_{side}").computeMomentArm(s, c))
                arm[ch] = max(arm.get(ch, 0.0), r)
    return [ch for ch in EMG2MODEL if arm.get(ch, 0.0) > min_arm_m]
