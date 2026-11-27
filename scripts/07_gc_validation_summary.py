#!/usr/bin/env python
"""Summarize predicted vs measured contact force over all compared trials of one subject.

Usage:  python scripts/07_gc_validation_summary.py --config config/gc_jw.toml [--pattern ngait]

Reads <work_dir>/validation/<trial>_metrics.json and <trial>_contact_force.csv written by
04_gc_compare_contact_force.py. Writes validation/summary_<pattern>.csv (one row per trial and
quantity) and summary_<pattern>.png (measured and predicted mean +/- SD over the window, in BW).

Only trials listed in [data] trials are summarized; of these, only those whose whole chain (conversion, scaling, IK, SO, JRA, comparison) is current enter the
summary, and all of them must share one scaled model; otherwise the script stops and lists what
is stale (see kneemsfe.provenance).
"""
from __future__ import annotations

import argparse
import json

import _common
import numpy as np
import pandas as pd

from kneemsfe.provenance import Provenance


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--pattern", default="ngait")
    ap.add_argument("--allow-stale", action="store_true", help="debugging only")
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    subj = _common.subject(cfg)
    val = _common.work_dir(cfg) / "validation"
    bw = subj.body_mass_kg * 9.81
    rows, curves = [], {}
    prov = Provenance(_common.work_dir(cfg))
    stale, models = [], set()
    listed = set(cfg["data"]["trials"])
    for mf in sorted(val.glob(f"*{a.pattern}*_metrics.json")):
        trial = mf.name[:-len("_metrics.json")]
        if trial not in listed:          # results of trials no longer in the config are ignored
            continue
        state, why = prov.status("compare", trial)
        if state != "current":
            stale.append((trial, state, list(dict.fromkeys(why))))
            if not a.allow_stale:
                continue
        m = json.loads(mf.read_text())
        models.add(m.get("lineage_sha256_12", {}).get("scale"))
        df = pd.read_csv(val / f"{trial}_contact_force.csv")
        for q in ("total_axial", "medial", "lateral", "resultant"):
            if q not in m:
                continue
            rows.append({"trial": trial, "quantity": q, **{k: v for k, v in m[q].items()}})
            curves.setdefault(q, []).append((df[f"{q}_measured_N"].to_numpy() / bw, df[f"{q}_predicted_N"].to_numpy() / bw))
    if stale:
        print("NOT CURRENT (excluded unless --allow-stale):")
        for trial, state, why in stale:
            print(f"  {trial}: {state}\n    - " + "\n    - ".join(why))
        if not a.allow_stale:
            raise SystemExit("Summary not written: every trial must be current. Rerun the trials listed above.")
    if not rows:
        raise SystemExit(f"no metrics matching '{a.pattern}' in {val}")
    if len(models) > 1:
        raise SystemExit(f"Trials were computed with different scaled models {sorted(map(str, models))}; rerun them.")
    stamp = f"scaled model {next(iter(models))}" + ("; STALE INPUTS ALLOWED" if stale else "")
    tab = pd.DataFrame(rows)
    tab["scaled_model_sha256_12"] = next(iter(models))
    tab["upstream_status"] = "stale allowed" if stale else "current"
    tab.to_csv(val / f"summary_{a.pattern}.csv", index=False)
    cols = [c for c in ("rmse_BW", "bias_BW", "pearson_r", "peak1_err_BW", "peak2_err_BW") if c in tab]
    agg = tab.groupby("quantity")[cols].agg(["mean", "std"]).round(2)
    print(f"{subj.sid}: {tab.trial.nunique()} trials\n{agg.to_string()}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        qs = list(curves)
        fig, axs = plt.subplots(1, len(qs), figsize=(4 * len(qs), 3.3), sharey=True)
        for ax, q in zip(np.atleast_1d(axs), qs):
            M = np.array([c[0] for c in curves[q]])
            P = np.array([c[1] for c in curves[q]])
            x = np.linspace(0, 100, M.shape[1])
            for arr, col, lab in ((M, "k", "measured"), (P, "tab:red", "predicted")):
                mu, sd = arr.mean(0), arr.std(0)
                ax.plot(x, mu, col, label=lab)
                ax.fill_between(x, mu - sd, mu + sd, color=col, alpha=0.15, lw=0)
            ax.set_title(f"{q} (n = {len(M)})")
            ax.set_xlabel("% stance")
        np.atleast_1d(axs)[0].set_ylabel("force (BW)")
        np.atleast_1d(axs)[0].legend(fontsize=8)
        fig.suptitle(f"{subj.sid}: OpenSim (Lerner model, static optimization) vs instrumented implant", fontsize=9)
        fig.text(0.005, 0.005, stamp, fontsize=5, color="0.4")
        fig.tight_layout()
        fig.savefig(val / f"summary_{a.pattern}.png", dpi=150)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
