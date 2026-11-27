#!/usr/bin/env python
"""Probabilistic MS analysis: propagate parameter uncertainty to knee contact force (knee-msk).

Usage:
  python scripts/30_ms_uncertainty.py --config config/k8l_sample.toml [--n 50] [--design lhs|mc|saltelli] [--jobs 4]
  python scripts/30_ms_uncertainty.py --config ... --export-only     # job table for HPC array runs

Each sample perturbs the scaled model (scripts/02 must have run) according to [[uq.params]]
in the config (marker placement, muscle parameters, compartment contact points, ...),
reruns IK -> SO -> JRA over the implanted-leg stance, and stores the knee resultant force
on 101 stance points. Outputs in <work_dir>/uq/: samples.csv, parameters.csv, forces.npy,
bounds plot (5-95 %), rank-correlation sensitivity, and Sobol indices for --design saltelli.
Approach after Myers et al. (Ann Biomed Eng 2015) and the Denver Probabilistic Tool.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import _common
import numpy as np
import pandas as pd

from kneemsfe.coupling.osim_xml import perturb
from kneemsfe.msk.workflow import knee_resultant_on_grid, run_chain
from kneemsfe.uq import runner as uqrun
from kneemsfe.uq.sampling import Param, bounds, latin_hypercube, monte_carlo, rank_correlation, saltelli, sobol_indices
from kneemsfe import viz


def build_params(cfg) -> list[Param]:
    out = []
    for p in cfg["uq"]["params"]:
        out.append(Param(p["name"], p["dist"], p["a"], p["b"], p.get("lo", -np.inf), p.get("hi", np.inf),
                         p.get("unit", ""), p.get("source", "assumption"), dict(p["target"])))
    return out


def one_sample(job: dict):
    i, values, ctx = job["i"], job["values"], job["ctx"]
    sdir = Path(ctx["out"]) / f"s{i:04d}"
    sdir.mkdir(parents=True, exist_ok=True)
    edits = [dict(t, value=values[name]) for name, t in ctx["targets"].items()]
    model = perturb(ctx["scaled"], sdir / "model.osim", edits)
    try:
        r = run_chain(model, Path(ctx["inp"]), sdir, trial=ctx["trial"], t_window=tuple(ctx["window"]),
                      knee_joint=ctx["knee_joint"], feet_bodies=ctx["feet"], cutoff_hz=ctx["cutoff"],
                      extra_bodies=ctx.get("extra_bodies"), no_reserve=tuple(ctx.get("no_reserve", ())))
        F = knee_resultant_on_grid(r["jra"], ctx["knee_joint"], *ctx["stance"])
        return {"i": i, "ok": True, "F": F.tolist(), "ik_rms_mean_m": r["ik_error"]["rms_mean_m"]}
    except Exception as exc:  # keep the batch running; failed samples are reported
        return {"i": i, "ok": False, "error": repr(exc)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--design", default=None, choices=["lhs", "mc", "saltelli"])
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--trial", default="gait")
    ap.add_argument("--export-only", action="store_true")
    args = ap.parse_args()
    cfg = _common.load_config(args.config)
    uq = cfg.get("uq", {})
    if not uq.get("params"):
        raise SystemExit("Define [[uq.params]] in the config.")
    params = build_params(cfg)
    n = args.n or uq.get("n", 50)
    design = args.design or uq.get("design", "lhs")
    seed = uq.get("seed", 0)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    out = wd / "uq"
    out.mkdir(exist_ok=True)

    if design == "saltelli":
        sd = saltelli(params, n, seed)
        X = sd.stacked()
    else:
        X = (latin_hypercube if design == "lhs" else monte_carlo)(params, n, seed)
    uqrun.export_job_table(out / "samples.csv", params, X)
    uqrun.parameter_table(params).to_csv(out / "parameters.csv", index=False)
    print(f"{len(X)} samples ({design}) written to {out / 'samples.csv'}")
    if args.export_only:
        return

    qc = json.loads((wd / "opensim" / "qc.json").read_text())
    win = qc["analysis_window"]
    ctx = {"out": str(out), "scaled": str(wd / "opensim" / "scaled.osim"), "inp": str(wd / "opensim_inputs"),
           "trial": args.trial, "window": [win["t0"], win["t1"]],
           "stance": win.get("normalization_interval") or win["implanted_stance"],
           "knee_joint": cfg["model"]["knee_joint"], "feet": cfg["model"]["feet_bodies"],
           "cutoff": cfg["opensim"]["coordinate_cutoff_hz"],
           "targets": {p.name: p.target for p in params},
           "no_reserve": list(cfg["opensim"].get("no_reserve_coordinates", [])),
           "extra_bodies": json.loads((wd / "opensim_inputs" / "conversion_meta.json").read_text())
                           .get(args.trial, {}).get("load_bodies")}
    jobs = [{"i": i, "values": {p.name: float(v) for p, v in zip(params, x)}, "ctx": ctx} for i, x in enumerate(X)]
    if args.jobs > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(args.jobs) as ex:
            res = list(ex.map(one_sample, jobs))
    else:
        res = [one_sample(j) for j in jobs]
    ok = [r for r in res if r["ok"]]
    failed = [r for r in res if not r["ok"]]
    print(f"{len(ok)} samples succeeded, {len(failed)} failed")
    if failed:
        pd.DataFrame(failed).to_csv(out / "failed.csv", index=False)
    Fall = np.full((len(X), 101), np.nan)
    for r in ok:
        Fall[r["i"]] = r["F"]
    np.save(out / "forces.npy", Fall)
    bw = subj.body_mass_kg * 9.81
    pct = np.linspace(0, 100, 101)
    b = bounds(Fall / bw)
    viz.band_plot(out / "knee_force_bounds.png", pct, {"Resultant TF force": b}, "Stance (%)", "Force (BW)")
    good = np.all(np.isfinite(Fall), axis=1)
    peak = np.nanmax(Fall[good], axis=1)
    summary = {"n_ok": int(good.sum()), "peak_force_BW_p05_p95": np.percentile(peak / bw, [5, 95]).tolist()}
    if design != "saltelli":
        rc = rank_correlation(X[good], peak)
        summary["rank_correlation_peak"] = dict(zip([p.name for p in params], rc.tolist()))
    else:
        if not good.all():
            raise SystemExit("Sobol indices need every Saltelli sample; rerun the failed samples (failed.csv).")
        yA, yB, yAB = sd.split(Fall.max(axis=1))
        S = sobol_indices(yA, yB, yAB, n_boot=200)
        summary["sobol_peak"] = {p.name: {"S1": float(s1), "ST": float(st)} for p, s1, st in zip(params, S["S1"], S["ST"])}
        viz.sensitivity_bars(out / "sobol_peak_force.png", [p.name for p in params], S["S1"], S["ST"],
                             "Peak tibiofemoral force")
    _common.dump(out / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
