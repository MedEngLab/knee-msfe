#!/usr/bin/env python
"""Export knee load cases (MS -> FE interface) at stance key points of the implanted leg.

Usage:  python scripts/03_export_load_cases.py --config config/k8l_sample.toml [--trial gait]

Writes <work_dir>/interface/<trial>_cams_measured.json always, and
<work_dir>/interface/<trial>_opensim_jra.json when JRA results exist.
Key points (first peak, mid-stance valley, second peak) come from the measured axial force.
"""
from __future__ import annotations

import argparse
import json

import _common
import numpy as np

from kneemsfe.cams.io import read_cams_csv
from kneemsfe.coupling.export import cases_from_cams, cases_from_jra, stance_keypoints
from kneemsfe.coupling.schema import save_load_cases
from kneemsfe.msk import runner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--trial", default="gait")
    args = ap.parse_args()
    cfg = _common.load_config(args.config)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    meta = json.loads((wd / "opensim_inputs" / "conversion_meta.json").read_text())
    stance = meta[args.trial]["events"][subj.implanted_side]["stance_intervals"]
    if not stance:
        raise SystemExit("no stance interval of the implanted leg found")
    t_on, t_off = max(stance, key=lambda s: s[1] - s[0])

    tr = read_cams_csv(cfg["data"][f"{args.trial}_csv_file"])
    il = tr.implant_loads()
    keys = stance_keypoints(il["time"].to_numpy(), il["Fres"].to_numpy(), t_on, t_off)
    if (keys["second_peak"] - keys["first_peak"]) < 0.2 * (t_off - t_on):
        print("WARNING: first and second peaks lie close together; the stance force may not be double-humped. "
              "Check the key points against a plot before using them.")
    ic = cfg["implant"]
    xm, xl = ic.get("x_medial_mm", np.nan), ic.get("x_lateral_mm", np.nan)
    split = np.isfinite(xm) and np.isfinite(xl)
    out = wd / "interface"
    out.mkdir(exist_ok=True)
    meas = cases_from_cams(il, keys, subject=subj.sid, side=subj.implanted_side, trial=args.trial,
                           x_medial_mm=xm if split else None, x_lateral_mm=xl if split else None,
                           force_sign=ic.get("force_sign", 1.0), t_on=t_on, t_off=t_off)
    p = save_load_cases(out / f"{args.trial}_cams_measured.json", meas,
                        meta={"stance": [t_on, t_off], "keypoints": keys, "compartment_split": bool(split)})
    print(f"measured load cases: {p}  keypoints {keys}")

    jr_dir = wd / "opensim" / f"jra_{args.trial}"
    if jr_dir.exists():
        sto = runner.find_one(jr_dir, "*JointReaction*ReactionLoads*.sto")
        mc = cfg["model"]
        joints = {mc["knee_joint"]: runner.jra_columns(sto, mc["knee_joint"])}
        for j in (mc.get("medial_joint"), mc.get("lateral_joint")):
            if j:
                joints[j] = runner.jra_columns(sto, j)
        pred = cases_from_jra(joints, keys, subject=subj.sid, side=subj.implanted_side, trial=args.trial,
                              total_joint=mc["knee_joint"], medial_joint=mc.get("medial_joint") or None,
                              lateral_joint=mc.get("lateral_joint") or None, t_on=t_on, t_off=t_off)
        p = save_load_cases(out / f"{args.trial}_opensim_jra.json", pred, meta={"stance": [t_on, t_off], "keypoints": keys})
        print(f"OpenSim load cases: {p}")
    else:
        print("no JRA results yet; run scripts/02_run_opensim.py first for the OpenSim load cases")


if __name__ == "__main__":
    main()
