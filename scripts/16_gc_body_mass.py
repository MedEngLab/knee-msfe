#!/usr/bin/env python
"""Body mass from the force plates: mean total vertical ground reaction force over complete steps.

Usage:  python scripts/16_gc_body_mass.py --configs config/gc_jw.toml config/gc_sc.toml config/gc_ps.toml \
            config/gc_dm.toml [--out ../../work/GC_BODY_MASS.md]

For every gait trial of each config, a step is the interval from a foot strike to the next foot strike of
the other foot, with both feet on force plates for the whole step (meta grf_coverage "both"; foot strike =
vertical force of that foot rising through 20 N). In steady walking the vertical velocity of the centre of
mass is the same at successive foot strikes, so the mean vertical force over a step equals m g. Reports
the mean and SD over steps and the difference from the mass the config uses (documented or overridden).
Reads the converted inputs only (01 output). Numbers only.

Check (2026-11-15): JW 66.2 kg (documented 66.7), SC 78.8 (78.4), DM 70.5 (70.0); PS 82.7 ± 0.5 kg
against a documented 75 kg; RRA independently asked PS for +7.5 kg.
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

G = 9.81


def step_masses(inp: Path, trial: str, threshold_n: float = 20.0) -> list[dict]:
    meta = json.loads((inp / f"{trial}_meta.json").read_text())
    g = read_storage(inp / f"{trial}_grf.mot")
    t = g.time.to_numpy()
    tot = (g.ground_force_l_vy + g.ground_force_r_vy).to_numpy()
    out = []
    for a, b in meta["grf_coverage"]["both"]:
        hs = []
        for sd in ("l", "r"):
            vy = g[f"ground_force_{sd}_vy"].to_numpy()
            on = np.flatnonzero((vy[1:] > threshold_n) & (vy[:-1] <= threshold_n)) + 1
            hs += [(float(t[i]), sd) for i in on if a <= t[i] <= b]
        hs.sort()
        for (h0, s0), (h1, s1) in zip(hs, hs[1:]):
            if s0 == s1:
                continue
            k = (t >= h0) & (t < h1)
            out.append({"trial": trial, "step": f"{s0}->{s1}", "t0": h0, "t1": h1,
                        "mass_kg": float(tot[k].mean() / G)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    rows, tab = [], []
    for c in a.configs:
        cfg = _common.load_config(c)
        subj, wd = _common.subject(cfg), _common.work_dir(cfg)
        steps = [r for t in cfg["data"]["trials"] if "ngait" in t.lower()
                 for r in step_masses(wd / "opensim_inputs", t)]
        for r in steps:
            rows.append({"subject": subj.sid, **r})
        m = np.array([r["mass_kg"] for r in steps])
        doc = _common.subject({**cfg, "subject": {k: v for k, v in cfg["subject"].items()
                                                  if k not in ("body_mass_kg", "body_mass_source")}}).body_mass_kg
        tab.append([subj.sid, len(m), f"{m.mean():.1f} ± {m.std(ddof=1):.1f}" if len(m) > 1 else "–",
                    f"{doc:.1f}", f"{100 * (m.mean() / doc - 1):+.1f}" if len(m) else "–",
                    f"{subj.body_mass_kg:.1f} ({subj.body_mass_source})"])
    out = Path(a.out) if a.out else _common.work_dir(_common.load_config(a.configs[0])).parent / "GC_BODY_MASS.md"
    head = ["subject", "steps", "force-plate mass (kg)", "documented (kg)", "difference (%)", "mass used (source)"]
    L = ["# Grand Challenge: body mass from the force plates", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/16_gc_body_mass.py`. Mean total vertical "
         "ground reaction force over complete steps (foot strike to the next foot strike of the other foot, both feet "
         "on force plates throughout) divided by g; mean ± SD over steps.", "",
         "| " + " | ".join(head) + " |", "|" + "---|" * len(head),
         *["| " + " | ".join(map(str, r)) + " |" for r in tab], ""]
    out.write_text("\n".join(L) + "\n")
    pd.DataFrame(rows).to_csv(out.with_suffix(".csv"), index=False)
    print(f"written {out} and {out.with_suffix('.csv')}")
    print("\n".join(L[4:]))


if __name__ == "__main__":
    main()
