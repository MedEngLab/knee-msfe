#!/usr/bin/env python
"""Solution checks before joint loads are interpreted (residual thresholds: Hicks et al. 2015).

Usage:  python scripts/08_gc_solution_checks.py --config config/gc_jw.toml [--pattern ngait,chairrise]

For every trial of the config whose name contains one of --pattern:
  1. static optimization convergence (optimizer warnings, unsolved frames, constraint violation),
  2. saturated muscles and reserve torques of the implanted leg,
  3. pelvis residual forces and moments where both feet are on force plates (gait) or the seat
     is unloaded (chair rise).
Writes <work_dir>/validation/checks.json and checks.csv. Stops on stale results (kneemsfe.provenance).
"""
from __future__ import annotations

import argparse

import _common
import pandas as pd

from kneemsfe.msk.solution_checks import checks, summary_row
from kneemsfe.provenance import Provenance


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--pattern", default="ngait,chairrise")
    ap.add_argument("--allow-stale", action="store_true", help="debugging only")
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    prov = Provenance(wd)
    trials = [t for t in cfg["data"]["trials"] if any(p in t.lower() for p in a.pattern.split(","))]
    res = {}
    for tr in trials:
        for step in ("jra", "id"):
            prov.require(step, tr, allow_stale=a.allow_stale, hint=f"Rerun 02_run_opensim.py for {tr}.")
        res[tr] = checks(wd, tr, subj.implanted_side, subj.body_mass_kg)
        res[tr]["lineage_sha256_12"] = prov.lineage("jra", tr)
    out = wd / "validation"
    out.mkdir(exist_ok=True)
    _common.dump(out / "checks.json", res)
    tab = pd.DataFrame([summary_row(c) for c in res.values()])
    tab.to_csv(out / "checks.csv", index=False)
    from kneemsfe.msk.runner import find_one
    osd, inp = wd / "opensim", wd / "opensim_inputs"
    for tr in res:
        prov.record("checks", tr,
                    inputs={"so_force": find_one(osd / f"so_{tr}", "*StaticOptimization_force.sto"),
                            "so_activation": find_one(osd / f"so_{tr}", "*StaticOptimization_activation.sto"),
                            "so_log": osd / "logs" / f"so_{tr}.log", "id": find_one(osd / f"id_{tr}", "*_id.sto"),
                            "ik": osd / f"{tr}_ik.mot", "grf": inp / f"{tr}_grf.mot", "meta": inp / f"{tr}_meta.json"},
                    outputs={"checks_json": out / "checks.json", "checks_csv": out / "checks.csv"},
                    params={"trials": list(res)})
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(tab.to_string(index=False))
    print(f"\nreserves within 5 %: {all(c['reserves_ok'] for c in res.values())}; "
          f"residuals within Hicks et al. (2015) thresholds: {[t for t, c in res.items() if c['residuals_ok']] or 'no trial'}")


if __name__ == "__main__":
    main()
