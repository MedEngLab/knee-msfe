"""Instrumented-implant loads: SI units, total and medial/lateral contact force.

eKnee4 (JW): four uniaxial load cells in lb (PM, AM, AL, PL). Total axial force is their
sum; medial/lateral follow Zhao et al. (2007) as given in the competition README.
eTibia6 (SC, PS, DM): Fx, Fy, Fz in lb and Tx, Ty, Tz in in-lb, in the tray frame
('eTibia Coordinate System.pdf': x lateral for a left implant, medial for a right implant;
y anterior; z inferior, +Fz = compression). Medial/lateral follow the README regressions
F = a*Fx + b*Fz + c*Ty with F in N and T in N mm.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .subjects import INLB_TO_NMM, LB_TO_N, GCSubject


def implant_loads(df: pd.DataFrame, subj: GCSubject, variant: str = "") -> pd.DataFrame:
    """Raw knee_forces table -> time, components in N / N mm, total, medial, lateral (N).

    variant "_id" selects the reduced regression where the README provides one (PS).
    """
    t = df.iloc[:, 0].to_numpy(float)
    out = {"time": t}
    if subj.implant == "eKnee4":
        cells = {c: df[c].to_numpy(float) * LB_TO_N for c in subj.implant_cols}
        r = subj.ml_regression
        med = r["c1"] * cells["AM"] + r["c2"] * cells["PM"] + r["c3"] * cells["AL"] + r["c4"] * cells["PL"]
        lat = (1 - r["c1"]) * cells["AM"] + (1 - r["c2"]) * cells["PM"] + (1 - r["c3"]) * cells["AL"] \
            + (1 - r["c4"]) * cells["PL"]
        out.update({f"{c}_N": v for c, v in cells.items()})
        out["total_N"] = sum(cells.values())
    else:
        F = df[["Fx", "Fy", "Fz"]].to_numpy(float) * LB_TO_N
        T = df[["Tx", "Ty", "Tz"]].to_numpy(float) * INLB_TO_NMM
        for i, a in enumerate("xyz"):
            out[f"F{a}_N"] = F[:, i]
        for i, a in enumerate("xyz"):
            out[f"T{a}_Nmm"] = T[:, i]
        out["total_N"] = F[:, 2]                       # axial (compressive) force
        out["resultant_N"] = np.linalg.norm(F, axis=1)
        a, b, c = subj.ml_regression[f"med{variant}"]
        med = a * F[:, 0] + b * F[:, 2] + c * T[:, 1]
        a, b, c = subj.ml_regression[f"lat{variant}"]
        lat = a * F[:, 0] + b * F[:, 2] + c * T[:, 1]
    out["medial_N"] = med
    out["lateral_N"] = lat
    return pd.DataFrame(out)
