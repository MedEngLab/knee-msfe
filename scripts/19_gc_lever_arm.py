#!/usr/bin/env python
"""Test of the model's knee-extensor lever arm against measured data.

Usage:  python scripts/19_gc_lever_arm.py --configs config/gc_jw.toml config/gc_sc.toml config/gc_ps.toml \
            config/gc_dm.toml [--out ../../work/GC_LEVER_ARM.md]

(A) Dynamometer trials ([data] gc_strength_zip_file; JW, SC, DM; the PS strength data were never released):
isometric (90 deg) and isokinetic (0-110 deg) knee extension, hip flexion 80 deg. Effective lever arm implied by
the data = extension torque / implant axial force during extension efforts (lower bound on the extensor lever
arm if hamstrings co-contract), per 10 deg bin, with and without the implant rest offset; trials pass or fail
pre-set acceptance rules (kneemsfe.msk.lever_arm.ACCEPT: synchronization, force-torque coupling, rest offset).
Model: vasti moment arm / axial factor at the same knee angle, scaled model of the config, hip 80 deg.
(B) Chair rise, from validation/knee_force_decomposition.csv (script 18): lever arm implied by the measured
peak = ID extension moment / (measured contact - model remainder), assuming no co-contraction; and the lowest
contact force compatible with the ID moment for a lever arm of --max-lever-arm-mm (default 50 mm): a measured
value below it is not physically consistent with the ID moment.
Writes one Markdown/CSV report and a PNG figure. Numbers and definitions only.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import _common
import numpy as np
import pandas as pd

from kneemsfe.msk import lever_arm as la


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--out")
    ap.add_argument("--max-lever-arm-mm", type=float, default=50.0)
    a = ap.parse_args()
    trial_rows, bin_rows, curves, chair_rows = [], [], {}, []
    for c in a.configs:
        cfg = _common.load_config(c)
        subj, wd = _common.subject(cfg), _common.work_dir(cfg)
        side = subj.implanted_side[0]
        curve = la.model_curve(wd / "opensim" / "scaled.osim", side)
        curves[subj.sid] = curve
        zp = cfg["data"].get("gc_strength_zip_file")
        if zp:
            for tr in la.strength_trials(zp):
                if "pass" in tr.lower():
                    continue                                  # passive trials: no extension effort
                summ, bins = la.analyze_trial(la.read_trial(zp, tr, subj.gc.implant))
                trial_rows.append({"subject": subj.sid, "trial": tr, **summ})
                for r in bins.itertuples():
                    mr = float(np.interp(r.knee_flexion_deg, curve.knee_flexion_deg, curve.effective_lever_arm_mm))
                    bin_rows.append({"subject": subj.sid, "trial": tr, "accepted": summ["accepted"], **r._asdict(),
                                     "model_effective_lever_arm_mm": mr})
        dec = wd / "validation" / "knee_force_decomposition.csv"
        if dec.exists():
            d = pd.read_csv(dec)
            for r in d[d.task == "chair rise"].itertuples():
                allowed = r.measured_peak_BW - r.remainder
                chair_rows.append({"subject": subj.sid, "trial": r.trial, "event": r.event,
                                   "knee_flexion_deg": r.knee_flexion_deg, "knee_moment_Nm_per_N": r.knee_moment_Nm_per_N,
                                   "measured_BW": r.measured_peak_BW, "remainder_BW": r.remainder,
                                   "implied_lever_arm_mm": 1000 * r.knee_moment_Nm_per_N / allowed if allowed > 0 else float("nan"),
                                   "model_effective_lever_arm_mm": float(np.interp(r.knee_flexion_deg, curve.knee_flexion_deg,
                                                                                   curve.effective_lever_arm_mm)),
                                   "lowest_consistent_contact_BW": 1000 * r.knee_moment_Nm_per_N / a.max_lever_arm_mm + r.remainder})
    T, B, C = pd.DataFrame(trial_rows), pd.DataFrame(bin_rows), pd.DataFrame(chair_rows)
    out = Path(a.out) if a.out else _common.work_dir(_common.load_config(a.configs[0])).parent / "GC_LEVER_ARM.md"

    def table(df, cols, fmt):
        return ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols),
                *["| " + " | ".join(format(getattr(r, k), f) if isinstance(getattr(r, k), (float, np.floating)) else str(getattr(r, k))
                                    for k, f in fmt) + " |" for r in df.itertuples()]]
    L = ["# Grand Challenge: knee-extensor lever arm, model vs measured", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/19_gc_lever_arm.py`. Effective lever arm = "
         "extension moment / axial contact force carried by the extensors. Model: vasti moment arm / axial factor "
         "(patellar-tendon direction vs tibial axis), scaled model, hip flexion 80 deg. Measured (dynamometer): extension "
         "torque / implant axial force during extension efforts (lower bound if hamstrings co-contract). Acceptance rules: "
         + ", ".join(f"{k} {v}" for k, v in la.ACCEPT.items()) + ".", "", "## Model curve", ""]
    angles = [20, 40, 60, 90, 110]
    L += ["| subject | " + " | ".join(f"{k} deg" for k in angles) + " |", "|" + "---|" * (len(angles) + 1)]
    for sid, cv in curves.items():
        L.append(f"| {sid} | " + " | ".join(f"{np.interp(k, cv.knee_flexion_deg, cv.effective_lever_arm_mm):.1f} mm" for k in angles) + " |")
    if len(T):
        L += ["", "## Dynamometer trials", ""]
        L += table(T, ["subject", "trial", "lag (s)", "sync r", "max ext. torque (N m)", "rest offset (N)", "coupling r",
                       "accepted", "reasons"],
                   [("subject", ""), ("trial", ""), ("lag_s", ".2f"), ("sync_r", ".2f"), ("max_extension_torque_Nm", ".0f"),
                    ("rest_offset_N", ".0f"), ("coupling_r", ".2f"), ("accepted", ""), ("reasons", "")])
        L += ["", "## Dynamometer trials: lever arm by knee angle (extension efforts)", ""]
        L += table(B, ["subject", "trial", "accepted", "knee (deg)", "samples", "torque (N m)", "axial force (N)",
                       "implied (mm)", "implied, offset-corrected (mm)", "model (mm)"],
                   [("subject", ""), ("trial", ""), ("accepted", ""), ("knee_flexion_deg", ".0f"), ("samples", ""),
                    ("extension_torque_Nm", ".0f"), ("axial_force_N", ".0f"), ("implied_lever_arm_mm", ".0f"),
                    ("implied_lever_arm_offset_corrected_mm", ".0f"), ("model_effective_lever_arm_mm", ".0f")])
    if len(C):
        L += ["", f"## Chair rise: consistency of the measured peaks (lever arm limit {a.max_lever_arm_mm:.0f} mm)", ""]
        L += table(C, ["subject", "trial", "peak", "knee (deg)", "ID moment (N m/N)", "measured (BW)", "remainder (BW)",
                       "implied lever arm (mm)", "model (mm)", "lowest consistent contact (BW)"],
                   [("subject", ""), ("trial", ""), ("event", ""), ("knee_flexion_deg", ".0f"), ("knee_moment_Nm_per_N", ".3f"),
                    ("measured_BW", ".2f"), ("remainder_BW", ".2f"), ("implied_lever_arm_mm", ".0f"),
                    ("model_effective_lever_arm_mm", ".0f"), ("lowest_consistent_contact_BW", ".2f")])
    out.write_text("\n".join(L) + "\n")
    with open(out.with_suffix(".csv"), "w") as fh:
        for name, df in (("trials", T), ("bins", B), ("chair_rise", C)):
            fh.write(f"# {name}\n")
            df.to_csv(fh, index=False)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for i, (sid, cv) in enumerate(curves.items()):
            col = f"C{i}"
            ax.plot(cv.knee_flexion_deg, cv.effective_lever_arm_mm, color=col, label=f"{sid} model")
            b = B[(B.subject == sid) & B.accepted] if len(B) else B
            if len(b):
                ax.plot(b.knee_flexion_deg, b.implied_lever_arm_offset_corrected_mm, "o", color=col,
                        label=f"{sid} dynamometer (accepted, offset-corrected)")
            cc = C[C.subject == sid] if len(C) else C
            if len(cc):
                ax.plot(cc.knee_flexion_deg, cc.implied_lever_arm_mm, "^", color=col, mfc="none", label=f"{sid} chair rise (implied)")
        ax.set_xlabel("knee flexion (deg)")
        ax.set_ylabel("effective extensor lever arm (mm)")
        ax.legend(fontsize=7, ncol=2)
        fig.tight_layout()
        fig.savefig(out.with_suffix(".png"), dpi=150)
    except ImportError:
        pass
    print(f"written {out}, {out.with_suffix('.csv')}, {out.with_suffix('.png')}")


if __name__ == "__main__":
    main()
