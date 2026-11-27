#!/usr/bin/env python
"""Aggregate RRA sensitivity results (10_rra_sensitivity.py) over trials of one subject.

Usage:  python scripts/11_rra_summary.py --config config/gc_jw.toml [--pattern ngait]

Writes validation/rra_sensitivity_<pattern>.csv (one row per trial and quantity) and prints the
mean (SD) over trials. Only trials whose "rra" provenance record is current are included.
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
from kneemsfe.validation import align


def knee(sto, joint, side):
    jr = runner.jra_columns(sto, joint)
    F, _ = opensim_to_tib(jr[["fx", "fy", "fz"]].to_numpy(), np.zeros((len(jr), 3)), side)
    return jr["time"].to_numpy(), -F[:, 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--pattern", default="ngait")
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    wd = _common.work_dir(cfg)
    val = wd / "validation"
    prov = Provenance(wd)
    rows, stale, curves = [], [], {}
    subj = _common.subject(cfg)
    bw = subj.body_mass_kg * 9.81
    osd = wd / "opensim"
    joints = {"total_axial": cfg["model"]["knee_joint"], "medial": cfg["model"].get("medial_joint"),
              "lateral": cfg["model"].get("lateral_joint")}
    meas_col = {"total_axial": "total_N", "medial": "medial_N", "lateral": "lateral_N"}
    for f in sorted(val.glob(f"*{a.pattern}*_rra_sensitivity.json")):
        tr = f.name[:-len("_rra_sensitivity.json")]
        if tr not in cfg["data"]["trials"]:     # trials no longer in the config are ignored
            continue
        state, why = prov.status("rra", tr)
        if state != "current":
            stale.append((tr, state, why))
            continue
        d = json.loads(f.read_text())
        rb, ra = d["residuals_pct"]["before_ID"], d["residuals_pct"]["after_RRA_ID"]
        rot = d["rra_kinematic_change_max"]["rotation_deg"]
        trans = d["rra_kinematic_change_max"]["translation_mm"]
        side = "_r" if "_r" in cfg["model"]["knee_joint"] else "_l"
        common = {"trial": tr, "overlap_s": d["overlap"][1] - d["overlap"][0],
                  "overlap_frac": d["overlap_fraction_of_analysis_window"],
                  "dm_kg": d["mass_change_recommended_kg"],
                  "torso_dx_mm": 1000 * d["torso_com_adjustment_m"][0], "torso_dz_mm": 1000 * d["torso_com_adjustment_m"][1],
                  "Fres_peak_before": rb["force_peak_pct"], "Fres_peak_after": ra["force_peak_pct"],
                  "Fres_rms_before": rb["force_rms_pct"], "Fres_rms_after": ra["force_rms_pct"],
                  "Mres_peak_before": rb["moment_peak_pct_hF"], "Mres_peak_after": ra["moment_peak_pct_hF"],
                  "Mres_rms_before": rb["moment_rms_pct_hF"], "Mres_rms_after": ra["moment_rms_pct_hF"],
                  "dq_max_nonfoot_deg": max(v for k, v in rot.items()
                                            if not k.startswith(("ankle", "subtalar", "mtp"))),
                  "dq_max_foot_deg": max(v for k, v in rot.items() if k.startswith(("ankle", "subtalar", "mtp"))),
                  "dq_knee_implanted_deg": rot.get(f"knee_angle{side}"),
                  "dpelvis_max_mm": max(trans.values()),
                  "so_unsolved_rra": d["so_convergence_rra"]["unsolved_frames"]}
        il = read_storage(wd / "opensim_inputs" / f"{tr}_implant.sto")
        jb = runner.find_one(osd / f"jra_{tr}", "*JointReaction*ReactionLoads*.sto")
        jr = runner.find_one(osd / f"rra_{tr}" / "jra_rra", "*JointReaction*ReactionLoads*.sto")
        for q in d["knee_force"]:
            tb, fb = knee(jb, joints[q], subj.implanted_side)
            trr, fr = knee(jr, joints[q], subj.implanted_side)
            _, m, pb = align(il.time.to_numpy(), il[meas_col[q]].to_numpy(), tb, fb, *d["overlap"])
            _, _, pr = align(il.time.to_numpy(), il[meas_col[q]].to_numpy(), trr, fr, *d["overlap"])
            curves.setdefault(q, []).append((m / bw, pb / bw, pr / bw))
        for q, v in d["knee_force"].items():
            rows.append({**common, "quantity": q,
                         "rmse_base_BW": v["baseline"]["rmse_BW"], "rmse_rra_BW": v["rra"]["rmse_BW"],
                         "bias_base_BW": v["baseline"]["bias_BW"], "bias_rra_BW": v["rra"]["bias_BW"],
                         "r_base": v["baseline"]["pearson_r"], "r_rra": v["rra"]["pearson_r"],
                         "diff_rms_BW": v["rra_minus_baseline_rms_BW"], "diff_max_BW": v["rra_minus_baseline_max_abs_BW"],
                         "rmse_inert_BW": v["inertial_only"]["rmse_BW"],
                         "diff_inert_rms_BW": v["inertial_only_minus_baseline_rms_BW"],
                         "diff_inert_max_BW": v["inertial_only_minus_baseline_max_abs_BW"]})
    for tr, state, why in stale:
        print(f"excluded {tr}: {state}: {'; '.join(dict.fromkeys(why))}")
    if not rows:
        raise SystemExit("no current RRA sensitivity results")
    tab = pd.DataFrame(rows)
    out = val / f"rra_sensitivity_{a.pattern}.csv"
    tab.to_csv(out, index=False)
    pd.set_option("display.width", 200)
    first = tab.drop_duplicates("trial")
    cols = [c for c in first.columns if c not in ("trial", "quantity") and not c.startswith(("rmse", "bias", "r_", "diff"))]
    print(f"{first.trial.nunique()} trials\n" + first[cols].agg(["mean", "std", "min", "max"]).T.round(2).to_string())
    kf = ["rmse_base_BW", "rmse_rra_BW", "rmse_inert_BW", "diff_inert_rms_BW", "diff_inert_max_BW", "bias_base_BW", "bias_rra_BW", "r_base", "r_rra", "diff_rms_BW", "diff_max_BW"]
    print(tab.groupby("quantity")[kf].agg(["mean", "std"]).round(2).T.to_string())
    print(f"written {out}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        qs = [q for q in ("total_axial", "medial", "lateral") if q in curves]
        fig, axs = plt.subplots(1, len(qs), figsize=(4 * len(qs), 3.3), sharey=True)
        for ax, q in zip(np.atleast_1d(axs), qs):
            arr = np.array(curves[q])                       # trials x 3 x samples
            x = np.linspace(0, 100, arr.shape[2])
            for k, col, lab in ((0, "k", "measured"), (1, "tab:red", "baseline (IK)"), (2, "tab:blue", "RRA")):
                mu, sd = arr[:, k].mean(0), arr[:, k].std(0)
                ax.plot(x, mu, color=col, label=lab)
                ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.12, lw=0)
            ax.set_title(f"{q} (n = {arr.shape[0]})")
            ax.set_xlabel("% of compared interval")
        np.atleast_1d(axs)[0].set_ylabel("force (BW)")
        np.atleast_1d(axs)[0].legend(fontsize=8)
        fig.suptitle(f"{subj.sid}: knee contact force, IK vs RRA kinematics (interval: implanted stance with all "
                     "external loads measured)", fontsize=8)
        fig.tight_layout()
        fig.savefig(val / f"rra_sensitivity_{a.pattern}.png", dpi=150)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
