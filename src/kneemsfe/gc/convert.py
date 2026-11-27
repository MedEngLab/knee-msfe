"""One Grand Challenge trial -> OpenSim inputs.

Writes, in out_dir:
  <trial>.trc            markers in OpenSim ground (mm), gap-filled where gaps <= max_gap frames
  <trial>_grf.mot        per-foot loads: ground_force_{l,r}_v*, _p*, ground_torque_{l,r}_* (N, m, N m)
  <trial>_implant.sto    measured implant loads (N, N mm), total, medial, lateral
  <trial>_meta.json      facing direction, rotation, plate contacts, foot events, gait cycles,
                         seat events (chair rise), checks
Column names follow the convention of kneemsfe.osimio (external_loads uses l/r identifiers).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import chair, grf, implant, io, lab
from .subjects import GCSubject


def fill_gaps(x: np.ndarray, max_gap: int) -> np.ndarray:
    x = x.copy()
    n = len(x)
    for j in range(x.shape[1]):
        bad = ~np.isfinite(x[:, j])
        if not bad.any() or bad.all():
            continue
        d = np.diff(np.r_[0, bad.astype(int), 0])
        for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            if s > 0 and e < n and e - s <= max_gap:
                x[s:e, j] = np.interp(np.arange(s, e), [s - 1, e], [x[s - 1, j], x[e, j]])
    return x


def write_trc(path: Path, t: np.ndarray, markers: dict[str, np.ndarray], rate: float) -> Path:
    """TRC via kneemsfe.osimio.tables.write_trc: integer frame numbers and NaN for missing samples.

    The frame number must be an integer: OpenSim's legacy MarkerData reader (used by the
    ScaleTool) parses "1.000000" as frame 1 plus time ".000000" and shifts every marker by one
    column, which silently corrupts scaling and marker placement.
    """
    from ..osimio.tables import write_trc as _write
    return _write(path, t, markers, units="mm")


def write_sto(path: Path, df: pd.DataFrame, name: str, degrees: bool = False) -> Path:
    head = [name, "version=1", f"nRows={len(df)}", f"nColumns={df.shape[1]}",
            f"inDegrees={'yes' if degrees else 'no'}", "endheader"]
    path.write_text("\n".join(head) + "\n" + df.to_csv(sep="\t", index=False, float_format="%.8g"))
    return path


def grf_table(t, feet, R, decimate=1) -> pd.DataFrame:
    sl = slice(None, None, decimate)
    cols = {"time": t[sl]}
    for foot, d in feet.items():
        s = foot[0]
        F, P, T = d["F"][sl] @ R.T, d["P"][sl] @ R.T * 1e-3, d["T"][sl] @ R.T * 1e-3
        for i, a in enumerate("xyz"):
            cols[f"ground_force_{s}_v{a}"] = F[:, i]
        for i, a in enumerate("xyz"):
            cols[f"ground_force_{s}_p{a}"] = P[:, i]
        for i, a in enumerate("xyz"):
            cols[f"ground_torque_{s}_{a}"] = T[:, i]
    return pd.DataFrame(cols)


def gait_cycles(events: dict, side: str) -> list[tuple[float, float]]:
    """Consecutive heel strikes of the implanted foot (complete cycles with both strikes on plates)."""
    hs = events[side]["heel_strike"]
    return [(a, b) for a, b in zip(hs[:-1], hs[1:]) if 0.6 < b - a < 2.0]


def convert_trial(root, trial: str, subj: GCSubject, out_dir, *, grf_fc=15.0, threshold=20.0,
                  max_gap=10, decimate=2, kind: str | None = None, grf_sign=(1, 1, 1)) -> dict:
    """grf_sign: factors for the lab-frame plate forces (Fx, Fy, Fz) of every plate, applied to the raw
    forces before the per-foot loads are formed (COP is kept; the moments, and so the free moment, are
    recomputed from the corrected forces). Default: no change."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = io.find_trial_files(root, trial)
    if "trc" not in files:
        raise FileNotFoundError(f"{trial}_new.trc not found under {root}")
    t_mk, mk, rate = io.read_trc(files["trc"])
    mk = {k: v for k, v in mk.items() if k not in ("Oglobal", "Xglobal", "Yglobal", "Zglobal")}
    heading = lab.facing_angle(mk)
    R = lab.lab_to_opensim(heading)
    meta = {"trial": trial, "subject": subj.sid, "implanted_side": subj.side, "heading_deg": heading,
            "R_lab_to_opensim": R.tolist(), "files": {k: str(v) for k, v in files.items()},
            "checks": {"right_asis_minus_left_asis_z_mm": lab.check_right_side(mk, R)}}
    mk_os = {k: fill_gaps(v, max_gap) @ R.T for k, v in mk.items()}
    write_trc(out_dir / f"{trial}.trc", t_mk, mk_os, rate)

    if "grf" in files:
        t_g, plates = io.read_grf(files["grf"])
        sign = np.asarray(grf_sign, float)
        if not np.array_equal(sign, np.ones(3)):
            for p in plates.values():
                p["F"] = p["F"] * sign
            meta["grf_correction"] = {"lab_force_sign_xyz": sign.tolist()}
        meta["checks"]["grf_ml_consistency"] = grf.ml_consistency(t_g, plates, t_mk, mk)
        contacts = grf.assign_contacts(t_g, plates, t_mk, mk, threshold)
        feet = grf.combine(t_g, plates, contacts, grf_fc, threshold)
        write_sto(out_dir / f"{trial}_grf.mot", grf_table(t_g, feet, R, decimate), f"{trial}_grf")
        events = {f: grf.foot_events(feet[f]["F"][:, 2], t_g, threshold) for f in feet}
        cov = grf.coverage_windows(t_mk, mk, t_g, feet, threshold)
        win = cov[subj.side]
        stance_ok = [w for w in events[subj.side]["stance"] if any(a <= w[0] and w[1] <= b for a, b in win)]
        meta.update({"contacts": [c.as_dict() for c in contacts], "events": events,
                     "gait_cycles_implanted": [c for c in gait_cycles(events, subj.side)
                                               if any(a <= c[0] and c[1] <= b for a, b in win)],
                     "implanted_stance_covered": stance_ok, "grf_coverage": cov})
        low = [c.as_dict() for c in contacts if c.agreement < 0.9]
        if low:
            meta["checks"]["contacts_with_low_foot_agreement"] = low
        is_chair = (kind == "chair") or ("chairrise" in trial.lower())
        if is_chair:
            f_seat = chair.seat_load(t_mk, mk, t_g, plates, subj.mass_kg)
            meta["seat"] = chair.seat_events(t_mk, f_seat, subj.mass_kg)
            write_sto(out_dir / f"{trial}_seat_estimate.sto",
                      pd.DataFrame({"time": t_mk, "seat_force_est_N": f_seat}), f"{trial}_seat_estimate")
        fz_tot = sum(np.nan_to_num(p["F"][:, 2]) for p in plates.values())
        meta["checks"]["median_total_vertical_grf_over_bw"] = float(np.median(fz_tot) / (subj.mass_kg * 9.81))

    if "knee" in files:
        il = implant.implant_loads(io.read_csv(files["knee"]), subj)
        write_sto(out_dir / f"{trial}_implant.sto", il, f"{trial}_implant")
        meta["checks"]["implant_medial_plus_lateral_minus_total_max_N"] = float(
            np.nanmax(np.abs(il["medial_N"] + il["lateral_N"] - il["total_N"])))
        meta["implant_peak_total_N"] = float(np.nanmax(il["total_N"]))
        meta["implant_peak_total_BW"] = float(np.nanmax(il["total_N"]) / (subj.mass_kg * 9.81))
        meta["regression_source"] = subj.regression_source
    (out_dir / f"{trial}_meta.json").write_text(json.dumps(meta, indent=2, default=float))
    return meta
