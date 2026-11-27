#!/usr/bin/env python
"""RQ1 on the sample: predicted (OpenSim JRA) vs measured (implant) contact force in stance.

Usage:  python scripts/04_compare_contact_force.py --config config/k8l_sample.toml [--trial gait]

Compares the resultant force magnitude (frame-independent) and the axial component
(TIB y) over the implanted-leg stance, resampled to 101 points. Writes CSV, JSON metrics
and, if matplotlib is available, a PNG to <work_dir>/validation/.
"""
from __future__ import annotations

import argparse
import json

import _common
import numpy as np
import pandas as pd

from kneemsfe.cams.io import read_cams_csv
from kneemsfe.coupling.schema import jwi_to_tib, opensim_to_tib
from kneemsfe.msk import runner
from kneemsfe.validation import agreement, align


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
    t_on, t_off = max(stance, key=lambda s: s[1] - s[0])

    il = read_cams_csv(cfg["data"][f"{args.trial}_csv_file"]).implant_loads()
    sgn = cfg["implant"].get("force_sign", 1.0)
    Fm, _ = jwi_to_tib(sgn * il[["Fx", "Fy", "Fz"]].to_numpy(), np.zeros((len(il), 3)))
    sto = runner.find_one(wd / "opensim" / f"jra_{args.trial}", "*JointReaction*ReactionLoads*.sto")
    jr = runner.jra_columns(sto, cfg["model"]["knee_joint"])
    Fp, _ = opensim_to_tib(jr[["fx", "fy", "fz"]].to_numpy(), np.zeros((len(jr), 3)), subj.implanted_side)

    bw = subj.body_mass_kg * 9.81
    out = wd / "validation"
    out.mkdir(exist_ok=True)
    res, table = {}, {}
    for label, ym, yp in (("resultant", np.linalg.norm(Fm, axis=1), np.linalg.norm(Fp, axis=1)),
                          ("axial", -Fm[:, 1], -Fp[:, 1])):
        tg, m, p = align(il["time"].to_numpy(), ym, jr["time"].to_numpy(), yp, t_on, t_off)
        res[label] = agreement(m, p, bw)
        table["stance_pct"] = np.linspace(0, 100, len(tg))
        table[f"{label}_measured_N"], table[f"{label}_predicted_N"] = m, p
    pd.DataFrame(table).to_csv(out / f"{args.trial}_contact_force.csv", index=False)
    _common.dump(out / f"{args.trial}_rq1_metrics.json", {"stance": [t_on, t_off], "body_weight_N": bw, **res})
    print(json.dumps(res, indent=2))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 3.5))
        ax.plot(table["stance_pct"], table["axial_measured_N"] / bw, label="Measured (implant)")
        ax.plot(table["stance_pct"], table["axial_predicted_N"] / bw, label="Predicted (OpenSim JRA)")
        ax.set_xlabel("Stance (%)")
        ax.set_ylabel("Axial tibiofemoral force (BW)")
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(out / f"{args.trial}_contact_force.png", dpi=200)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
