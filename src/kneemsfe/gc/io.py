"""Readers for Grand Challenge synchronized files.

Quirks handled: classic-Mac CR line endings (some eKnee files), trailing commas on every
data row (pandas would otherwise use the first column as index), tab-separated TRC with
blank marker-name cells, NaN-free but possibly empty trailing rows.
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd


def read_csv(path: str | Path) -> pd.DataFrame:
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n").decode("latin1")
    df = pd.read_csv(io.StringIO(raw), index_col=False)
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
    df.columns = [str(c).strip() for c in df.columns]
    return df.dropna(how="all").reset_index(drop=True)


def read_trc(path: str | Path):
    """(time s, {marker: (N,3) mm}, rate Hz) from a TRC file (lab frame as recorded).

    Samples at exactly (0, 0, 0) are set to NaN: several static trials store markers that were
    not recorded as zeros (e.g. knee and ankle markers in DM_static_overground1).
    """
    lines = Path(path).read_text(errors="replace").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    head = lines[2].split("\t")
    rate = float(head[0])
    names = [m.strip() for m in lines[3].split("\t")[2:] if m.strip()]
    rows = [r for r in lines[5:] if r.strip()]
    ncol = 2 + 3 * len(names)
    data = np.full((len(rows), ncol), np.nan)
    for i, r in enumerate(rows):
        vals = r.split("\t")[:ncol]
        data[i, :len(vals)] = [float(v) if v.strip() else np.nan for v in vals]
    t = data[:, 1]
    out = {}
    for k, n in enumerate(names):
        x = data[:, 2 + 3 * k:5 + 3 * k].copy()
        x[np.all(np.abs(x) < 1e-9, axis=1)] = np.nan   # (0, 0, 0) marks a missing marker in these exports
        out[n] = x
    return t, out, rate


def read_grf(path: str | Path) -> tuple[np.ndarray, dict[int, dict]]:
    """Force plates: (time, {k: {"F": (N,3) N, "COP": (N,3) mm, "Tz": (N,) N m}}), lab frame.

    Forces are reaction forces on the subject (README). Tz units are not stated in the
    documentation; magnitudes (< 20 during gait and chair rise) are consistent with N m.
    """
    df = read_csv(path)
    t = df.iloc[:, 0].to_numpy(float)
    plates = {}
    k = 1
    while f"Fz{k}" in df.columns:
        plates[k] = {"F": df[[f"Fx{k}", f"Fy{k}", f"Fz{k}"]].to_numpy(float),
                     "COP": df[[f"COPx{k}", f"COPy{k}", f"COPz{k}"]].to_numpy(float),
                     "Tz": df[f"Tz{k}"].to_numpy(float)}
        k += 1
    return t, plates


def find_trial_files(root: str | Path, trial: str) -> dict[str, Path]:
    """Locate <trial>_new.trc, <trial>_grf.csv (or _grf_filt.csv), <trial>_knee_forces.csv under root."""
    root = Path(root)
    out = {}
    for key, pats in {"trc": [f"{trial}_new.trc"], "grf": [f"{trial}_grf.csv", f"{trial}_grf_filt.csv"],
                      "knee": [f"{trial}_knee_forces.csv"], "emg": [f"{trial}_emg.csv"]}.items():
        for pat in pats:
            hits = [p for p in root.rglob(pat) if "__MACOSX" not in p.parts]
            if hits:
                out[key] = hits[0]
                break
    return out


def list_trials(root: str | Path) -> pd.DataFrame:
    """One row per trial with a TRC file: category folder and which data streams exist."""
    rows = []
    for trc in sorted(Path(root).rglob("*_new.trc")):
        if "__MACOSX" in trc.parts:
            continue
        name = trc.name[:-len("_new.trc")]
        cat = next((p for p in trc.parts if p.endswith("Trials")), "")
        f = find_trial_files(trc.parents[1], name)
        rows.append({"trial": name, "category": cat, "grf": "grf" in f, "knee_forces": "knee" in f,
                     "emg": "emg" in f})
    return pd.DataFrame(rows)
