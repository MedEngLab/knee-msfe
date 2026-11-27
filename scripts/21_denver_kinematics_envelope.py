#!/usr/bin/env python
"""Kinematic envelopes of older adults from the Denver Living Kinematics data.

Usage:
  python scripts/21_denver_kinematics_envelope.py --files data/denver_lk/S*_chair_rise.csv \
      --columns "TF_AP,TF_IE,TF_VV" [--flexion "Flexion"] [--bin 5] [--out work/denver_envelopes/chair_rise]

One file per subject for one activity. Writes <out>.csv (mean, SD, min, max, count per
flexion bin) and one PNG per column. Column names come from scripts/05_inspect_table.py.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import _common  # noqa: F401

from kneemsfe import viz
from kneemsfe.denver import envelope, flexion_column, read_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="+", required=True)
    ap.add_argument("--columns", required=True)
    ap.add_argument("--flexion", default=None)
    ap.add_argument("--bin", type=float, default=5.0)
    ap.add_argument("--out", default="work/denver_envelopes/envelope")
    args = ap.parse_args()
    cols = [c.strip() for c in args.columns.split(",")]
    subjects = {Path(f).stem: read_table(f) for f in args.files}
    xcol = args.flexion or flexion_column(next(iter(subjects.values())))
    env = envelope(subjects, cols, x_col=xcol, bin_width=args.bin)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    env.to_csv(out.with_suffix(".csv"))
    for c in cols:
        viz.envelope_plot(out.parent / f"{out.name}_{c}.png", env, c)
    print(f"envelope of {len(subjects)} subjects written to {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
