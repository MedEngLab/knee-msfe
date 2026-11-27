#!/usr/bin/env python
"""Pre-specified sensitivity of the Grand Challenge results to the static (calibration) fit.

Usage:  python scripts/15_calibration_sensitivity.py --configs config/gc_jw_cal.toml config/gc_sc_cal.toml \
            config/gc_ps_cal.toml config/gc_dm_cal.toml [--out ../../work/GC_CALIBRATION_SENSITIVITY.md]
        Level 1: --configs config/gc_{jw,sc,dm}_l1_cal.toml --out ../../work/GC_CALIBRATION_SENSITIVITY_L1.md

Each variant config extends a subject config (`base_config_file`) and changes one pre-specified
setting (calibration: the static fit, `gc_<id>_cal.toml`; also used for the body-mass sensitivity,
`gc_ps_mass75.toml`, with --title); both are run in full with scripts/run_gc_subject.sh. For every trial the predicted contact forces of
the variant and the reference run are compared on the common 101-point interval (implanted stance for
gait, seat-unloaded window for chair rise): RMS and maximum of the predicted-force difference, and the
change in the agreement metrics (variant - reference). Also reported: the change in the static pose and
the gait marker error. Refuses to run if a reported step of either run is not current (provenance).
Writes one Markdown file and a per-trial CSV. Numbers and definitions only.

Rationale (2026-11-13 scratch tests, OpenSim 4.6): with the static fit as configured, heel and toe
marker weights of 1 instead of 10 changed the static pose by up to 2.4 deg (ankle) and 10.6 deg (hip
rotation) and the second-peak error by up to 0.67 BW per trial (PS), through the gastrocnemius-soleus
partition of the plantarflexor moment.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import _common
import numpy as np
import pandas as pd

from kneemsfe.osimio.tables import read_storage
from kneemsfe.provenance import Provenance

Q = ("total_axial", "medial", "lateral")
METRICS = ("rmse_BW", "bias_BW", "peak1_err_BW", "peak2_err_BW")
POSE = ("hip_flexion", "hip_adduction", "hip_rotation", "knee_angle", "ankle_angle", "subtalar_angle", "mtp_angle")


def ms(s, nd=2):
    s = pd.Series(s).dropna()
    if not len(s):
        return "–"
    f = lambda x: (lambda v: v[1:] if v.startswith("-") and float(v) == 0 else v)(f"{x:.{nd}f}")  # noqa: E731
    return f"{f(s.mean())} ± {f(s.std())}" if len(s) > 1 else f(s.iloc[0])


def table(rows, head):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def static_pose_deg(wd: Path) -> dict:
    """Static (marker placement) pose in degrees; the .static.mot file is in radians."""
    x = read_storage(wd / "opensim" / "scaled.static.mot").iloc[0]
    return {c.split("/")[3]: float(np.rad2deg(x[c])) for c in x.index
            if c.endswith("/value") and c.split("/")[3].rsplit("_", 1)[0] in POSE}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True, help="variant configs (with base_config_file)")
    ap.add_argument("--out")
    ap.add_argument("--title", default="the static fit", help="what the variant changes, for the report title")
    a = ap.parse_args()

    pairs, bad = [], []
    for c in a.configs:
        var = _common.load_config(c)
        if "_base_config_path" not in var:
            raise SystemExit(f"{c}: not a variant config (no base_config_file)")
        ref = _common.load_config(var["_base_config_path"])
        if var["data"]["trials"] != ref["data"]["trials"]:
            raise SystemExit(f"{c}: trials differ from {var['_base_config_path'].name}")
        for cfg in (ref, var):
            prov = Provenance(_common.work_dir(cfg))
            for t in cfg["data"]["trials"]:
                for step in ("compare", "checks"):
                    st, _ = prov.status(step, t)
                    if st != "current":
                        bad.append(f"{_common.work_dir(cfg).name} {t} {step}: {st}")
        pairs.append((ref, var))
    if bad:
        raise SystemExit("not written; not current:\n  " + "\n  ".join(bad))

    rows, notes, moved = [], [], []
    for ref, var in pairs:
        subj = _common.subject(ref)
        bw = subj.body_mass_kg * 9.81
        wr, wv = _common.work_dir(ref), _common.work_dir(var)
        for t in ref["data"]["trials"]:
            task = "gait" if "ngait" in t.lower() else "chair rise"
            fr, fv = wr / "validation" / f"{t}_contact_force.csv", wv / "validation" / f"{t}_contact_force.csv"
            if not (fr.exists() and fv.exists()):
                continue
            cr, cv = pd.read_csv(fr), pd.read_csv(fv)
            ir = json.loads((wr / "opensim" / f"qc_{t}.json").read_text())["analysis_window"]["normalization_interval"]
            iv = json.loads((wv / "opensim" / f"qc_{t}.json").read_text())["analysis_window"]["normalization_interval"]
            if max(abs(ir[0] - iv[0]), abs(ir[1] - iv[1])) > 0.01:
                moved.append(f"{subj.sid} {t}: {ir[0]:.2f}-{ir[1]:.2f} s vs {iv[0]:.2f}-{iv[1]:.2f} s")
            mr = json.loads((wr / "validation" / f"{t}_metrics.json").read_text())
            mv = json.loads((wv / "validation" / f"{t}_metrics.json").read_text())
            for q in Q:
                if f"{q}_predicted_N" not in cr:
                    continue
                d = (cv[f"{q}_predicted_N"].to_numpy() - cr[f"{q}_predicted_N"].to_numpy()) / bw
                row = {"subject": subj.sid, "task": task, "trial": t, "quantity": q,
                       "dpred_rms_BW": float(np.sqrt(np.mean(d ** 2))), "dpred_max_BW": float(np.max(np.abs(d)))}
                for k in METRICS:
                    a0, a1 = (mr.get(q) or {}).get(k), (mv.get(q) or {}).get(k)
                    row[f"{k}_ref"], row[f"{k}_var"] = a0, a1
                    row[f"d_{k}"] = None if a0 is None or a1 is None else a1 - a0
                rows.append(row)
        p0, p1 = static_pose_deg(wr), static_pose_deg(wv)
        dp = sorted(((k, p1[k] - p0[k]) for k in p0 if k in p1), key=lambda kv: -abs(kv[1]))
        gait = [t for t in ref["data"]["trials"] if "ngait" in t.lower()]
        ik = lambda wd: np.mean([json.loads((wd / "opensim" / f"qc_{t}.json").read_text())[f"ik_{t}"]["rms_mean_m"]  # noqa: E731
                                 for t in gait]) * 1000
        sv = _common.subject(var)
        mass_note = ("" if sv.body_mass_kg == subj.body_mass_kg else
                     f" Body mass {subj.body_mass_kg:.1f} kg (reference) vs {sv.body_mass_kg:.1f} kg (variant): predicted-force "
                     "differences are divided by the reference body weight; agreement metrics use each run's own.")
        pers = ref["model"].get("personalization")
        level = "Level 0, generic knee" if not pers else "Level 1, personalized knee"
        notes.append(f"- **{subj.sid}** ({level}): `{Path(var['_config_path']).name}` vs "
                     f"`{Path(ref['_config_path']).name}` ({var.get('variant', '')}). Static pose change (deg), largest: "
                     + ", ".join(f"{k} {v:+.1f}" for k, v in dp[:4])
                     + f". Gait marker error {ik(wr):.2f} → {ik(wv):.2f} mm." + mass_note)

    df = pd.DataFrame(rows)
    tab = []
    for (sid, task), g in df.groupby(["subject", "task"], sort=False):
        for q in Q:
            d = g[g.quantity == q]
            if not len(d):
                continue
            tab.append([sid if q == "total_axial" else "", task if q == "total_axial" else "",
                        d.trial.nunique() if q == "total_axial" else "", q,
                        ms(d.dpred_rms_BW), f"{d.dpred_max_BW.max():.2f}",
                        ms(d.d_bias_BW), ms(d.d_peak1_err_BW), ms(d.d_peak2_err_BW),
                        f"{np.nanmax(np.abs(d.d_peak2_err_BW.astype(float))):.2f}"])
    out = Path(a.out) if a.out else _common.work_dir(pairs[0][0]).parent / "GC_CALIBRATION_SENSITIVITY.md"
    L = [f"# Grand Challenge: sensitivity of predicted knee contact force to {a.title}", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/15_calibration_sensitivity.py` "
         "from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit "
         "by hand.", "",
         "Variant: the change stated per subject below; everything else identical, including the "
         "experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on "
         "the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in "
         "body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. "
         "Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of "
         "the interval.", "",
         "## Runs", "", *notes, "",
         "## Change in predicted contact force and agreement metrics", "",
         table(tab, ["subject", "task", "trials", "quantity", "Δ predicted, RMS", "Δ predicted, max",
                     "Δ bias", "Δ peak 1 error", "Δ peak 2 error", "largest abs. Δ peak 2 error"]), "",
         *(["Comparison interval differs between the runs (the variant changes event detection, e.g. seat contact, "
            "which uses body mass), so the 101-point differences of these trials are not like-for-like: "
            + "; ".join(moved) + "."] if moved else [])]
    out.write_text("\n".join(L) + "\n")
    df.to_csv(out.with_suffix(".csv"), index=False)
    print(f"written {out} and {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
