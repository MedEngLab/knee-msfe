"""Decomposition of the predicted total tibiofemoral contact force into muscle contributions.

Distal subsystem D = the bodies outboard of the knee joint (tibial side and foot). For a muscle whose
path crosses from a proximal body into D, the force on D acts at the first path point in D, directed
toward the adjacent proximal point; its component along the y axis of the knee child frame (tibial long
axis) adds to compression. Compression C = -R_y, with R the joint reaction on the child body expressed
in the child frame (JRA). Remainder = C - sum of muscle components: inter-segmental load (external
loads, gravity and inertia of the distal segments) plus constraint and reserve terms. Kinematics: IK
low-pass filtered (IIR) and spline-fitted as in AnalyzeTool.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from kneemsfe.osimio.tables import read_storage

GROUPS = {
    "quadriceps": ("rect_fem", "vas_med", "vas_int", "vas_lat"),
    "hamstrings": ("semimem", "semiten", "bifemlh", "bifemsh"),
    "gastrocnemius": ("med_gas", "lat_gas"),
    "other": ("sar", "grac", "tfl"),
}
DISTAL = ("med_cond", "lat_cond", "tibial_plat", "tibia", "talus", "calcn", "toes")


def _model(opensim_dir: Path, side: str):
    import opensim as osim
    m = osim.Model(str(opensim_dir / "scaled.osim"))
    s = m.initSystem()
    child = m.getJointSet().get(f"knee_{side}").getChildFrame().findBaseFrame()
    D = {child.getName()} | {f"{b}_{side}" for b in DISTAL}
    return m, s, child, D


def _splines(ik_mot: Path, cutoff_hz: float):
    import opensim as osim
    st = osim.Storage(str(ik_mot))
    st.pad(st.getSize() // 2)
    if cutoff_hz > 0:
        st.lowpassIIR(cutoff_hz)
    return osim.GCVSplineSet(5, st), st.isInDegrees()


def set_pose(m, s, spl, in_degrees: bool, t: float):
    import opensim as osim
    cs = m.getCoordinateSet()
    tv = osim.Vector(1, t)
    for j in range(cs.getSize()):
        c = cs.get(j)
        if c.isConstrained(s) or not spl.contains(c.getName()):
            continue
        v = spl.get(c.getName()).calcValue(tv)
        c.setValue(s, np.deg2rad(v) if (in_degrees and c.getMotionType() == 1) else v, False)
    m.assemble(s)
    m.realizePosition(s)


def axial_contributions(m, s, child, D, forces: dict[str, float], side: str) -> dict[str, float]:
    """{muscle: axial component (N) of its force on the distal subsystem} for the implanted-side muscles."""
    Rg = child.getTransformInGround(s).R()
    y = np.array([Rg.get(r, 1) for r in range(3)])
    out = {}
    for i in range(m.getMuscles().getSize()):
        mu = m.getMuscles().get(i)
        name = mu.getName()
        if not name.endswith(f"_{side}") or name not in forces:
            continue
        path = mu.getGeometryPath().getCurrentPath(s)
        pts = [path.get(k) for k in range(path.getSize())]
        inD = [p.getParentFrame().findBaseFrame().getName() in D for p in pts]
        c = 0.0
        for k in range(len(pts) - 1):
            if inD[k] != inD[k + 1]:
                pd_, pp = (pts[k + 1], pts[k]) if inD[k + 1] else (pts[k], pts[k + 1])
                a = np.array(pd_.getLocationInGround(s).to_numpy())
                b = np.array(pp.getLocationInGround(s).to_numpy())
                c += forces[name] * float((b - a) @ y / np.linalg.norm(b - a))
        if c:
            out[name] = c
    return out


def decompose_trial(work_dir: str | Path, trial: str, side: str, body_mass_kg: float, cutoff_hz: float = 6.0,
                    model=None) -> list[dict]:
    """Rows for the predicted peaks in the first and second half of the comparison interval."""
    wd = Path(work_dir)
    od = wd / "opensim"
    bw = body_mass_kg * 9.81
    m, s, child, D = model or _model(od, side)
    qc = json.loads((od / f"qc_{trial}.json").read_text())
    t0, t1 = qc["analysis_window"]["normalization_interval"]
    cf = pd.read_csv(wd / "validation" / f"{trial}_contact_force.csv")
    F = read_storage(next((od / f"so_{trial}").glob("*StaticOptimization_force.sto")))
    A = read_storage(next((od / f"so_{trial}").glob("*StaticOptimization_activation.sto")))
    jr = read_storage(next((od / f"jra_{trial}").glob("*ReactionLoads*.sto")))
    col = [c for c in jr.columns if c.startswith(f"knee_{side}_on_") and c.endswith("_fy")][0]
    idd = read_storage(next((od / f"id_{trial}").glob("*_id.sto")))
    spl, deg = _splines(od / f"{trial}_ik.mot", cutoff_hz)
    half = len(cf) // 2
    rows = []
    for lab, sl in (("peak1", slice(0, half)), ("peak2", slice(half, len(cf)))):
        k = cf.total_axial_predicted_N.iloc[sl].idxmax()
        t = t0 + cf.pct.iloc[k] / 100 * (t1 - t0)
        i = int((F.time - t).abs().idxmin())
        tf = float(F.time.iloc[i])
        set_pose(m, s, spl, deg, tf)
        contrib = axial_contributions(m, s, child, D, {c: float(F[c].iloc[i]) for c in F.columns if c != "time"}, side)
        C = -float(jr[col].iloc[(jr.time - tf).abs().idxmin()])
        grp = {g: sum(v for n, v in contrib.items() if n.rsplit("_", 1)[0] in names) / bw for g, names in GROUPS.items()}
        kc = m.getCoordinateSet().get(f"knee_angle_{side}")
        vas = [m.getMuscles().get(f"{v}_{side}").getGeometryPath().computeMomentArm(s, kc) for v in ("vas_med", "vas_lat", "vas_int")]
        j = int((idd.time - tf).abs().idxmin())
        rows.append({"trial": trial, "event": lab, "time": tf, "pct": float(cf.pct.iloc[k]),
                     "predicted_BW": float(cf.total_axial_predicted_N.iloc[k]) / bw,
                     "measured_peak_BW": float(cf.total_axial_measured_N.iloc[sl].max()) / bw,
                     "jra_compression_BW": C / bw, **grp,
                     "ungrouped": (sum(contrib.values()) / bw) - sum(grp.values()),
                     "remainder": C / bw - sum(contrib.values()) / bw,
                     "knee_flexion_deg": -float(np.rad2deg(kc.getValue(s))),
                     "knee_moment_Nm_per_N": float(idd[f"knee_angle_{side}_moment"].iloc[j]) / bw,
                     "vasti_moment_arm_mm": 1000 * float(np.mean(vas)),
                     "vasti_force_BW": sum(float(F[f"{v}_{side}"].iloc[i]) for v in ("vas_med", "vas_lat", "vas_int")) / bw,
                     "rect_fem_force_BW": float(F[f"rect_fem_{side}"].iloc[i]) / bw,
                     "gastrocnemius_force_BW": float(F[f"med_gas_{side}"].iloc[i] + F[f"lat_gas_{side}"].iloc[i]) / bw,
                     "soleus_force_BW": float(F[f"soleus_{side}"].iloc[i]) / bw,
                     "saturated": ";".join(sorted(c.rsplit("_", 1)[0] for c in A.columns if c.endswith(f"_{side}")
                                                  and not c.startswith("reserve") and A[c].iloc[i] >= 0.99))})
    return rows
