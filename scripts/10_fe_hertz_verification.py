#!/usr/bin/env python
"""FE code and calculation verification: Hertz line contact in DOLFINx (knee-fe environment).

Usage:  python scripts/10_fe_hertz_verification.py [--out work/fe_verification] [--tol 0.05]

Runs the load-stepped penalty-contact problem on four contact-zone mesh sizes (a/10 ...
a/80 for the target half-width a) and reports contact half-width and peak pressure
errors against Hertz for the FE contact force. The 5 % tolerance is the proposed H1a
criterion of the study plan, not a literature standard.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

import _common  # noqa: F401

from kneemsfe.fe.hertz_dolfinx import HertzCase, run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/fe_verification")
    ap.add_argument("--tol", type=float, default=0.05)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    base = HertzCase()
    rows = []
    for div in (10, 20, 40, 80):
        case = replace(base, h_contact=base.target_a / div)
        steps = run(case)
        final = [s for s in steps if s.get("contact")][-1]
        final["mesh_division"] = div
        rows.append(final)
        print(f"h=a/{div:<3d} cells={final['n_cells']:>7d}  a/R={final['a_over_R']:.3f}  "
              f"a err={100 * final['a_rel_err']:+.2f}%  p0 err={100 * final['p0_rel_err']:+.2f}%  "
              f"profile RMS={100 * final['profile_rms_rel']:.2f}%  Newton its={final['newton_its']}")
    finest = rows[-1]
    passed = abs(finest["a_rel_err"]) <= args.tol and abs(finest["p0_rel_err"]) <= args.tol
    (out / "hertz_verification.json").write_text(json.dumps({"tolerance": args.tol, "passed": passed, "runs": rows}, indent=2))
    print(f"H1a ({100 * args.tol:.0f}% on a and p0, finest mesh): {'PASS' if passed else 'FAIL'}")


if __name__ == "__main__":
    main()
