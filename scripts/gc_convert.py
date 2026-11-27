#!/usr/bin/env python
"""Convert Grand Challenge trials to OpenSim inputs and print a check table.

Usage:
  python scripts/gc_convert.py --root <unzipped Synchronized Motion Data> --subject JW \
      --out work/gc/JW [--trials jw_ngait_og1 jw_chairrise1 ...] [--pattern ngait,chairrise,static]

Without --trials, converts every trial whose name contains one of --pattern.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from kneemsfe.gc import io  # noqa: E402
from kneemsfe.gc.convert import convert_trial  # noqa: E402
from kneemsfe.gc.subjects import SUBJECTS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--subject", required=True, choices=sorted(SUBJECTS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--trials", nargs="*")
    ap.add_argument("--pattern", default="ngait,chairrise,static")
    a = ap.parse_args()
    subj = SUBJECTS[a.subject]
    inv = io.list_trials(a.root)
    inv.to_csv(Path(a.out).mkdir(parents=True, exist_ok=True) or Path(a.out) / "inventory.csv", index=False)
    trials = a.trials or [t for t in inv.trial if any(p in t.lower() for p in a.pattern.split(","))]
    rows = []
    for tr in trials:
        try:
            m = convert_trial(a.root, tr, subj, a.out)
            c = m["checks"]
            rows.append({"trial": tr, "heading": round(m["heading_deg"]),
                         "GRF/BW (median)": round(c.get("median_total_vertical_grf_over_bw", float("nan")), 2),
                         "impl. peak (BW)": round(m.get("implant_peak_total_BW", float("nan")), 2),
                         "cycles": len(m.get("gait_cycles_implanted", [])),
                         "stances": len(m.get("implanted_stance_covered", [])),
                         "m+l-total (N)": round(c.get("implant_medial_plus_lateral_minus_total_max_N", float("nan")), 3),
                         "seat-off": m.get("seat", {}).get("seat_off"),
                         "low-agreement contacts": len(c.get("contacts_with_low_foot_agreement", []))})
        except Exception as exc:
            rows.append({"trial": tr, "error": repr(exc)})
    df = pd.DataFrame(rows)
    df.to_csv(Path(a.out) / "conversion_summary.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
