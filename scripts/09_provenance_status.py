#!/usr/bin/env python
"""Is every result current? One line per trial and step, with the reason when it is not.

Usage:  python scripts/09_provenance_status.py --config config/gc_jw.toml [--why]

current  record exists; inputs and outputs unchanged since the step ran; upstream current
stale    something the step read, wrote or depends on changed afterwards
missing  no record: the step was not run with a provenance-recording version
Exit code 1 if anything is not current (usable in batch scripts before writing a report).
"""
from __future__ import annotations

import argparse
import sys

import _common
import pandas as pd

from kneemsfe.provenance import STATIC, Provenance

STEPS = ("convert", "ik", "id", "so", "jra", "compare")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--why", action="store_true", help="print the reasons")
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    prov = Provenance(_common.work_dir(cfg))
    trials = cfg["data"].get("trials") or [k[:-len("_csv_file")] for k in cfg["data"] if k.endswith("_csv_file")]
    rows, reasons, seen = [], {}, {}
    for label, step in (("static conversion", "convert"), ("scaling", "scale")):
        s, w = prov.status(step, STATIC, _seen=seen)
        rec = prov.load(step, STATIC)
        rows.append({"trial": f"({label})", step: s, "run (UTC)": rec["created_utc"] if rec else ""})
        reasons[f"{step}[{STATIC}]"] = w
    for tr in trials:
        row = {"trial": tr}
        for step in STEPS:
            s, w = prov.status(step, tr, _seen=seen)
            row[step] = s
            if s != "current":
                reasons[f"{step}[{tr}]"] = w
        rec = prov.load("jra", tr)
        row["run (UTC)"] = rec["created_utc"] if rec else ""
        row["OpenSim"] = (rec or {}).get("software", {}).get("opensim", "")
        rows.append(row)
    tab = pd.DataFrame(rows).fillna("")
    print(tab.to_string(index=False))
    bad = {k: v for k, v in reasons.items() if v}
    if bad and a.why:
        print("\nReasons:")
        for line in dict.fromkeys(x for v in bad.values() for x in v):
            print("  -", line)
    elif bad:
        print(f"\n{len(bad)} entries are not current; add --why for the reasons.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
