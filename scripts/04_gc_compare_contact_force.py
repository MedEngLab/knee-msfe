#!/usr/bin/env python
"""Predicted (OpenSim JRA) vs measured (instrumented implant) contact force, Grand Challenge.

Usage:  python scripts/04_gc_compare_contact_force.py --config config/gc_jw.toml --trial jw_ngait_og1

Window: the implanted stance used by 02_run_opensim.py (qc.json analysis_window), or the
seat-unloaded window for chair rise. Compares
  total:   measured axial force (eKnee: sum of load cells; eTibia: Fz) vs predicted axial
           component of the knee joint reaction in the tibial frame (TIB y);
  resultant (eTibia only): measured |F| vs predicted |F|;
  medial, lateral: README regressions vs [model] medial_joint / lateral_joint, if set
           (regressions are validated for gait only).
Writes CSV, metrics JSON and a PNG to <work_dir>/validation/.

The window comes from qc_<trial>.json written by 02 for this trial. The script stops if the joint
reaction file or anything upstream of it is stale (see kneemsfe.provenance); the metrics file
carries the short hashes of the scaled model, IK, SO and JRA outputs it was computed from.
"""
from __future__ import annotations

import argparse
import json

import _common
import numpy as np
import pandas as pd

from kneemsfe.coupling.schema import opensim_to_tib
from kneemsfe.msk import runner
from kneemsfe.osimio.tables import read_storage
from kneemsfe.provenance import Provenance
from kneemsfe.validation import agreement, align


def predicted(sto, joint, side):
    jr = runner.jra_columns(sto, joint)
    Fp, _ = opensim_to_tib(jr[["fx", "fy", "fz"]].to_numpy(), np.zeros((len(jr), 3)), side)
    return jr["time"].to_numpy(), -Fp[:, 1], np.linalg.norm(Fp, axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--trial", required=True)
    ap.add_argument("--allow-stale", action="store_true", help="debugging only")
    args = ap.parse_args()
    cfg = _common.load_config(args.config)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    prov = Provenance(wd)
    prov.require("jra", args.trial, allow_stale=args.allow_stale,
                 hint=f"Rerun: python scripts/02_run_opensim.py --config {args.config} --trial {args.trial} "
                      "(add --steps as named above).")
    qc_file = wd / "opensim" / f"qc_{args.trial}.json"
    if not qc_file.exists():
        raise SystemExit(f"{qc_file} not found; run 02_run_opensim.py for {args.trial} first.")
    win = json.loads(qc_file.read_text())["analysis_window"]
    t_on, t_off = win["normalization_interval"]
    il = read_storage(wd / "opensim_inputs" / f"{args.trial}_implant.sto")
    sto = runner.find_one(wd / "opensim" / f"jra_{args.trial}", "*JointReaction*ReactionLoads*.sto")
    mcfg = cfg["model"]
    t_p, ax_p, res_p = predicted(sto, mcfg["knee_joint"], subj.implanted_side)
    pairs = [("total_axial", il["total_N"].to_numpy(), ax_p)]
    if "resultant_N" in il:
        pairs.append(("resultant", il["resultant_N"].to_numpy(), res_p))
    for lab, key in (("medial", "medial_joint"), ("lateral", "lateral_joint")):
        if mcfg.get(key):
            pairs.append((lab, il[f"{lab}_N"].to_numpy(), predicted(sto, mcfg[key], subj.implanted_side)[1]))
    bw = subj.body_mass_kg * 9.81
    out = wd / "validation"
    out.mkdir(exist_ok=True)
    res, table = {}, {}
    for label, ym, yp in pairs:
        tg, m, p = align(il["time"].to_numpy(), ym, t_p, yp, t_on, t_off)
        res[label] = agreement(m, p, bw)
        table["pct"] = np.linspace(0, 100, len(tg))
        table[f"{label}_measured_N"], table[f"{label}_predicted_N"] = m, p
    pd.DataFrame(table).to_csv(out / f"{args.trial}_contact_force.csv", index=False)
    state, why = prov.status("jra", args.trial)
    lineage = prov.lineage("jra", args.trial)
    _common.dump(out / f"{args.trial}_metrics.json", {"window": [t_on, t_off], "body_weight_N": bw,
                                                      "regression_source": subj.gc.regression_source,
                                                      "upstream_status": state, "lineage_sha256_12": lineage, **res})
    prov.record("compare", args.trial,
                inputs={"reaction_loads": sto, "implant": wd / "opensim_inputs" / f"{args.trial}_implant.sto",
                        "qc": qc_file},
                outputs={"metrics": out / f"{args.trial}_metrics.json", "curves": out / f"{args.trial}_contact_force.csv"},
                params={"window": [t_on, t_off], "upstream_status": state})
    print(json.dumps(res, indent=2))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, len(pairs), figsize=(4 * len(pairs), 3.2), sharey=True)
        for a, (label, _, _) in zip(np.atleast_1d(axs), pairs):
            a.plot(table["pct"], table[f"{label}_measured_N"] / bw, "k", label="measured")
            a.plot(table["pct"], table[f"{label}_predicted_N"] / bw, "tab:red", label="predicted")
            a.set_title(label)
            a.set_xlabel("% window")
        np.atleast_1d(axs)[0].set_ylabel("force (BW)")
        np.atleast_1d(axs)[0].legend()
        fig.text(0.005, 0.005, f"{args.trial} | upstream {state} | " + " ".join(f"{k}:{v}" for k, v in lineage.items()),
                 fontsize=5, color="0.4")
        fig.tight_layout()
        fig.savefig(out / f"{args.trial}_contact_force.png", dpi=150)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
