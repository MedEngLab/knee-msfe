#!/usr/bin/env python
"""Inspect a CSV or Excel table (Denver laxity / extension / living-kinematics files).

Usage:  python scripts/05_inspect_table.py file.csv [file2.xlsx ...]

Prints numeric columns with ranges and the detected flexion column, so the column
mapping for the Denver readers can be fixed before analysis.
"""
from __future__ import annotations

import argparse

import _common  # noqa: F401

from kneemsfe.denver import describe, flexion_column, read_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    for f in args.files:
        df = read_table(f)
        print(f"\n== {f}: {len(df)} rows, {df.shape[1]} numeric columns")
        print(describe(df).to_string())
        try:
            print("flexion column:", flexion_column(df))
        except KeyError as exc:
            print(exc)


if __name__ == "__main__":
    main()
