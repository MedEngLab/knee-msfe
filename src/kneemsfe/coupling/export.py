"""Build KneeLoadCase lists from CAMS-Knee measurements or OpenSim joint reactions."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..cams.implant import plateau_center_of_pressure, split_medial_lateral
from .schema import Compartment, KneeLoadCase, jwi_to_tib, opensim_to_tib


def stance_keypoints(t: np.ndarray, axial: np.ndarray, t_on: float, t_off: float) -> dict[str, float]:
    """Times of first peak, mid-stance valley and second peak of the axial force in stance."""
    m = (t >= t_on) & (t <= t_off)
    ts, fs = t[m], np.abs(axial[m])
    if len(ts) < 5:
        raise ValueError("too few samples in stance")
    half = len(ts) // 2
    i1 = int(np.argmax(fs[:half]))
    i2 = half + int(np.argmax(fs[half:]))
    iv = i1 + int(np.argmin(fs[i1:i2 + 1])) if i2 > i1 else i1
    return {"first_peak": float(ts[i1]), "midstance": float(ts[iv]), "second_peak": float(ts[i2])}


def cases_from_cams(implant: pd.DataFrame, times: dict[str, float], *, subject: str, side: str, trial: str,
                    x_medial_mm: float | None = None, x_lateral_mm: float | None = None,
                    force_sign: float = 1.0, t_on: float | None = None, t_off: float | None = None) -> list[KneeLoadCase]:
    """Measured implant loads at given instants -> load cases in TIB (origin: CSJWI_TIB).

    force_sign = -1 flips F and M if the data report the force exerted by the tibia on the
    femur rather than the force on the tibia (confirm on the first file: during stance the
    axial force on the tibia points distally, i.e. negative TIB y).
    """
    t = implant["time"].to_numpy()
    F = force_sign * implant[["Fx", "Fy", "Fz"]].to_numpy(float)
    M = force_sign * implant[["Mx", "My", "Mz"]].to_numpy(float)
    cases = []
    for label, tq in times.items():
        Fi = np.array([np.interp(tq, t, F[:, j]) for j in range(3)])
        Mi = np.array([np.interp(tq, t, M[:, j]) for j in range(3)])
        Ft, Mt = jwi_to_tib(Fi, Mi)
        comps = {}
        cx, cy = plateau_center_of_pressure(Fi[None], Mi[None])
        if x_medial_mm is not None and x_lateral_mm is not None and np.isfinite(cx[0]):
            fm, fl = split_medial_lateral(1.0, cx[0], x_medial_mm, x_lateral_mm)
            # JWI x (lateral) -> TIB z; JWI y (anterior) -> TIB x
            comps["medial"] = Compartment((Ft * fm).tolist(), [float(cy[0]), 0.0, float(x_medial_mm)])
            comps["lateral"] = Compartment((Ft * fl).tolist(), [float(cy[0]), 0.0, float(x_lateral_mm)])
        pct = None
        if t_on is not None and t_off is not None:
            pct = float(100.0 * (tq - t_on) / (t_off - t_on))
        cases.append(KneeLoadCase(
            case_id=f"{subject}_{trial}_{label}", subject=subject, side=side, trial=trial,
            source="cams-measured", time_s=float(tq), force_N=Ft.tolist(), moment_Nm=Mt.tolist(),
            stance_pct=pct, compartments=comps,
            notes="CSJWI_TIB origin; compartments by two-point lever split of measured CoP" if comps else "",
        ))
    return cases


def cases_from_jra(jra: dict[str, pd.DataFrame], times: dict[str, float], *, subject: str, side: str,
                   trial: str, total_joint: str, medial_joint: str | None = None, lateral_joint: str | None = None,
                   t_on: float | None = None, t_off: float | None = None) -> list[KneeLoadCase]:
    """OpenSim JointReaction output (on child, in child frame) -> load cases in TIB.

    jra: {joint_name: DataFrame(time, fx, fy, fz, mx, my, mz, px, py, pz)} from msk.runner.jra_columns.
    Points px..pz (m) are the reaction application points in the child frame.
    """
    cases = []
    for label, tq in times.items():
        def at(j):
            df = jra[j]
            vals = {c: float(np.interp(tq, df["time"], df[c])) for c in df.columns if c != "time"}
            F = np.array([vals["fx"], vals["fy"], vals["fz"]])
            M = np.array([vals["mx"], vals["my"], vals["mz"]])
            P = np.array([vals.get("px", 0.0), vals.get("py", 0.0), vals.get("pz", 0.0)])
            Ft, Mt = opensim_to_tib(F, M, side)
            Pt = P.copy()
            if side.lower() == "left":
                Pt[2] = -Pt[2]
            return Ft, Mt, Pt * 1e3
        Ft, Mt, Pt = at(total_joint)
        comps = {}
        if medial_joint and lateral_joint:
            for name, j in (("medial", medial_joint), ("lateral", lateral_joint)):
                Fc, _, Pc = at(j)
                comps[name] = Compartment(Fc.tolist(), Pc.tolist())
        pct = None
        if t_on is not None and t_off is not None:
            pct = float(100.0 * (tq - t_on) / (t_off - t_on))
        cases.append(KneeLoadCase(
            case_id=f"{subject}_{trial}_{label}", subject=subject, side=side, trial=trial,
            source="opensim-jra", time_s=float(tq), force_N=Ft.tolist(), moment_Nm=Mt.tolist(),
            moment_ref_mm=Pt.tolist(), stance_pct=pct, compartments=comps,
        ))
    return cases
