#!/usr/bin/env python
"""Sensitivity of predicted knee contact force to residual reduction (RRA), one trial.

Usage:  python scripts/10_rra_sensitivity.py --config config/gc_jw.toml --trial jw_ngait_og1

Window: the longest interval in which every foot on the ground is on a force plate, trimmed by
0.1 s at both ends (RRA needs every external load). Steps (kneemsfe.msk.rra):
  1. RRA pass 1 on a constraint-free copy of the scaled model: torso COM adjustment,
     recommended total mass change dm.
  2. RRA pass 2 on the pass-1 model with all masses scaled by (M + dm) / M: adjusted kinematics.
  3. Masses, COMs and inertias of the pass-2 model copied to the full Lerner model.
  4. Static optimization and joint reaction analysis on the RRA kinematics (full RRA), and on the
     IK kinematics with the RRA-adjusted inertial properties (decomposition: inertial changes only).
  5. Comparison over the part of the RRA window inside the implanted-leg analysis window:
     baseline (02) and RRA-based predictions against the implant measurement.
Outputs: <work_dir>/opensim/rra_<trial>/ and validation/<trial>_rra_sensitivity.json.
Provenance: step "rra" (needs current jra and id for the trial).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import _common
import numpy as np

from kneemsfe.coupling.schema import opensim_to_tib
from kneemsfe.msk import rra, runner
from kneemsfe.osimio import setups
from kneemsfe.osimio.tables import read_storage
from kneemsfe.provenance import Provenance
from kneemsfe.validation import agreement, align


def knee(sto: Path, joint: str, side: str):
    jr = runner.jra_columns(sto, joint)
    F, _ = opensim_to_tib(jr[["fx", "fy", "fz"]].to_numpy(), np.zeros((len(jr), 3)), side)
    return jr["time"].to_numpy(), -F[:, 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--trial", required=True)
    ap.add_argument("--trim", type=float, default=0.1)
    ap.add_argument("--allow-stale", action="store_true")
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    prov = Provenance(wd)
    for step in ("jra", "id"):
        prov.require(step, a.trial, allow_stale=a.allow_stale, hint=f"Rerun 02_run_opensim.py for {a.trial}.")
    tr, osd, inp = a.trial, wd / "opensim", wd / "opensim_inputs"
    out = osd / f"rra_{tr}"
    out.mkdir(parents=True, exist_ok=True)
    logs = out / "logs"
    meta = json.loads((inp / f"{tr}_meta.json").read_text())
    qc = json.loads((osd / f"qc_{tr}.json").read_text())
    both = meta.get("grf_coverage", {}).get("both") or []
    seat = (meta.get("seat") or {}).get("seat_unloaded")
    cand = seat if seat else both
    w0, w1 = max(cand, key=lambda w: w[1] - w[0])
    win = (w0 + a.trim, w1 - a.trim) if not seat else (w0, w1)
    stance = qc["analysis_window"]["normalization_interval"]
    ov = (max(win[0], stance[0]), min(win[1], stance[1]))
    if ov[1] - ov[0] < 0.1:
        raise SystemExit(f"RRA window {win} and analysis window {stance} overlap by less than 0.1 s.")

    scaled, ik_mot, ext = osd / "scaled.osim", osd / f"{tr}_ik.mot", osd / f"{tr}_external_loads.xml"
    model0 = rra.rra_model(scaled, out / "rra_model.osim")
    act = rra.actuators(model0, out / "rra_actuators.xml")
    tsk = rra.tasks(model0, out / "rra_tasks.xml")
    cons = rra.control_constraints(model0, out / "rra_control_constraints.xml")

    # pass 1: torso COM
    p1 = out / "pass1"
    p1.mkdir(exist_ok=True)
    x1 = rra.rra_setup(out / "setup_rra1.xml", model=model0, actuator_file=act, task_file=tsk, constraints_file=cons, kinematics=ik_mot,
                       ext_loads=ext, time_range=win, results_dir=p1, out_model=out / "rra_model_pass1.osim",
                       adjust_com=True, name=f"{tr}_rra1", cutoff_hz=cfg["opensim"]["coordinate_cutoff_hz"])
    runner.run_tool("rra", x1, log_path=logs / "rra1.log")
    log1 = (logs / "rra1.log").read_text(errors="replace")
    dm = rra.recommended_mass_change(log1)
    com = re.search(r"Mass Center \(COM\) adjustment: dx =([-\d.eE+]+), dz =([-\d.eE+]+)", log1)
    M = rra.total_mass(out / "rra_model_pass1.osim")
    factor = (M + dm) / M if dm is not None else 1.0
    rra.scale_masses(out / "rra_model_pass1.osim", out / "rra_model_pass2_in.osim", factor)

    # pass 2: kinematics on the mass-adjusted model
    p2 = out / "pass2"
    p2.mkdir(exist_ok=True)
    x2 = rra.rra_setup(out / "setup_rra2.xml", model=out / "rra_model_pass2_in.osim", actuator_file=act,
                       task_file=tsk, constraints_file=cons, kinematics=ik_mot, ext_loads=ext, time_range=win, results_dir=p2,
                       out_model=out / "rra_model_pass2.osim", adjust_com=False, name=f"{tr}_rra2",
                       cutoff_hz=cfg["opensim"]["coordinate_cutoff_hz"])
    runner.run_tool("rra", x2, log_path=logs / "rra2.log")
    kin_raw = runner.find_one(p2, "*_Kinematics_q.sto")
    kin = rra.resample_kinematics(kin_raw, ik_mot, out / f"{tr}_rra_q.mot")
    changes = rra.transfer_inertial(out / "rra_model_pass2_in.osim", scaled, out / "scaled_rra.osim")

    # ID, SO and JRA on RRA kinematics, full Lerner model with adjusted inertial properties.
    # No further low-pass filtering (cutoff -1): RRA already tracked the IK filtered at the configured
    # cutoff, and refiltering the short RRA window produces end transients (tested on og1: peak ID
    # residual force 182 N at the window end with refiltering, 34 N without).
    mcfg, ocfg = cfg["model"], cfg["opensim"]
    reserves = osd / "reserve_actuators.xml"
    joints = [mcfg["knee_joint"]] + [j for j in (mcfg.get("medial_joint"), mcfg.get("lateral_joint")) if j]
    from kneemsfe.msk.solution_checks import parse_so_log

    def so_jra(tag, coords, cutoff):
        so_res, jr_res = out / f"so_{tag}", out / f"jra_{tag}"
        so_res.mkdir(exist_ok=True)
        jr_res.mkdir(exist_ok=True)
        # retry with a shifted start if OpenSim's initial muscle equilibrium fails (runner.run_so)
        tq = read_storage(coords).time.values
        xs, shift = runner.run_so(
            lambda start: setups.so_setup(out / f"setup_so_{tag}.xml", model=out / "scaled_rra.osim",
                                          coordinates=coords, ext_loads=ext, time_range=(start, win[1]),
                                          results_dir=so_res, force_set=reserves, cutoff_hz=cutoff,
                                          name=f"{tr}_{tag}"),
            win[0], float(np.median(np.diff(tq))), float(tq[0]), logs / f"so_{tag}.log")
        forces = runner.find_one(so_res, "*StaticOptimization_force.sto")
        xj = setups.jra_setup(out / f"setup_jra_{tag}.xml", model=out / "scaled_rra.osim", coordinates=coords,
                              ext_loads=ext, time_range=win, results_dir=jr_res, forces_file=forces, joints=joints,
                              force_set=reserves, cutoff_hz=cutoff, name=f"{tr}_{tag}")
        runner.run_tool("analyze", xj, log_path=logs / f"jra_{tag}.log")
        return (runner.find_one(jr_res, "*JointReaction*ReactionLoads*.sto"),
                {**parse_so_log(logs / f"so_{tag}.log"), "start_shift_samples": shift})

    # full RRA: RRA kinematics + RRA-adjusted inertial properties
    jra_rra, so_conv = so_jra("rra", kin, -1)
    # decomposition: IK kinematics (filtered as in the baseline) + RRA-adjusted inertial properties
    jra_inert, so_conv_inert = so_jra("inertial_only", ik_mot, ocfg["coordinate_cutoff_hz"])
    jra_base = runner.find_one(osd / f"jra_{tr}", "*JointReaction*ReactionLoads*.sto")

    # residuals: inverse dynamics on (a) IK kinematics + scaled model (baseline, from 02) and
    # (b) RRA kinematics + RRA-adjusted model, both over the RRA window; same definition
    # (pelvis generalized forces) as msk.solution_checks. RRA's own residual actuators are reported too.
    id_res = out / "id"
    id_res.mkdir(exist_ok=True)
    xi = setups.id_setup(out / "setup_id.xml", model=out / "scaled_rra.osim", coordinates=kin, ext_loads=ext,
                         time_range=win, out_sto=id_res / f"{tr}_rra_id.sto", results_dir=id_res,
                         cutoff_hz=-1, name=f"{tr}_rra_id")
    runner.run_tool("id", xi, log_path=logs / "id.log")
    grf = read_storage(inp / f"{tr}_grf.mot")
    fext = np.linalg.norm(np.column_stack([grf[f"ground_force_l_v{c}"] + grf[f"ground_force_r_v{c}"] for c in "xyz"]), axis=1)
    sel_g = (grf.time >= win[0]) & (grf.time <= win[1])
    fpk = float(fext[sel_g].max())
    h = float(read_storage(ik_mot)["pelvis_ty"].mean())
    rms = lambda x: float(np.sqrt(np.mean(np.square(x))))  # noqa: E731
    fcols = ["pelvis_tx_force", "pelvis_ty_force", "pelvis_tz_force"]
    mcols = ["pelvis_tilt_moment", "pelvis_list_moment", "pelvis_rotation_moment"]

    def pct(rf, rm):
        return {"force_peak_pct": 100 * rf.max() / fpk, "force_rms_pct": 100 * rms(rf) / fpk,
                "moment_peak_pct_hF": 100 * rm.max() / (h * fpk), "moment_rms_pct_hF": 100 * rms(rm) / (h * fpk)}

    resid = {}
    for label, f in (("before_ID", runner.find_one(osd / f"id_{tr}", "*_id.sto")), ("after_RRA_ID", id_res / f"{tr}_rra_id.sto")):
        d = read_storage(f)
        d = d[(d.time >= win[0]) & (d.time <= win[1])]
        resid[label] = pct(np.linalg.norm(d[fcols].to_numpy(), axis=1), np.linalg.norm(d[mcols].to_numpy(), axis=1))
    act2 = read_storage(runner.find_one(p2, "*_Actuation_force.sto"))
    resid["RRA_actuators"] = pct(np.linalg.norm(act2[["FX", "FY", "FZ"]].to_numpy(), axis=1),
                                 np.linalg.norm(act2[["MX", "MY", "MZ"]].to_numpy(), axis=1))
    resid["reference"] = {"peak_external_force_N": fpk, "com_height_m": h,
                          "definition": "ID rows: pelvis generalized forces/moments; RRA_actuators: FX..MZ at pelvis COM, ground axes"}
    perr = read_storage(runner.find_one(p2, "*_pErr.sto"))
    pc = [c for c in perr.columns if c != "time"]
    rot = {c: float(np.degrees(np.abs(perr[c]).max())) for c in pc if c not in ("pelvis_tx", "pelvis_ty", "pelvis_tz")}
    trans = {c: float(1000 * np.abs(perr[c]).max()) for c in pc if c in ("pelvis_tx", "pelvis_ty", "pelvis_tz")}

    # knee force: baseline vs RRA vs measured over the overlap
    il = read_storage(inp / f"{tr}_implant.sto")
    bw = subj.body_mass_kg * 9.81
    side = subj.implanted_side
    res = {}
    for label, jt, meas in (("total_axial", mcfg["knee_joint"], "total_N"), ("medial", mcfg.get("medial_joint"), "medial_N"),
                            ("lateral", mcfg.get("lateral_joint"), "lateral_N")):
        if not jt:
            continue
        tb, fb = knee(jra_base, jt, side)
        trr, fr = knee(jra_rra, jt, side)
        ti, fi = knee(jra_inert, jt, side)
        tg, m, pb = align(il.time.to_numpy(), il[meas].to_numpy(), tb, fb, *ov)
        _, _, pr = align(il.time.to_numpy(), il[meas].to_numpy(), trr, fr, *ov)
        _, _, pi = align(il.time.to_numpy(), il[meas].to_numpy(), ti, fi, *ov)
        res[label] = {"baseline": agreement(m, pb, bw), "rra": agreement(m, pr, bw),
                      "inertial_only": agreement(m, pi, bw),
                      "inertial_only_minus_baseline_rms_BW": rms(pi - pb) / bw,
                      "inertial_only_minus_baseline_max_abs_BW": float(np.abs(pi - pb).max() / bw),
                      "rra_minus_baseline_max_abs_BW": float(np.abs(pr - pb).max() / bw),
                      "rra_minus_baseline_rms_BW": rms(pr - pb) / bw}
    summary = {"trial": tr, "rra_window": list(win), "analysis_window": list(stance), "overlap": list(ov),
               "overlap_fraction_of_analysis_window": (ov[1] - ov[0]) / (stance[1] - stance[0]),
               "mass_change_recommended_kg": dm, "mass_factor": factor, "model_mass_kg": M,
               "torso_com_adjustment_m": [float(com.group(1)), float(com.group(2))] if com else None,
               "inertial_changes": changes, "residuals_pct": resid,
               "rra_kinematic_change_max": {"rotation_deg": rot, "translation_mm": trans},
               "so_convergence_rra": so_conv,
               "so_convergence_inertial_only": so_conv_inert, "knee_force": res}
    val = wd / "validation"
    val.mkdir(exist_ok=True)
    _common.dump(val / f"{tr}_rra_sensitivity.json", summary)
    prov.record("rra", tr, inputs={"scaled_model": scaled, "coordinates": ik_mot, "external_loads": ext,
                                   "baseline_jra": jra_base, "id": runner.find_one(osd / f"id_{tr}", "*_id.sto"),
                                   "reserves": reserves, "qc": osd / f"qc_{tr}.json",
                                   "grf": inp / f"{tr}_grf.mot", "implant": inp / f"{tr}_implant.sto"},
                outputs={"summary": val / f"{tr}_rra_sensitivity.json", "rra_kinematics": kin,
                         "rra_model": out / "scaled_rra.osim", "rra_jra": jra_rra, "inertial_only_jra": jra_inert,
                         "rra_id": id_res / f"{tr}_rra_id.sto"},
                params={"window": list(win), "overlap": list(ov), "mass_factor": factor})
    print(json.dumps({k: summary[k] for k in ("overlap", "mass_change_recommended_kg", "torso_com_adjustment_m",
                                              "residuals_pct")}, indent=1, default=float))
    for q, v in res.items():
        print(f"{q:12s} RMSE baseline {v['baseline']['rmse_BW']:.3f} BW, RRA {v['rra']['rmse_BW']:.3f} BW; "
              f"max |RRA - baseline| {v['rra_minus_baseline_max_abs_BW']:.3f} BW")


if __name__ == "__main__":
    main()
