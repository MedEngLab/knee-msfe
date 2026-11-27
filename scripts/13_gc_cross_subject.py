#!/usr/bin/env python
"""Cross-subject table of the Grand Challenge validation, from current result files only.

Usage:  python scripts/13_gc_cross_subject.py --configs config/gc_jw.toml config/gc_sc.toml \
            config/gc_ps.toml config/gc_dm.toml [--out ../../work/GC_SUMMARY.md]

For each subject reads validation/summary_ngait.csv, summary_chairrise.csv, checks.json,
rra_sensitivity_ngait.csv and opensim_inputs/conversion_summary.csv, refuses to run if any
reported step is not current (provenance), and writes one Markdown file (default: GC_SUMMARY.md
next to the subjects' work folders) plus a CSV with the same numbers. Numbers and definitions only.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import _common
import pandas as pd

from kneemsfe.provenance import Provenance

Q = ("total_axial", "medial", "lateral")


def ms(s, nd=2):
    s = pd.Series(s).dropna()
    if not len(s):
        return "–"
    f = lambda x: (lambda v: v[1:] if v.startswith("-") and float(v) == 0 else v)(f"{x:.{nd}f}")  # noqa: E731
    return f"{f(s.mean())} ± {f(s.std())}" if len(s) > 1 else f(s.iloc[0])


def _doc_mass(subj):
    from kneemsfe.gc.subjects import SUBJECTS as GC
    return GC[subj.sid].mass_kg


def table(rows, head):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    subjects, bad = [], []
    for c in a.configs:
        cfg = _common.load_config(c)
        subj, wd = _common.subject(cfg), _common.work_dir(cfg)
        prov = Provenance(wd)
        val = wd / "validation"
        has_rra = (val / "rra_sensitivity_ngait.csv").exists()
        for t in cfg["data"]["trials"]:
            for step in ("compare", "checks") + (("rra",) if has_rra and "ngait" in t.lower() else ()):
                st, _ = prov.status(step, t)
                if st != "current":
                    bad.append(f"{subj.sid} {t} {step}: {st}")
        rec = prov.load("compare", cfg["data"]["trials"][0]) or {}
        subjects.append((cfg, subj, wd, has_rra, (rec.get("software") or {}).get("opensim")))
    if bad:
        raise SystemExit("not written; not current:\n  " + "\n  ".join(bad))

    acc, chair, chk, rra, notes, rows_csv = [], [], [], [], [], []
    for cfg, subj, wd, has_rra, osv in subjects:
        val = wd / "validation"
        g = pd.read_csv(val / "summary_ngait.csv")
        n = g.trial.nunique()
        for q in Q:
            d = g[g.quantity == q]
            acc.append([subj.sid if q == "total_axial" else "", n if q == "total_axial" else "", q,
                        ms(d.rmse_BW), ms(d.bias_BW), ms(d.pearson_r), ms(d.peak1_err_BW), ms(d.peak2_err_BW)])
            rows_csv.append({"subject": subj.sid, "task": "gait", "n": n, "quantity": q,
                             **{f"{k}_mean": d[k].mean() for k in ("rmse_BW", "bias_BW", "pearson_r", "peak1_err_BW", "peak2_err_BW")},
                             **{f"{k}_sd": d[k].std() for k in ("rmse_BW", "bias_BW", "pearson_r", "peak1_err_BW", "peak2_err_BW")}})
        if (val / "summary_chairrise.csv").exists() and any("chairrise" in t.lower() for t in cfg["data"]["trials"]):
            c = pd.read_csv(val / "summary_chairrise.csv")
            d = c[c.quantity == "total_axial"]
            chair.append([subj.sid, d.trial.iloc[0], ms(d.rmse_BW), ms(d.bias_BW), ms(d.pearson_r),
                          ms(d.peak1_err_BW), ms(d.peak2_err_BW)])
            rows_csv.append({"subject": subj.sid, "task": "chair rise", "n": 1, "quantity": "total_axial",
                             **{f"{k}_mean": d[k].iloc[0] for k in ("rmse_BW", "bias_BW", "pearson_r", "peak1_err_BW", "peak2_err_BW")}})
        else:
            chair.append([subj.sid, "none analyzed", "–", "–", "–", "–", "–"])
        cj = json.loads((val / "checks.json").read_text())
        gt = [t for t in cfg["data"]["trials"] if "ngait" in t.lower()]
        cv = [cj[t]["convergence"] for t in gt]
        res = [cj[t]["residuals"]["covered"] for t in gt]
        sat = sorted({m for t in gt for m in cj[t]["saturated_muscles"]})
        # reserve criterion of solution_checks (peak and RMS < 5 % of net joint moment)
        rv = [(t, c, v["peak_pct"]) for t in gt for c, v in cj[t]["reserves"].items() if v["peak_pct"] is not None]
        nfail = sum(not cj[t]["reserves_ok"] for t in gt)
        wt, wc, wp = max(rv, key=lambda x: x[2]) if rv else ("", "", float("nan"))
        resv = f"{nfail} of {len(gt)}; worst {wc} {wp:.1f}"
        chk.append([subj.sid, sum(x["frames"] for x in cv), sum(x["optimizer_warnings"] for x in cv),
                    sum(x["unsolved_frames"] for x in cv),
                    ms([r["force_peak_pct"] for r in res], 1), ms([r["force_rms_pct"] for r in res], 1),
                    ms([r["moment_peak_pct_of_h_F"] for r in res], 1), ms([r["moment_rms_pct_of_h_F"] for r in res], 1),
                    resv, ", ".join(sat) or "none"])
        if has_rra:
            r = pd.read_csv(val / "rra_sensitivity_ngait.csv")
            f = r.drop_duplicates("trial")
            for q in Q:
                d = r[r.quantity == q]
                rra.append([subj.sid if q == "total_axial" else "", q, ms(d.rmse_base_BW), ms(d.rmse_rra_BW),
                            ms(d.diff_rms_BW), ms(d.diff_max_BW),
                            ms(f.overlap_frac * 100, 0) if q == "total_axial" else "",
                            ms(f.dm_kg, 2) if q == "total_axial" else "",
                            ms(f.dpelvis_max_mm, 0) if q == "total_axial" else ""])
        cs = pd.read_csv(wd / "opensim_inputs" / "conversion_summary.csv")
        rem = {}                                         # "marker (action)": number of trials
        for t, m in zip(cs.trial, cs.get("markers_removed", pd.Series(dtype=str)).fillna("")):
            if t not in cfg["data"]["trials"] or not isinstance(m, str):
                continue
            for item in {re.sub(r", \d+%\)", ")", x.strip()) for x in m.split(";") if x.strip()}:
                rem[item] = rem.get(item, 0) + 1
        pers = cfg["model"].get("personalization")
        level = ("knee generic (Level 0)" if not pers else
                 "knee personalized (Level 1): {:+.2f}/{:+.2f} deg femoral/tibial varus(+), contact {:.1f}/{:.1f} mm "
                 "medial/lateral, source: {}".format(pers["femoral_varus_deg"], pers["tibial_varus_deg"],
                                                    pers["medial_contact_mm"], pers["lateral_contact_mm"], pers.get("source", "")))
        mass = (f"{subj.body_mass_kg} kg" if subj.body_mass_source == "competition data description" else
                f"{subj.body_mass_kg} kg from {subj.body_mass_source}, documented {_doc_mass(subj)} kg")
        oc = cfg["opensim"]
        if oc.get("so_method", "opensim") == "python":
            b = oc.get("emg_upper_bound")
            if b == "rule":
                sels = []
                for jf in sorted((_common.work_dir(cfg) / "opensim").glob("emg_rule_selection_*.json")):
                    js = json.loads(jf.read_text())
                    sels.append(f"{jf.stem.split('_')[-1]} {', '.join(js['selected']) or 'none'}")
                b = (f"implant-blind rule (candidates {oc.get('emg_rule_candidates', 'all')}, delta "
                     f"{oc.get('emg_rule_delta', 0.10)}, {float(oc.get('emg_rule_fraction', 0.10)) * 100:g} % of frames); selected: "
                     + ("; ".join(sels) if sels else "not run"))
            level += ("; static optimization in Python (kneemsfe.msk.emg_so)" +
                      (f", activation bounded by normalized EMG: {b if isinstance(b, str) else ', '.join(b)}" if b else ""))
        gs = cfg["data"].get("grf_sign")
        grfc = (" Ground reaction force correction: lab force sign (x, y, z) = "
                f"({', '.join(f'{float(v):+g}' for v in gs)}) on all plates." if gs and any(float(v) != 1 for v in gs) else "")
        fc_c = float(cfg["opensim"]["coordinate_cutoff_hz"]); fc_g = float(cfg["data"].get("grf_cutoff_hz", fc_c))
        level += f"; low-pass {fc_g:g} Hz ground reaction forces, {fc_c:g} Hz coordinates"
        fs = cfg["model"].get("max_isometric_force_scale")
        if fs is not None and float(fs) != 1.0:
            level += f"; maximum isometric force of every muscle x{float(fs):g} ({cfg['model'].get('max_isometric_force_source', '')})"
        notes.append(f"- **{subj.sid}** ({subj.implanted_side} knee, {mass}; OpenSim {osv}; {level}). "
                     f"Measured loads: {subj.gc.regression_source}. Trials: {', '.join(cfg['data']['trials'])}."
                     + (" Marker corrections: " + "; ".join(f"{k}, {v} of {len(cfg['data']['trials'])} trials"
                                                  for k, v in sorted(rem.items())) + "." if rem else "") + grfc)

    out = Path(a.out) if a.out else subjects[0][2].parent / "GC_SUMMARY.md"
    L = ["# Grand Challenge: OpenSim knee contact force vs instrumented implants", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/13_gc_cross_subject.py` from the "
         "subjects' current result files; per-subject definitions and per-trial values in each `work/gc_<ID>/RESULTS.md`. "
         "Regenerate after any rerun; do not edit by hand.", "",
         "Lerner et al. (2015) model, scaled; static optimization and joint reaction analysis. "
         "Forces in body weights (BW); bias = predicted − measured; peak 1 / peak 2 error = maximum predicted − "
         "maximum measured in the first / second half of implanted stance. Mean ± SD over trials.", "",
         "## Subjects and data", "", *notes, "",
         "## Gait: agreement with the implant", "",
         table(acc, ["subject", "trials", "quantity", "RMSE", "bias", "r", "peak 1 error", "peak 2 error"]), "",
         "## Chair rise: total axial force (seat-unloaded window)", "",
         table(chair, ["subject", "trial", "RMSE", "bias", "r", "peak 1 error", "peak 2 error"]), "",
         "## Gait: solution checks", "",
         "Residuals where every foot on the ground is on a force plate; force as % of peak net external force F, "
         "moment as % of COM height × F; Hicks et al. (2015): ≤ 5 % and ≤ 1 % (peak and RMS). "
         "Reserves: trials with a reserve torque of the implanted leg ≥ 5 % of the net joint moment "
         "(peak or RMS), and the largest reserve peak (% of net moment peak). Saturated: activation ≥ 0.95 "
         "in any frame.", "",
         table(chk, ["subject", "SO frames", "optimizer warnings", "unsolved frames", "resid. force peak (%)",
                     "resid. force RMS (%)", "resid. moment peak (%)", "resid. moment RMS (%)",
                     "reserves ≥ 5 % (trials)", "saturated muscles, implanted leg (any trial)"]), ""]
    if rra:
        L += ["## Gait: sensitivity to residual reduction (RRA)", "",
              "Comparison restricted to the part of implanted stance with all external loads measured.", "",
              table(rra, ["subject", "quantity", "RMSE, IK", "RMSE, RRA", "RRA − IK, RMS", "RRA − IK, max",
                          "stance covered (%)", "RRA mass change (kg)", "pelvis shift (mm)"]), ""]
    out.write_text("\n".join(L) + "\n")
    pd.DataFrame(rows_csv).to_csv(out.with_suffix(".csv"), index=False)
    print(f"written {out} and {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
