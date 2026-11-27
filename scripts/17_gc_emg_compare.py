#!/usr/bin/env python
"""Measured EMG against static-optimization activations over the comparison interval (gait: implanted stance;
chair rise: seat-unloaded window; --pattern ngait | chairrise).

Usage:  python scripts/17_gc_emg_compare.py --configs config/gc_jw.toml config/gc_sc.toml config/gc_ps.toml \
            config/gc_dm.toml [--out ../../work/GC_EMG_SO.md]

EMG (15 muscles, implanted side, synchronized with the motion data) from the subject's competition zip
([data] gc_zip_file). Envelope: mean removed, band-pass 20-450 Hz (4th-order Butterworth, zero lag),
full-wave rectified, low-pass 6 Hz. Normalization: each channel's maximum envelope over all trials of the
subject in the zip (gait, calibration, maximum-contraction and strength trials where present; first and
last 0.25 s of each trial excluded for filter transients). Maximum-voluntary-contraction trials exist
only for some muscle groups and subjects, so values are fractions of the largest activity observed, not
of a maximum voluntary contraction; the trial supplying each maximum is reported.

Static-optimization activation of the matching model muscle(s) (mean over heads where the model has
several). Comparison on the implanted-stance interval used for the contact force (101 points): Pearson r
of the time courses, and means over early (0-40 %) and late (60-100 %) stance. No electromechanical delay
is applied. For chair rise "early" and "late" are the first and last 40 % of the seat-unloaded window (rise
and sit-down). Writes <work_dir>/validation/emg_vs_so[_<pattern>].csv per subject and one Markdown/CSV summary.
"""
from __future__ import annotations

import argparse
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import _common
import numpy as np
import pandas as pd

from kneemsfe.osimio.tables import read_storage

from kneemsfe.msk.gc_emg import EMG2MODEL, emg_files, envelope, normalization, read_emg

BAD_ROWS: dict[str, int] = {}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--out")
    ap.add_argument("--pattern", default="ngait", help="trial-name pattern: ngait (default) or chairrise")
    a = ap.parse_args()
    allrows, notes = [], []
    for c in a.configs:
        cfg = _common.load_config(c)
        subj, wd = _common.subject(cfg), _common.work_dir(cfg)
        s = subj.implanted_side[0]
        z = zipfile.ZipFile(cfg["data"]["gc_zip_file"])
        norm = normalization(cfg["data"]["gc_zip_file"], cache=wd / "opensim_inputs" / "emg_normalization.json")
        peak, src = norm["peak"], norm["source"]
        BAD_ROWS.update(norm.get("bad_rows", {}))
        names = emg_files(z)
        rows = []
        for tr in [t for t in cfg["data"]["trials"] if a.pattern in t.lower()]:
            if tr not in names:
                continue
            e = read_emg(z, names[tr])
            te = e.time.to_numpy()
            qc = json.loads((wd / "opensim" / f"qc_{tr}.json").read_text())
            t0, t1 = qc["analysis_window"]["normalization_interval"]
            act = read_storage(next((wd / "opensim" / f"so_{tr}").glob("*StaticOptimization_activation.sto")))
            pct = np.linspace(0, 100, 101)
            tg = t0 + pct / 100 * (t1 - t0)
            for m, mm in EMG2MODEL.items():
                cols = [f"{x}_{s}" for x in mm if f"{x}_{s}" in act]
                if m not in e or not cols or m not in peak:
                    continue
                emg = np.interp(tg, te, envelope(te, e[m].to_numpy())) / peak[m]
                so = np.interp(tg, act.time.to_numpy(), act[cols].mean(axis=1).to_numpy())
                early, late = pct <= 40, pct >= 60
                rows.append({"subject": subj.sid, "trial": tr, "muscle": m, "r": float(np.corrcoef(emg, so)[0, 1]),
                             "emg_early": float(emg[early].mean()), "so_early": float(so[early].mean()),
                             "emg_late": float(emg[late].mean()), "so_late": float(so[late].mean())})
        df = pd.DataFrame(rows)
        if len(df):
            df.to_csv(wd / "validation" / ("emg_vs_so.csv" if a.pattern == "ngait" else f"emg_vs_so_{a.pattern}.csv"), index=False)
        allrows += rows
        notes.append(f"- **{subj.sid}**: {df.trial.nunique() if len(df) else 0} {a.pattern} trials; normalization maxima from "
                     + ", ".join(f"{m} {src[m]}" for m in EMG2MODEL if m in src) + ".")
    d = pd.DataFrame(allrows)
    g = d.groupby(["subject", "muscle"], sort=False).mean(numeric_only=True).reset_index()
    order = list(EMG2MODEL)
    g["o"] = g.muscle.map(order.index)
    g = g.sort_values(["subject", "o"])
    tab = [[r.subject, r.muscle, f"{r.r:.2f}", f"{r.emg_early:.2f}", f"{r.so_early:.2f}", f"{r.emg_late:.2f}",
            f"{r.so_late:.2f}"] for r in g.itertuples()]
    ph = ("stance", "stance") if a.pattern == "ngait" else ("(rise)", "(sit-down)")
    head = ["subject", "EMG channel", "r (time course)", f"EMG, early {ph[0]}", f"SO, early {ph[0]}",
            f"EMG, late {ph[1]}", f"SO, late {ph[1]}"]
    out = Path(a.out) if a.out else _common.work_dir(_common.load_config(a.configs[0])).parent / ("GC_EMG_SO.md" if a.pattern == "ngait" else f"GC_EMG_SO_{a.pattern}.md")
    task, interval = (("gait", "Implanted stance") if a.pattern == "ngait" else
                      ("chair rise", "Seat-unloaded window (rise, standing, sit-down)"))
    L = [f"# Grand Challenge: measured EMG vs static-optimization activation, {task}", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/17_gc_emg_compare.py`. {interval}, "
         "101 points; mean over trials. EMG: band-pass 20-450 Hz, rectified, low-pass 6 Hz, divided by the "
         "channel's largest envelope over all of the subject's trials (not a maximum voluntary contraction for every "
         "muscle). SO: activation of the matching model muscle (mean over heads). Early: first 40 % of the interval; "
         "late: last 40 %. No electromechanical delay applied.", "", "## Normalization", "", *notes, "",
         "## Comparison", "",
         "| " + " | ".join(head) + " |", "|" + "---|" * len(head),
         *["| " + " | ".join(r) + " |" for r in tab], "",
         *(["Malformed rows skipped: " + ", ".join(f"{k} ({v})" for k, v in sorted(BAD_ROWS.items())) + "."]
           if BAD_ROWS else [])]
    out.write_text("\n".join(L) + "\n")
    d.to_csv(out.with_suffix(".csv"), index=False)
    print(f"written {out} and {out.with_suffix('.csv')}")


if __name__ == "__main__":
    main()
