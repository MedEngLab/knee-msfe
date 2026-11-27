#!/usr/bin/env python
"""Inspect CAMS-Knee export_proc CSV files and report what the reader recognised.

Usage:
    python scripts/00_inspect_cams.py path/to/K8L_CAMS_Knee_gait_sample.csv [more.csv ...] [--out report.json]

Check in the report: marker names (fill config [markers]), loaded force plates, sampling
rates (expected 2000 Hz analog, 100 Hz markers, ~100 Hz implant, 25 Hz fluoroscopy),
EMG/event columns, unclassified columns, and the axial implant force sign in stance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import _common  # noqa: F401  (sets sys.path)
import numpy as np

from kneemsfe.cams.io import read_cams_csv, summarize
from kneemsfe.osimio.convert import progression_sign


def axial_sign_check(trial) -> dict:
    il = trial.implant_loads()
    if il.empty or "Fz" not in il or "Fres" not in il:
        return {}
    loaded = il["Fres"] > 0.5 * il["Fres"].max()
    med = float(np.median(il.loc[loaded, "Fz"]))
    return {
        "implant_Fz_median_when_loaded_N": med,
        "implant_Fres_max_N": float(il["Fres"].max()),
        "interpretation": ("Fz < 0: force on the tibia points distally (force_sign = 1.0)" if med < 0 else
                           "Fz > 0: check the convention; if this is the force on the femur, set force_sign = -1.0"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    reports = []
    for f in args.csv:
        tr = read_cams_csv(f)
        s = summarize(tr)
        s.update(axial_sign_check(tr))
        if tr.columns.markers:
            tm, mk = tr.markers()
            drift = {n: float(np.nanmean(np.diff(v[:, 1]))) for n, v in mk.items()}
            s["mean_lab_y_drift_mm_per_frame_median"] = float(np.nanmedian(list(drift.values())))
            any_marker = next(iter(mk))
            try:
                s["progression_sign_estimate"] = progression_sign(tm, mk[any_marker])
            except ValueError:
                pass
        reports.append(s)
        print(json.dumps(s, indent=2, default=str))
    if args.out:
        Path(args.out).write_text(json.dumps(reports, indent=2, default=str))
        print(f"report written to {args.out}")


if __name__ == "__main__":
    main()
