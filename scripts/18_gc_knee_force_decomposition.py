#!/usr/bin/env python
"""Muscle contributions to the predicted knee contact force at the two peaks of every trial.

Usage:  python scripts/18_gc_knee_force_decomposition.py --configs config/gc_jw.toml config/gc_sc.toml \
            config/gc_ps.toml config/gc_dm.toml [--out ../../work/GC_DECOMPOSITION.md]

Per trial and peak (maximum predicted total force in the first and second half of the comparison
interval): axial contributions of quadriceps, hamstrings, gastrocnemius and other knee-crossing muscles
(kneemsfe.msk.decompose), remainder (inter-segmental, constraint and reserve terms), knee flexion,
net knee moment (ID), vasti moment arm, and muscle forces. The decomposition is checked against the
joint reaction: muscle sum + remainder = JRA compression by construction; the predicted peak from the
comparison file and the JRA compression must agree (reported). Writes
<work_dir>/validation/knee_force_decomposition.csv and one Markdown/CSV summary (means over trials).
Refuses to run if a reported step is not current (provenance).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import _common
import pandas as pd

from kneemsfe.msk import decompose
from kneemsfe.provenance import Provenance

COLS = ["predicted_BW", "measured_peak_BW", "quadriceps", "hamstrings", "gastrocnemius", "other", "remainder",
        "knee_flexion_deg", "knee_moment_Nm_per_N", "vasti_moment_arm_mm", "vasti_force_BW", "rect_fem_force_BW",
        "gastrocnemius_force_BW", "soleus_force_BW"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    allrows, bad, notes = [], [], []
    cfgs = [_common.load_config(c) for c in a.configs]
    for cfg in cfgs:
        prov = Provenance(_common.work_dir(cfg))
        for t in cfg["data"]["trials"]:
            for step in ("jra", "compare"):
                st, _ = prov.status(step, t)
                if st != "current":
                    bad.append(f"{_common.work_dir(cfg).name} {t} {step}: {st}")
    if bad:
        raise SystemExit("not written; not current:\n  " + "\n  ".join(bad))
    for cfg in cfgs:
        subj, wd = _common.subject(cfg), _common.work_dir(cfg)
        side = subj.implanted_side[0]
        model = decompose._model(wd / "opensim", side)
        rows = []
        for t in cfg["data"]["trials"]:
            for r in decompose.decompose_trial(wd, t, side, subj.body_mass_kg, cfg["opensim"]["coordinate_cutoff_hz"], model):
                rows.append({"subject": subj.sid, "work_dir": wd.name,
                             "task": "gait" if "ngait" in t.lower() else "chair rise", **r})
        df = pd.DataFrame(rows)
        df.to_csv(wd / "validation" / "knee_force_decomposition.csv", index=False)
        dev = (df.predicted_BW - df.jra_compression_BW).abs().max()
        notes.append(f"- **{subj.sid}** (`{wd.name}`): {df.trial.nunique()} trials; max |comparison-file peak - JRA "
                     f"compression| {dev:.3f} BW.")
        allrows += rows
    d = pd.DataFrame(allrows)
    g = d.groupby(["work_dir", "task", "event"], sort=False)[COLS].mean().reset_index()
    head = ["run", "task", "peak", "predicted", "measured", "quadriceps", "hamstrings", "gastrocnemius", "other",
            "remainder", "knee flexion (deg)", "knee moment (N m/N)", "vasti moment arm (mm)", "vasti force",
            "rectus femoris force", "gastrocnemius force", "soleus force"]
    fmt = {c: (".0f" if c.endswith(("deg", "mm")) else ".3f" if c == "knee_moment_Nm_per_N" else ".2f") for c in COLS}
    tab = [[r.work_dir, r.task, r.event] + [format(getattr(r, c), fmt[c]) for c in COLS] for r in g.itertuples()]
    out = Path(a.out) if a.out else _common.work_dir(cfgs[0]).parent / "GC_DECOMPOSITION.md"
    L = ["# Grand Challenge: muscle contributions to the predicted knee contact force", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/18_gc_knee_force_decomposition.py`. "
         "At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison "
         "interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's "
         "force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and "
         "constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; "
         "vasti moment arm from the model at that pose. Forces in BW.", "", *notes, "",
         "| " + " | ".join(head) + " |", "|" + "---|" * len(head),
         *["| " + " | ".join(map(str, r)) + " |" for r in tab], ""]
    out.write_text("\n".join(L) + "\n")
    d.to_csv(out.with_suffix(".csv"), index=False)
    print(f"written {out} and {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
