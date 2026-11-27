#!/usr/bin/env python
"""Run the OpenSim workflow (knee-msk environment): scale, IK, ID, SO, JRA.

Usage:
  python scripts/02_run_opensim.py --config config/k8l_sample.toml [--steps scale,ik,id,so,jra] [--trial gait]

Setup files, results, logs (logs/<step>_<trial>.log) and qc_<trial>.json go to <work_dir>/opensim/.

Provenance. Every step records the SHA-256 of its inputs and outputs in <work_dir>/provenance/.
A step that is not rerun (--steps without it) must be current: its inputs and outputs unchanged
since it ran, and the same for everything upstream. Otherwise the script stops and names what
changed, e.g. a scaled model older than the static trial it was built from. --allow-stale
overrides this for debugging; results produced that way stay marked stale.
qc.json is rebuilt from the per-trial files after each run and is never read back. For walking, SO and JRA run over
the first complete stance of the implanted leg (from conversion_meta.json) with a 0.05 s
margin. For CAMS sit_stand they run from 0.5 s before the first seat-off to 0.5 s after the
following seat-on (whole marker record if either event is missing); the stool load is
applied to the bodies listed in [seat] bodies. For Grand Challenge chair rise (chair not
instrumented) they run over the first window without estimated seat load.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import _common
import numpy as np

from kneemsfe.msk import runner
from kneemsfe.provenance import STATIC, Provenance
from kneemsfe.osimio import setups
from kneemsfe.osimio.tables import read_trc

ALL = ["scale", "ik", "id", "so", "jra"]


def sit_stand_window(seat_ev: dict, t_first: float, t_last: float, margin: float = 0.5):
    """Window from `margin` s before the first seat-off to `margin` s after the next seat-on."""
    off = seat_ev.get("seat_off") or []
    on = [t for t in (seat_ev.get("seat_on") or []) if off and t > off[0]]
    t0 = max(off[0] - margin, t_first) if off else t_first
    t1 = min(on[0] + margin, t_last) if on else t_last
    return t0, t1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--steps", default=",".join(ALL))
    ap.add_argument("--trial", default="gait")
    ap.add_argument("--allow-stale", action="store_true", help="debugging only: build on stale upstream results")
    args = ap.parse_args()
    steps = args.steps.split(",")
    unknown = sorted(set(steps) - set(ALL))
    if unknown:
        raise SystemExit(f"unknown steps {unknown}; choose from {ALL}")
    cfg = _common.load_config(args.config)
    _common.todo_check(cfg, ["model.generic_model_file", "model.knee_joint"])
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    inp, out = wd / "opensim_inputs", wd / "opensim"
    out.mkdir(parents=True, exist_ok=True)
    logs = out / "logs"
    meta = json.loads((inp / "conversion_meta.json").read_text())
    mcfg, ocfg = cfg["model"], cfg["opensim"]
    prov = Provenance(wd)
    scaled = out / "scaled.osim"
    trial = args.trial
    qc = {}

    def need(step, tr, hint):
        prov.require(step, tr, allow_stale=args.allow_stale, hint=hint)

    # ---------------------------------------------------------------- scale
    if "scale" in steps:
        need("convert", STATIC, "Run the 01 conversion script first.")
        if not mcfg.get("scale_measurements"):
            raise SystemExit("Define [[model.scale_measurements]] in the config before scaling.")
        t_st, mk_st, _ = read_trc(inp / "static.trc")
        model_markers = set(runner.model_marker_names(mcfg["generic_model_file"]))
        weights = (mcfg.get("static_marker_weights") or mcfg.get("ik_marker_weights")
                   or {m: 1.0 for m in mk_st if m in model_markers})
        weights = {m: w for m, w in weights.items() if m in mk_st}
        missing = sorted(set(weights) - model_markers)
        if missing:
            raise SystemExit(f"Markers not in the model: {missing}")
        st_range = tuple(cfg.get("static", {}).get("time_range") or (t_st[0], t_st[-1]))
        common = dict(mass_kg=subj.body_mass_kg, static_trc=inp / "static.trc", time_range=st_range,
                      coordinate_tasks=mcfg.get("static_coordinate_tasks"),
                      measurements=mcfg["scale_measurements"], ik_tasks=weights, out_model=scaled,
                      out_scaled_only=out / "scaled_only.osim", height_mm=subj.height_cm * 10, name=subj.sid)
        pers = mcfg.get("personalization")
        setups_used = {}
        generic = mcfg["generic_model_file"]
        if mcfg.get("locked_coordinates"):
            # coordinates held at 0 throughout (e.g. mtp: the GC toe markers sit on the toe axis)
            from kneemsfe.msk.runner import require_opensim
            gm = require_opensim().Model(str(generic))
            for cname in mcfg["locked_coordinates"]:
                co = gm.getCoordinateSet().get(cname)
                co.set_default_value(0.0)
                co.set_locked(True)
            generic = out / "generic_locked.osim"
            gm.printToXML(str(generic))
            setups_used["generic_locked"] = generic
        if not pers:
            xml = setups.scale_setup(out / "setup_scale.xml", generic_model=generic, **common)
            runner.run_tool("scale", xml, log_path=logs / "scale.log")
            setups_used["setup"] = xml
        else:
            # (1) body scaling only, to obtain the knee-region scale factor; (2) personalize the generic
            # model with contact offsets divided by that factor (angles are not scaled); (3) one ordinary
            # ScaleTool run (scaling + marker placement) on the personalized generic model, so that the
            # scaled knee has the specified absolute offsets and scaling follows the same path as Level 0.
            from kneemsfe.msk import personalize as kp
            from kneemsfe.msk.runner import require_opensim
            side = subj.implanted_side[0]
            x1 = setups.scale_setup(out / "setup_scale_factors.xml", generic_model=generic,
                                    apply_placer=False, **{**common, "out_scaled_only": out / "scale_factors_only.osim"})
            t_start = time.time()
            try:
                runner.run_tool("scale", x1, log_path=logs / "scale_factors.log")
            except RuntimeError:
                # ScaleTool.run() returns false when the MarkerPlacer is not applied; accept the run
                # only if it wrote the scaled model
                so = out / "scale_factors_only.osim"
                if not (so.exists() and so.stat().st_mtime >= t_start - 1):
                    raise
            facs = runner.scale_log_summary(logs / "scale_factors.log")["scale_factors"]
            knee_body = f"sagittal_articulation_frame_{side}"
            meas = next(m["name"] for m in mcfg["scale_measurements"] if knee_body in m["bodies"])
            f_knee = facs[meas]
            osim = require_opensim()
            osim.Model(str(generic)).printToXML(str(out / "generic_4x.osim"))
            pinfo = kp.personalize(out / "generic_4x.osim", out / "generic_personalized.osim", side=side,
                                   femoral_varus_deg=pers["femoral_varus_deg"], tibial_varus_deg=pers["tibial_varus_deg"],
                                   medial_contact_mm=pers["medial_contact_mm"] / f_knee,
                                   lateral_contact_mm=pers["lateral_contact_mm"] / f_knee)
            pinfo.update({"knee_scale_factor": f_knee, "knee_scale_measurement": meas,
                          "target": {k: pers[k] for k in ("femoral_varus_deg", "tibial_varus_deg",
                                                          "medial_contact_mm", "lateral_contact_mm")}})
            xml = setups.scale_setup(out / "setup_scale.xml", generic_model=out / "generic_personalized.osim", **common)
            runner.run_tool("scale", xml, log_path=logs / "scale.log")
            pinfo["check"] = kp.check(scaled, side)
            pinfo["source"] = pers.get("source", "")
            _common.dump(out / "personalization.json", pinfo)
            print(f"knee personalization: {json.dumps(pinfo['check'])}")
            if abs(pinfo["check"]["medial_contact_mm"] - pers["medial_contact_mm"]) > 0.1 or \
                    abs(pinfo["check"]["lateral_contact_mm"] - pers["lateral_contact_mm"]) > 0.1:
                raise SystemExit(f"personalized contact offsets not reproduced after scaling: {pinfo['check']}")
            setups_used.update({"setup": xml, "setup_factors": x1, "generic_personalized": out / "generic_personalized.osim"})
        qc_scale = runner.scale_log_summary(logs / "scale.log")
        if pers:
            qc_scale["personalization"] = {k: pers[k] for k in ("femoral_varus_deg", "tibial_varus_deg",
                                                              "medial_contact_mm", "lateral_contact_mm")}
        _common.dump(out / "qc_scale.json", qc_scale)
        prov.record("scale", STATIC,
                    inputs={"generic_model": mcfg["generic_model_file"], "static_trc": inp / "static.trc", **setups_used},
                    outputs={"scaled_model": scaled, "scaled_only": out / "scaled_only.osim",
                             "scale_factors": out / "scaled_only.scale.xml"},
                    params=qc_scale)
        print(f"scaled model: {scaled}\nscale QC: {json.dumps(qc_scale)}")
    else:
        need("scale", STATIC, "Rerun with scaling: --steps scale," + ",".join(steps))

    # ---------------------------------------------------------------- inverse kinematics
    t_tr, mk_tr, _ = read_trc(inp / f"{trial}.trc")
    ik_mot = out / f"{trial}_ik.mot"
    if "ik" in steps:
        need("convert", trial, "Run the 01 conversion script first.")
        model_markers = set(runner.model_marker_names(scaled))
        weights = mcfg.get("ik_marker_weights") or {m: 1.0 for m in mk_tr if m in model_markers}
        weights = {m: w for m, w in weights.items() if m in mk_tr and m in model_markers}
        res = out / f"ik_{trial}"
        res.mkdir(exist_ok=True)
        xml = setups.ik_setup(out / f"setup_ik_{trial}.xml", model=scaled, trc=inp / f"{trial}.trc",
                              time_range=(t_tr[0], t_tr[-1]), tasks=weights, out_mot=ik_mot, results_dir=res,
                              name=f"{trial}")
        runner.run_tool("ik", xml, log_path=logs / f"ik_{trial}.log")
        err = runner.find_one(res, "*marker_errors*.sto")
        qc[f"ik_{trial}"] = runner.ik_error_summary(err)
        prov.record("ik", trial, inputs={"scaled_model": scaled, "trc": inp / f"{trial}.trc", "setup": xml},
                    outputs={"coordinates": ik_mot, "marker_errors": err}, params=qc[f"ik_{trial}"])
        print("IK:", qc[f"ik_{trial}"])
    elif set(steps) & {"id", "so", "jra"}:
        need("ik", trial, f"Rerun with inverse kinematics: --steps ik,{','.join(x for x in steps if x != 'scale')}")

    # ---------------------------------------------------------------- inverse dynamics
    ext = out / f"{trial}_external_loads.xml"
    grf = inp / f"{trial}_grf.mot"
    setups.external_loads(ext, datafile=grf, feet_bodies=mcfg["feet_bodies"],
                          extra_bodies=meta[trial].get("load_bodies"))
    if "id" in steps:
        res = out / f"id_{trial}"
        res.mkdir(exist_ok=True)
        xml = setups.id_setup(out / f"setup_id_{trial}.xml", model=scaled, coordinates=ik_mot, ext_loads=ext,
                              time_range=(t_tr[0], t_tr[-1]), out_sto=res / f"{trial}_id.sto", results_dir=res,
                              cutoff_hz=ocfg["coordinate_cutoff_hz"])
        runner.run_tool("id", xml, log_path=logs / f"id_{trial}.log")
        qc[f"id_{trial}"] = runner.residual_summary(res / f"{trial}_id.sto", grf)
        prov.record("id", trial, inputs={"scaled_model": scaled, "coordinates": ik_mot, "grf": grf,
                                         "external_loads": ext, "setup": xml},
                    outputs={"generalized_forces": res / f"{trial}_id.sto"})
        print("ID residuals:", json.dumps(qc[f"id_{trial}"], indent=1))

    # ---------------------------------------------------------------- analysis window
    seat_ev = meta[trial]["events"].get("seat")
    if seat_ev is not None and "seat_unloaded" in seat_ev:
        # Grand Challenge chair rise: the chair is not instrumented, so only windows without
        # estimated seat load are analyzed (no margin into the seated phase).
        wins = [w for w in seat_ev["seat_unloaded"] if w[0] >= t_tr[0] and w[1] <= t_tr[-1]]
        if not wins:
            raise SystemExit(f"No seat-unloaded window inside the {trial} marker data.")
        t0, t1 = wins[0]
        phase = (t0, t1)
        stance0 = None
    elif seat_ev is not None:
        t0, t1 = sit_stand_window(seat_ev, t_tr[0], t_tr[-1])
        phase = (t0, t1)
        stance0 = None
    else:
        stance = meta[trial]["events"][subj.implanted_side]["stance_intervals"]
        full = [s for s in stance if s[0] > t_tr[0] and s[1] < t_tr[-1]]
        if not full:
            raise SystemExit(f"No complete {subj.implanted_side} stance inside the {trial} marker data.")
        t0, t1 = max(full[0][0] - 0.05, t_tr[0]), min(full[0][1] + 0.05, t_tr[-1])
        phase = stance0 = full[0]
    window = {"trial": trial, "t0": t0, "t1": t1, "implanted_stance": stance0,
              "normalization_interval": phase, "seat_events": seat_ev}

    # ---------------------------------------------------------------- static optimization
    reserves = out / "reserve_actuators.xml"
    so_res = out / f"so_{trial}"
    # Muscle strength for SO and JRA ([model] max_isometric_force_scale, with max_isometric_force_source):
    # ScaleTool does not change max_isometric_force, so the scaled model keeps the generic strengths. A factor
    # multiplies every muscle's max_isometric_force (active and passive fiber force both scale with it) in a
    # copy of the scaled model used only for SO and JRA; scaling, IK and ID are unaffected.
    fscale = mcfg.get("max_isometric_force_scale")
    msk_model = scaled
    if fscale is not None and float(fscale) != 1.0:
        if not mcfg.get("max_isometric_force_source"):
            raise SystemExit("[model] max_isometric_force_scale needs max_isometric_force_source (basis of the factor)")
        msk_model = out / "scaled_strength.osim"
        if "so" in steps:
            from kneemsfe.msk.runner import require_opensim
            sm = require_opensim().Model(str(scaled))
            ms = sm.getMuscles()
            for i in range(ms.getSize()):
                ms.get(i).setMaxIsometricForce(ms.get(i).getMaxIsometricForce() * float(fscale))
            sm.printToXML(str(msk_model))
    if "so" in steps:
        coords = runner.model_coordinates(scaled)
        skip = set(ocfg.get("no_reserve_coordinates", []))
        coords = [c for c in coords if c["name"] not in skip]
        setups.reserve_actuators(reserves, runner.reserve_list(
            coords, reserve_force=ocfg["reserve_optimal_force"], residual_force=ocfg["residual_optimal_force"]))
        so_res.mkdir(exist_ok=True)
        from kneemsfe.msk.solution_checks import parse_so_log
        so_method = ocfg.get("so_method", "opensim")
        so_inputs = {}
        if so_method == "opensim":
            # retry with a shifted start if OpenSim's initial muscle equilibrium fails (runner.run_so)
            dt = float(np.median(np.diff(t_tr))) if len(t_tr) > 1 else 1 / 120
            xml, so_shift = runner.run_so(
                lambda start: setups.so_setup(out / f"setup_so_{trial}.xml", model=msk_model, coordinates=ik_mot,
                                              ext_loads=ext, time_range=(start, t1), results_dir=so_res,
                                              force_set=reserves, cutoff_hz=ocfg["coordinate_cutoff_hz"], name=trial),
                t0, dt, t_tr[0], logs / f"so_{trial}.log")
            qc[f"so_{trial}"] = {**parse_so_log(logs / f"so_{trial}.log"), "start_shift_samples": so_shift}
        elif so_method == "python":
            # Same formulation as OpenSim's StaticOptimization (kneemsfe.msk.emg_so), with optional upper bounds
            # on activation from the normalized EMG envelopes of the implanted side ([opensim] emg_upper_bound:
            # "all" or a list of EMG channels; floor emg_bound_floor). Frames: the IK samples in the window.
            from kneemsfe.msk import emg_so, gc_emg
            from kneemsfe.osimio.tables import read_storage
            tq = read_storage(ik_mot).time.to_numpy()
            times = tq[(tq >= t0 - 1e-6) & (tq <= t1 + 1e-6)]
            upper, chans = {}, ocfg.get("emg_upper_bound")
            if chans:
                zf = cfg["data"]["gc_zip_file"]
                norm = gc_emg.normalization(zf, cache=inp / "emg_normalization.json")
                env = gc_emg.normalized_envelopes(zf, trial, norm, times)
                floor = float(ocfg.get("emg_bound_floor", 0.02))
                if chans == "rule":
                    # Implant-blind selection (gc_emg.rule_selection): channels whose standard-SO activation in
                    # a reference run exceeds the normalized EMG envelope; pooled over the config's trials of
                    # the same task. Reference: [opensim] emg_rule_reference_dir (work dir of that run).
                    ref_wd = ocfg.get("emg_rule_reference_dir")
                    if not ref_wd:
                        raise SystemExit('[opensim] emg_upper_bound = "rule" needs emg_rule_reference_dir')
                    task = gc_emg.task_of(trial)
                    task_trials = [x for x in cfg["data"]["trials"] if gc_emg.task_of(x) == task]
                    # Candidates ([opensim] emg_rule_candidates): "all" EMG channels, or "knee": channels whose
                    # model muscles cross the knee (moment arm > 1 mm about the implanted-side knee coordinate).
                    cand_mode = ocfg.get("emg_rule_candidates", "all")
                    if cand_mode == "knee":
                        cands = gc_emg.channels_crossing(msk_model, f"knee_angle_{subj.implanted_side[0]}", subj.implanted_side[0])
                    elif cand_mode == "all":
                        cands = None
                    else:
                        raise SystemExit(f'[opensim] emg_rule_candidates must be "all" or "knee", not {cand_mode!r}')
                    rs = gc_emg.rule_selection(Path(ref_wd) / "opensim", task_trials, zf, norm, subj.implanted_side[0],
                                               delta=float(ocfg.get("emg_rule_delta", 0.10)),
                                               fraction=float(ocfg.get("emg_rule_fraction", 0.10)),
                                               trial_share=float(ocfg.get("emg_rule_trial_share", 0.5)), floor=floor,
                                               candidates=cands)
                    rs["candidate_mode"] = cand_mode
                    (out / f"emg_rule_selection_{task}.json").write_text(json.dumps(rs, indent=2))
                    so_inputs.update({f"rule_reference_{k}": Path(v) for k, v in rs["activation_files"].items()})
                    so_inputs["emg_rule_selection"] = out / f"emg_rule_selection_{task}.json"
                    chans = rs["selected"]
                    print(f"EMG bound rule ({task}): {chans}")
                else:
                    chans = list(gc_emg.EMG2MODEL) if chans == "all" else list(chans)
                for ch in chans:
                    for mm in gc_emg.EMG2MODEL[ch]:
                        upper[f"{mm}_{subj.implanted_side[0]}"] = np.maximum(env[ch], floor)
                so_inputs["emg_normalization"] = inp / "emg_normalization.json"
            problem = emg_so.SOProblem(out, trial, model=msk_model.name, cutoff_hz=ocfg["coordinate_cutoff_hz"])
            fr, ac, info = emg_so.run(problem, times, upper)
            emg_so.write_outputs(fr, ac, info, so_res, trial, logs / f"so_{trial}.log",
                                 header=f"[info] python static optimization (kneemsfe.msk.emg_so); EMG upper bounds: {chans or 'none'}")
            xml = None
            n = len(times)
            qc[f"so_{trial}"] = {**parse_so_log(logs / f"so_{trial}.log"), "so_method": "python",
                                 "emg_upper_bound": chans or None,
                                 "bound_active_fraction": {k: round(v / n, 3) for k, v in info["upper_bound_active_frames"].items()}}
        else:
            raise SystemExit(f"[opensim] so_method must be 'opensim' or 'python', not {so_method!r}")
        if msk_model != scaled:
            so_inputs["strength_model"] = msk_model
            qc[f"so_{trial}"]["max_isometric_force_scale"] = float(fscale)
        prov.record("so", trial, inputs={"scaled_model": scaled, "coordinates": ik_mot, "grf": grf,
                                         "external_loads": ext, "reserves": reserves,
                                         **({"setup": xml} if xml else {}), **so_inputs},
                    outputs={"forces": runner.find_one(so_res, "*StaticOptimization_force.sto"),
                             "activations": runner.find_one(so_res, "*StaticOptimization_activation.sto"),
                             "log": logs / f"so_{trial}.log"},
                    params={"window": [t0, t1], **qc[f"so_{trial}"]})
        print("SO convergence:", json.dumps(qc[f"so_{trial}"]))
    elif "jra" in steps:
        need("so", trial, "Rerun with static optimization: --steps so,jra")

    # ---------------------------------------------------------------- joint reaction analysis
    if "jra" in steps:
        joints = [mcfg["knee_joint"]] + [j for j in (mcfg.get("medial_joint"), mcfg.get("lateral_joint")) if j]
        jr_res = out / f"jra_{trial}"
        jr_res.mkdir(exist_ok=True)
        forces = runner.find_one(so_res, "*StaticOptimization_force.sto")
        xml = setups.jra_setup(out / f"setup_jra_{trial}.xml", model=msk_model, coordinates=ik_mot, ext_loads=ext,
                               time_range=(t0, t1), results_dir=jr_res, forces_file=forces, joints=joints,
                               force_set=reserves, cutoff_hz=ocfg["coordinate_cutoff_hz"], name=trial)
        runner.run_tool("analyze", xml, log_path=logs / f"jra_{trial}.log")
        jra = runner.find_one(jr_res, "*JointReaction*.sto")
        prov.record("jra", trial, inputs={"scaled_model": scaled, "coordinates": ik_mot, "grf": grf,
                                          "external_loads": ext, "reserves": reserves, "so_forces": forces,
                                          "setup": xml, **({"strength_model": msk_model} if msk_model != scaled else {})},
                    outputs={"reaction_loads": jra}, params={"window": [t0, t1], "joints": joints})
        print("JRA output:", jra)

    # ---------------------------------------------------------------- QC: one file per trial
    qc_trial = out / f"qc_{trial}.json"
    old = json.loads(qc_trial.read_text()) if qc_trial.exists() else {}
    keep = {k: v for k, v in old.items() if k != "analysis_window" and k.split("_", 1)[0] not in steps}
    _common.dump(qc_trial, {**keep, **qc, "analysis_window": window})
    index = {}
    for f in sorted(out.glob("qc_*.json")):
        index[f.stem[3:]] = json.loads(f.read_text())
    _common.dump(out / "qc.json", {"note": "derived index of qc_<trial>.json; never read by the pipeline", **index})
    print(f"QC written to {qc_trial}")


if __name__ == "__main__":
    main()
