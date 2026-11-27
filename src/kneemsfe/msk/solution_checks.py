"""Checks of an OpenSim solution before its joint loads are interpreted (numpy/pandas only).

Residual thresholds as stated in Hicks et al. (2015), J Biomech Eng 137:020905, Sec. 3.1.3:
  residual forces   5 % or less (peak and RMS) of the measured net external force magnitude
  residual moments  less than 1 % of COM height x net external force magnitude
Reserve torques: < 5 % (peak and RMS) of the net joint moment. This is a project convention,
not a Hicks et al. (2015) threshold; that paper gives none for reserve actuators.

1. Static optimization convergence: optimizer failures and constraint violation per frame, parsed
   from the step log written by msk.runner.run_tool (logs/so_<trial>.log). A frame counts as
   unsolved when its constraint violation exceeds `cv_tol`; an optimizer warning with a small
   constraint violation is a frame that met the moment constraints but stopped before the
   optimality tolerance.
2. Muscle saturation and reserves of the implanted leg inside the analysis window.
3. Pelvis residuals where they are interpretable: gait, windows in which every foot on the ground
   is on a force plate; chair rise, the seat-unloaded window.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from ..osimio.tables import read_storage

KNEE_MUSCLES = ("rect_fem", "vas_med", "vas_int", "vas_lat", "bifemlh", "bifemsh", "semimem", "semiten",
                "sar", "grac", "tfl", "med_gas", "lat_gas")
LEG_COORDS = ("hip_flexion", "hip_adduction", "hip_rotation", "knee_angle", "ankle_angle", "subtalar_angle",
              "mtp_angle")
G = 9.81


def _one(folder: Path, pattern: str) -> Path:
    hits = sorted(Path(folder).glob(pattern))
    if not hits:
        raise FileNotFoundError(f"no {pattern} in {folder}")
    return hits[-1]


def _mask(t: np.ndarray, windows) -> np.ndarray:
    m = np.zeros(len(t), bool)
    for a, b in windows:
        m |= (t >= a) & (t <= b)
    return m


def _rms(x) -> float:
    x = np.asarray(x, float)
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else float("nan")


def parse_so_log(log_path: str | Path, cv_tol: float = 1e-3) -> dict:
    """Optimizer failures and constraint violations from a static optimization log."""
    text = Path(log_path).read_text(errors="replace")
    rows = [(float(a), float(b), float(c)) for a, b, c in re.findall(
        r"time = ([\d.eE+-]+) Performance = ([\d.eE+-]+) Constraint violation = ([\d.eE+-]+)", text)]
    t = np.array([r[0] for r in rows])
    cv = np.array([r[2] for r in rows])
    fails = re.findall(r"Optimizer failed: ([^\n]*)", text)
    bad = cv > cv_tol
    return {"frames": len(rows), "optimizer_warnings": len(fails),
            "warning_types": sorted({re.sub(r"\s*\(status.*", "", f).strip() for f in fails}),
            "max_constraint_violation": float(cv.max()) if len(cv) else float("nan"),
            "unsolved_frames": int(bad.sum()), "unsolved_times": [float(x) for x in t[bad]],
            "cv_tol": cv_tol}


def checks(work_dir: str | Path, trial: str, side: str, mass_kg: float, sat_level: float = 0.95,
           edge_margin_s: float = 0.1) -> dict:
    """All three checks for one trial. side: implanted side ("left" | "right").

    edge_margin_s trims each both-feet-on-plates window at both ends: the marker-based contact
    rule detects an off-plate heel strike some tens of milliseconds late, which otherwise shows
    up as a residual spike at the window edge.
    """
    wd = Path(work_dir)
    osd, inp = wd / "opensim", wd / "opensim_inputs"
    s = side[0]
    bw = mass_kg * G
    meta = json.loads((inp / f"{trial}_meta.json").read_text())
    out = {"trial": trial, "side": side}

    force = read_storage(_one(osd / f"so_{trial}", "*StaticOptimization_force.sto"))
    act = read_storage(_one(osd / f"so_{trial}", "*StaticOptimization_activation.sto"))
    idd = read_storage(_one(osd / f"id_{trial}", "*_id.sto"))
    grf = read_storage(inp / f"{trial}_grf.mot")
    ik = read_storage(osd / f"{trial}_ik.mot")
    t0, t1 = float(force.time.iloc[0]), float(force.time.iloc[-1])
    out["window"] = [t0, t1]

    # 1) convergence
    log = osd / "logs" / f"so_{trial}.log"
    out["convergence"] = parse_so_log(log) if log.exists() else {"log": "not available (run 02 with this version)"}

    # 2) saturation and reserves, implanted leg, analysis window
    mus = [c for c in act.columns if c.endswith(f"_{s}") and not c.startswith("reserve_")]
    amax = act[mus].max()
    frac = (act[mus] >= sat_level).mean()
    sat = {m: {"max": round(float(amax[m]), 3), "fraction_of_window": round(float(frac[m]), 3)}
           for m in mus if amax[m] >= sat_level}
    out["saturated_muscles"] = sat
    out["knee_muscles_max_activation"] = {m: round(float(amax[f"{m}_{s}"]), 3) for m in KNEE_MUSCLES
                                          if f"{m}_{s}" in amax}
    out["knee_muscles_saturated"] = sorted(m for m, v in out["knee_muscles_max_activation"].items() if v >= sat_level)
    tid = idd.time.to_numpy()
    res = {}
    for c in LEG_COORDS:
        rc, mc = f"reserve_{c}_{s}", f"{c}_{s}_moment"
        if rc not in force or mc not in idd:
            continue
        r = force[rc].to_numpy()
        m = np.interp(force.time.to_numpy(), tid, idd[mc].to_numpy())
        pk_m, rms_m = float(np.abs(m).max()), _rms(m)
        res[c] = {"peak_Nm": round(float(np.abs(r).max()), 3), "rms_Nm": round(_rms(r), 3),
                  "net_moment_peak_Nm": round(pk_m, 1),
                  "peak_pct": round(100 * float(np.abs(r).max()) / pk_m, 2) if pk_m > 1 else None,
                  "rms_pct": round(100 * _rms(r) / rms_m, 2) if rms_m > 1 else None}
    out["reserves"] = res
    out["reserves_ok"] = all((v["peak_pct"] is None or v["peak_pct"] < 5) and
                             (v["rms_pct"] is None or v["rms_pct"] < 5) for v in res.values())

    # 3) pelvis residuals
    seat = (meta.get("seat") or {}).get("seat_unloaded")
    windows = [w for w in seat if w[0] >= t0 - 1e-6 and w[1] <= t1 + 1e-6] or [[t0, t1]] if seat \
        else meta["grf_coverage"]["both"]
    if not seat:
        windows = [[a + edge_margin_s, b - edge_margin_s] for a, b in windows if b - a > 2 * edge_margin_s]
    kind = "seat unloaded" if seat else f"both feet on force plates, edges trimmed by {edge_margin_s} s"
    tg = grf.time.to_numpy()
    fext = np.linalg.norm(np.column_stack([grf[f"ground_force_l_v{a}"] + grf[f"ground_force_r_v{a}"] for a in "xyz"]), axis=1)
    fext_id = np.interp(tid, tg, fext)
    rf = np.linalg.norm(idd[["pelvis_tx_force", "pelvis_ty_force", "pelvis_tz_force"]].to_numpy(), axis=1)
    rm = np.linalg.norm(idd[["pelvis_tilt_moment", "pelvis_list_moment", "pelvis_rotation_moment"]].to_numpy(), axis=1)
    com_h = float(np.interp(tid, ik.time.to_numpy(), ik["pelvis_ty"].to_numpy()).mean())   # pelvis height as COM-height proxy

    def resid(mask):
        if not mask.any():
            return None
        fpk = float(fext_id[mask].max())
        return {"duration_s": round(float(mask.sum() * np.median(np.diff(tid))), 3),
                "net_external_force_peak_N": round(fpk, 1),
                "force_peak_N": round(float(rf[mask].max()), 1), "force_rms_N": round(_rms(rf[mask]), 1),
                "force_peak_pct": round(100 * float(rf[mask].max()) / fpk, 1),
                "force_rms_pct": round(100 * _rms(rf[mask]) / fpk, 1),
                "moment_peak_Nm": round(float(rm[mask].max()), 1), "moment_rms_Nm": round(_rms(rm[mask]), 1),
                "moment_peak_pct_of_h_F": round(100 * float(rm[mask].max()) / (com_h * fpk), 1),
                "moment_rms_pct_of_h_F": round(100 * _rms(rm[mask]) / (com_h * fpk), 1)}

    cov = _mask(tid, windows)
    win = (tid >= t0) & (tid <= t1)
    out["residuals"] = {"window_kind": kind, "com_height_proxy_m": round(com_h, 3),
                        "covered": resid(cov), "analysis_window_covered_part": resid(cov & win),
                        "analysis_window_all": resid(win),
                        "fraction_of_analysis_window_covered": round(float((cov & win).sum() / max(win.sum(), 1)), 2)}
    c = out["residuals"]["covered"]
    out["residuals_ok"] = bool(c and c["force_peak_pct"] <= 5 and c["force_rms_pct"] <= 5
                               and c["moment_peak_pct_of_h_F"] < 1)
    out["body_weight_N"] = round(bw, 1)
    return out


def summary_row(c: dict) -> dict:
    """One flat row per trial for a table."""
    r, cv = c["residuals"]["covered"] or {}, c["convergence"]
    worst = max(((k, v["peak_pct"]) for k, v in c["reserves"].items() if v["peak_pct"] is not None),
                key=lambda kv: kv[1], default=("", float("nan")))
    return {"trial": c["trial"], "SO frames": cv.get("frames"), "optimizer warnings": cv.get("optimizer_warnings"),
            "unsolved frames": cv.get("unsolved_frames"), "max constraint viol.": cv.get("max_constraint_violation"),
            "saturated (implanted leg)": ", ".join(f"{m} ({v['fraction_of_window']:.0%})" for m, v in c["saturated_muscles"].items()) or "none",
            "knee muscles saturated": ", ".join(c["knee_muscles_saturated"]) or "none",
            "worst reserve": f"{worst[0]} {worst[1]:.1f} %",
            "resid. force peak / RMS (% F_ext)": f"{r.get('force_peak_pct')} / {r.get('force_rms_pct')}",
            "resid. moment peak / RMS (% h F_ext)": f"{r.get('moment_peak_pct_of_h_F')} / {r.get('moment_rms_pct_of_h_F')}",
            "covered part of window": c["residuals"]["fraction_of_analysis_window_covered"]}
