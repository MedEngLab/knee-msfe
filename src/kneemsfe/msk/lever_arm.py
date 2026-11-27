"""Knee-extensor lever arm: model curve and the effective lever arm implied by measured data.

Effective lever arm r_eff = extension moment / axial contact force carried by the extensors. In the
model: vasti moment arm about the knee coordinate (OpenSim computeMomentArm, coupled patella included)
divided by the axial factor c (cosine between the patellar-tendon segment acting on the tibia and the
tibial long axis), so that r_eff,model = r / c is directly comparable with measured moment / measured
axial force.

Dynamometer (Biodex) trials of the Grand Challenge strength data: knee torque and implant force at 120 Hz;
both files carry a filtered vastus lateralis channel for synchronization. Measured r_eff = extension
torque / implant axial force during extension efforts. Hamstring co-contraction adds axial force without
extension moment, so the measured value is a lower bound on the extensor lever arm. Data quality varies
between trials (synchronization, implant offsets), hence explicit, pre-set acceptance rules (ACCEPT).
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from kneemsfe.gc.subjects import LB_TO_N

ACCEPT = {"sync_r": 0.8,             # vastus lateralis channels, implant vs dynamometer file, after alignment
          # plus: the implant rest offset must be measurable (>= 20 samples with |torque| < 2 N m and low EMG)
          "coupling_r": 0.5,         # corr(axial force, extension torque) over samples with extension torque >= 0
          "max_offset_frac": 0.3,    # |rest offset| / median effort force
          "effort_frac": 0.5}        # effort samples: extension torque >= this fraction of its maximum
MAX_LAG_S = 5.0


# ---------------------------------------------------------------------------------------- model
def model_curve(model_file: str | Path, side: str, hip_flexion_deg: float = 80.0,
                knee_deg=np.arange(0, 121, 5)) -> pd.DataFrame:
    import opensim as osim
    from kneemsfe.msk.decompose import DISTAL, axial_contributions
    m = osim.Model(str(model_file))
    s = m.initSystem()
    child = m.getJointSet().get(f"knee_{side}").getChildFrame().findBaseFrame()
    D = {child.getName()} | {f"{b}_{side}" for b in DISTAL}
    cs = m.getCoordinateSet()
    cs.get(f"hip_flexion_{side}").setValue(s, np.deg2rad(hip_flexion_deg), False)
    kc = cs.get(f"knee_angle_{side}")
    rows = []
    for k in knee_deg:
        kc.setValue(s, -np.deg2rad(float(k)), False)
        m.assemble(s)
        m.realizePosition(s)
        names = [f"{v}_{side}" for v in ("vas_med", "vas_lat", "vas_int")]
        r = float(np.mean([m.getMuscles().get(n).getGeometryPath().computeMomentArm(s, kc) for n in names]))
        c = float(np.mean(list(axial_contributions(m, s, child, D, {n: 1.0 for n in names}, side).values())))
        rows.append({"knee_flexion_deg": float(k), "vasti_moment_arm_mm": 1000 * r, "axial_factor": c,
                     "effective_lever_arm_mm": 1000 * r / c})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------- data
def _csv(z: zipfile.ZipFile, suffix: str) -> pd.DataFrame | None:
    n = [x for x in z.namelist() if x.endswith(suffix) and "__MACOSX" not in x]
    if not n:
        return None
    return pd.read_csv(io.BytesIO(z.read(n[0])), header=None, skiprows=1).dropna(axis=1, how="all")


def strength_trials(zip_path: str | Path) -> list[str]:
    z = zipfile.ZipFile(zip_path)
    return sorted({Path(n).name[:-len("_biodex.csv")] for n in z.namelist() if n.endswith("_biodex.csv")})


def read_trial(zip_path: str | Path, trial: str, implant: str) -> dict:
    """Dynamometer and implant data of one strength trial (implant on its own time base, not yet aligned).
    Implant columns by position, as in the gait files: eTibia6 Fx Fy Fz Tx Ty Tz (lb, in-lb), then the
    synchronization channels, the last being the filtered vastus lateralis EMG; eKnee4 PM AM AL PL (lb).
    (The DM files are headed PM, AM, AL, PL, GON, Filtered VasLat but hold eight eTibia values per row.)"""
    z = zipfile.ZipFile(zip_path)
    b = pd.read_csv(io.BytesIO(z.read([n for n in z.namelist() if n.endswith(f"{trial}_biodex.csv")][0])), index_col=False)
    b.columns = [c.strip() for c in b.columns]
    k = _csv(z, f"{trial}_knee_forces.csv")
    axial = (k.iloc[:, 1:5].sum(axis=1) if implant == "eKnee4" else k.iloc[:, 3]).to_numpy(float) * LB_TO_N
    return {"t": b["time(sec)"].to_numpy(float), "knee_deg": b["knee flexion (deg)"].to_numpy(float),
            "torque": b["knee torque (Nm)"].to_numpy(float), "vl": b.iloc[:, -1].to_numpy(float),
            "t_imp": k.iloc[:, 0].to_numpy(float), "axial_imp": axial, "vl_imp": k.iloc[:, -1].to_numpy(float)}


def best_lag(a: np.ndarray, b: np.ndarray, dt: float, max_lag_s: float = MAX_LAG_S) -> tuple[float, float]:
    """Shift (s) to add to b's time so that b matches a; returns (lag, r at that lag)."""
    a = (a - a.mean()) / (a.std() or 1)
    b = (b - b.mean()) / (b.std() or 1)
    best, rb = 0, -2.0
    for L in range(-int(max_lag_s / dt), int(max_lag_s / dt) + 1):
        x, y = (a[L:], b[:len(b) - L]) if L >= 0 else (a[:L], b[-L:])
        if len(x) > 50:
            r = float(np.corrcoef(x, y)[0, 1])
            if r > rb:
                best, rb = L, r
    return best * dt, rb


def analyze_trial(d: dict, bins=np.arange(0, 121, 10)) -> tuple[dict, pd.DataFrame]:
    t = d["t"]
    dt = float(np.median(np.diff(t)))
    vl_imp0 = np.interp(t, d["t_imp"], d["vl_imp"])
    lag, r_sync = best_lag(d["vl"], vl_imp0, dt)
    F = np.interp(t, d["t_imp"] + lag, d["axial_imp"])
    sign = float(np.sign(np.corrcoef(d["torque"], d["vl"])[0, 1]) or 1.0)
    ext = sign * d["torque"]
    rest = (np.abs(d["torque"]) < 2.0) & (d["vl"] <= np.percentile(d["vl"], 30))
    offset = float(np.median(F[rest])) if rest.sum() >= 20 else float("nan")
    pos = ext >= 0
    coupling = float(np.corrcoef(F[pos], ext[pos])[0, 1]) if pos.sum() > 20 else float("nan")
    eff = ext >= ACCEPT["effort_frac"] * ext.max()
    Fe = F[eff]
    reasons = []
    if r_sync < ACCEPT["sync_r"]:
        reasons.append(f"synchronization r {r_sync:.2f} < {ACCEPT['sync_r']}")
    if not np.isfinite(coupling) or coupling < ACCEPT["coupling_r"]:
        reasons.append(f"force-torque coupling r {coupling:.2f} < {ACCEPT['coupling_r']}")
    if not np.isfinite(offset):
        reasons.append("rest offset not measurable (no rest period): implant baseline unverified")
    elif abs(offset) > ACCEPT["max_offset_frac"] * np.median(Fe):
        reasons.append(f"rest offset {offset:.0f} N > {ACCEPT['max_offset_frac']:.0%} of effort force")
    summary = {"lag_s": lag, "sync_r": r_sync, "extension_sign": sign, "max_extension_torque_Nm": float(ext.max()),
               "rest_offset_N": offset, "coupling_r": coupling, "effort_samples": int(eff.sum()),
               "accepted": not reasons, "reasons": "; ".join(reasons)}
    rows = []
    kd = d["knee_deg"]
    for lo, hi in zip(bins[:-1], bins[1:]):
        sel = eff & (kd >= lo) & (kd < hi) & (F > 0)
        if sel.sum() < 20:                                  # at least 1/6 s of effort in the bin
            continue
        r_raw = ext[sel] / F[sel]
        Fo = F[sel] - (offset if np.isfinite(offset) else 0.0)
        r_off = ext[sel][Fo > 0] / Fo[Fo > 0]
        rows.append({"knee_bin_deg": f"{lo}-{hi}", "knee_flexion_deg": float(np.median(kd[sel])), "samples": int(sel.sum()),
                     "extension_torque_Nm": float(np.median(ext[sel])), "axial_force_N": float(np.median(F[sel])),
                     "implied_lever_arm_mm": 1000 * float(np.median(r_raw)),
                     "implied_lever_arm_offset_corrected_mm": 1000 * float(np.median(r_off)) if len(r_off) else float("nan")})
    return summary, pd.DataFrame(rows)
