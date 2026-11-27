"""University of Denver open knee datasets.

Living Kinematics of the Knee (digitalcommons.du.edu/living_kinematics_knee):
  8 knees (4 F, 4 M), 56-81 years; high-speed stereo radiography during seated knee
  extension, lunge and chair rise; CSV per subject with 18 kinematic quantities
  (tibiofemoral, patellofemoral and patella-tibia 6-DOF) versus tibial flexion angle.
  CC BY-NC 4.0. Kefala et al., Med Sci Sports Exerc 2017.
  Use: plausibility envelopes for 6-DOF knee kinematics of older adults (OpenSim-JAM /
  COMAK and FE secondary kinematics), not force validation (no loads or geometry).

Natural Knee Data (digitalcommons.du.edu/natural_knee_data):
  7 cadaveric knees (5 donors); CT and MRI, STL reconstructions, probed ligament
  attachments, laxity (intact and cruciate-resected) and quadriceps-driven knee extension
  data (CSV/Excel), sample Abaqus/Explicit models. Non-commercial; cite Harris et al.
  J Biomech Eng 2016 (laxity) and Ali et al. J Biomech 2016 (extension); DU co-authorship
  where applicable. Use: ligament calibration and FE validation, cross-code comparison.

The column layout of the files was not available when this was written; the readers
detect columns by name and report what they found (scripts/05_inspect_table.py).
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

_FLEX_RE = re.compile(r"flex", re.IGNORECASE)


def read_table(path: str | Path, sheet=0) -> pd.DataFrame:
    """CSV or Excel to a numeric DataFrame (non-numeric columns dropped, header row detected)."""
    path = Path(path)
    if path.suffix.lower() in (".xls", ".xlsx"):
        df = pd.read_excel(path, sheet_name=sheet)
    else:
        df = pd.read_csv(path, sep=None, engine="python")
    df.columns = [str(c).strip() for c in df.columns]
    num = df.apply(pd.to_numeric, errors="coerce")
    first_numeric = num.notna().any(axis=1).idxmax()
    return num.loc[first_numeric:].dropna(axis=1, how="all").reset_index(drop=True)


def describe(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"n": df.notna().sum(), "min": df.min(), "max": df.max(), "mean": df.mean()})


def flexion_column(df: pd.DataFrame, name: str | None = None) -> str:
    if name:
        return name
    hits = [c for c in df.columns if _FLEX_RE.search(c)]
    if not hits:
        raise KeyError("no column containing 'flex'; pass the flexion column name explicitly")
    return hits[0]


def envelope(subjects: dict[str, pd.DataFrame], y_cols: list[str], x_col: str | None = None,
             bin_width: float = 5.0) -> pd.DataFrame:
    """Across-subject envelope of y(x): within-subject bin means, then mean, SD, min, max across subjects.

    Subjects contribute one value per bin, so subjects with more samples are not over-weighted.
    """
    per_subject = []
    for sid, df in subjects.items():
        xc = flexion_column(df, x_col)
        b = (np.floor(df[xc] / bin_width) + 0.5) * bin_width
        g = df.assign(_bin=b).groupby("_bin")[y_cols].mean()
        g["subject"] = sid
        per_subject.append(g.reset_index())
    allb = pd.concat(per_subject)
    agg = allb.groupby("_bin")[y_cols].agg(["mean", "std", "min", "max", "count"])
    agg.index.name = "flexion_bin_deg"
    return agg


def within_envelope(pred_x: np.ndarray, pred_y: np.ndarray, env: pd.DataFrame, y_col: str, k_sd: float = 2.0) -> float:
    """Fraction of predicted samples inside mean +/- k_sd SD of the envelope (interpolated in flexion)."""
    x = env.index.to_numpy(float)
    m = env[(y_col, "mean")].to_numpy()
    s = env[(y_col, "std")].fillna(0).to_numpy()
    ok = np.isfinite(m)
    mi = np.interp(pred_x, x[ok], m[ok])
    si = np.interp(pred_x, x[ok], s[ok])
    inside = np.abs(np.asarray(pred_y) - mi) <= k_sd * si
    return float(np.mean(inside))
