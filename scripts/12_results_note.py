#!/usr/bin/env python
"""Write <work_dir>/RESULTS.md for one subject, generated only from current result files.

Usage:  python scripts/12_results_note.py --config config/gc_jw.toml

Sources: validation/summary_ngait.csv, summary_chairrise.csv (07), checks.json (08),
rra_sensitivity_ngait.csv (11, optional) and the provenance records. The note contains numbers and
definitions only; interpretation belongs in the manuscript. It refuses to write if any comparison,
check or RRA result it would report is not current, so the note cannot drift from the files.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import _common
import pandas as pd

from kneemsfe.provenance import STATIC, Provenance

Q = ("total_axial", "medial", "lateral")
M = (("rmse_BW", "RMSE"), ("bias_BW", "bias"), ("pearson_r", "r"), ("peak1_err_BW", "peak 1 error"),
     ("peak2_err_BW", "peak 2 error"))


def ms(s: pd.Series, nd: int = 2) -> str:
    def f(x):
        v = f"{x:.{nd}f}"
        return v[1:] if v.startswith("-") and float(v) == 0 else v
    return f"{f(s.mean())} ± {f(s.std())}" if len(s) > 1 else f(s.iloc[0])


def table(rows: list[list[str]], head: list[str]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    val = wd / "validation"
    prov = Provenance(wd)
    trials = list(cfg["data"]["trials"])
    gait = [t for t in trials if "ngait" in t.lower()]
    chair = [t for t in trials if "chairrise" in t.lower()]
    has_rra = (val / "rra_sensitivity_ngait.csv").exists()
    bad = []
    for t in trials:
        for step in ("compare", "checks") + (("rra",) if has_rra and t in gait else ()):
            st, why = prov.status(step, t)
            if st != "current":
                bad.append(f"{t} {step}: {st} ({'; '.join(dict.fromkeys(why))[:200]})")
    if bad:
        raise SystemExit("RESULTS.md not written; not current:\n  " + "\n  ".join(bad))

    rec = prov.load("compare", gait[0] if gait else trials[0])
    sw = rec.get("software", {}) if rec else {}
    lineage = prov.lineage("compare", gait[0]) if gait else {}
    L = [f"# {subj.sid}: OpenSim knee contact force vs instrumented implant",
         "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/12_results_note.py` from the "
         "result files in `validation/`; every reported step is current in `provenance/`. "
         "Regenerate after any rerun; do not edit by hand.",
         "",
         f"- Subject {subj.sid}, implanted side {subj.implanted_side}, body mass {subj.body_mass_kg} kg "
         f"({subj.body_mass_source}; 1 BW = {subj.body_mass_kg * 9.81:.0f} N).",
         f"- Measured loads: {subj.gc.regression_source}.",
         f"- Model: `{Path(cfg['model'].get('generic_model_file', '')).name}`; "
         f"scaled model sha256 {lineage.get('scale', '?')}.",
         ("- Knee: generic Lerner et al. (2015) geometry (Level 0)." if not cfg["model"].get("personalization") else
          "- Knee: personalized (Level 1): femoral {femoral_varus_deg:+.2f} deg and tibial {tibial_varus_deg:+.2f} deg "
          "varus(+)/valgus(-); contact {medial_contact_mm:.1f} mm medial, {lateral_contact_mm:.1f} mm lateral; "
          "source: {source}.".format(**cfg["model"]["personalization"])),
         f"- Software: OpenSim {sw.get('opensim', '?')}, kneemsfe {sw.get('kneemsfe', '?')}, "
         f"Python {sw.get('python', '?')}.",
         *([f"- Static optimization in Python (kneemsfe.msk.emg_so)"
            + (f"; activation bounded by normalized EMG: {cfg['opensim']['emg_upper_bound']}" if cfg["opensim"].get("emg_upper_bound") else "")
            + "."] if cfg["opensim"].get("so_method") == "python" else []),
         f"- Filtering: low-pass {float(cfg['data'].get('grf_cutoff_hz', cfg['opensim']['coordinate_cutoff_hz'])):g} Hz ground "
         f"reaction forces (conversion), {float(cfg['opensim']['coordinate_cutoff_hz']):g} Hz generalized coordinates (ID, SO, JRA).",
         *([f"- Ground reaction force correction: lab force sign (x, y, z) = {cfg['data']['grf_sign']} on all plates "
            f"({cfg['data'].get('grf_sign_source', '')})."]
           if any(float(v) != 1 for v in cfg["data"].get("grf_sign", (1, 1, 1))) else []),
         *([f"- Muscle strength: maximum isometric force of every muscle x{float(cfg['model']['max_isometric_force_scale']):g} "
            f"(static optimization and joint reaction analysis; {cfg['model'].get('max_isometric_force_source', '')})."]
           if float(cfg["model"].get("max_isometric_force_scale", 1.0)) != 1.0 else []),
         *([f"- Sensitivity variant of `{Path(cfg['_base_config_path']).name}`: {cfg.get('variant', '')}"]
           if cfg.get("_base_config_path") else []),
         "",
         "## Definitions",
         "",
         "- Predicted and measured forces are resampled to 101 points over the comparison interval: implanted-leg "
         "stance for gait, the seat-unloaded window for chair rise.",
         "- RMSE and bias (predicted − measured) in BW; r is Pearson's correlation over the interval; "
         "peak 1 / peak 2 error = maximum predicted − maximum measured in the first / second half of the interval.",
         "- Residuals: pelvis residual force and moment from inverse dynamics, where every foot on the ground is on "
         "a force plate (gait: trimmed by 0.1 s). Force as % of peak net external force F; moment as % of "
         "COM height × F. Hicks et al. (2015): force ≤ 5 % and moment ≤ 1 % (peak and RMS).",
         "- Reserves: peak reserve-actuator moment as % of the peak net joint moment (implanted leg).",
         "- Saturated: activation ≥ 0.95; percentage = fraction of the comparison interval.",
         "- Unsolved frame: static-optimization constraint violation > 1e-3.",
         ""]

    for label, tr, fname in (("Gait", gait, "summary_ngait.csv"), ("Chair rise", chair, "summary_chairrise.csv")):
        if not tr or not (val / fname).exists():
            continue
        s = pd.read_csv(val / fname)
        L += [f"## {label} (n = {s.trial.nunique()} trial{'s' if s.trial.nunique() > 1 else ''})", "",
              *(["Mean ± SD over trials.", ""] if s.trial.nunique() > 1 else [])]
        rows = []
        for q in Q:
            d = s[s.quantity == q]
            if len(d):
                rows.append([q] + [ms(d[c], 2) for c, _ in M])
        L += [table(rows, ["quantity"] + [f"{n} (BW)" if c != "pearson_r" else n for c, n in M]), ""]
        if s.trial.nunique() > 1:
            d = s[s.quantity == "total_axial"]
            L += ["Total axial force per trial:", "",
                  table([[r["trial"]] + [f"{r[c]:.2f}" for c, _ in M] for _, r in d.iterrows()],
                        ["trial"] + [n for _, n in M]), ""]

    ch = json.loads((val / "checks.json").read_text())
    rows = []
    for t in trials:
        c = ch.get(t)
        if not c:
            continue
        r, cv = c["residuals"]["covered"] or {}, c["convergence"]
        worst = max(((k, v["peak_pct"]) for k, v in c["reserves"].items() if v["peak_pct"] is not None),
                    key=lambda kv: kv[1], default=("", float("nan")))
        sat = ", ".join(f"{m} ({v['fraction_of_window']:.0%})" for m, v in c["saturated_muscles"].items()) or "none"
        rows.append([t, cv.get("frames"), cv.get("optimizer_warnings"), cv.get("unsolved_frames"),
                     f"{cv.get('max_constraint_violation'):.1e}", sat, f"{worst[0]} {worst[1]:.1f}",
                     f"{r.get('force_peak_pct')} / {r.get('force_rms_pct')}",
                     f"{r.get('moment_peak_pct_of_h_F')} / {r.get('moment_rms_pct_of_h_F')}",
                     "yes" if c["residuals_ok"] else "no"])
    L += ["## Solution checks", "",
          table(rows, ["trial", "SO frames", "optimizer warnings", "unsolved", "max constraint viol.",
                       "saturated (implanted leg)", "worst reserve (%)", "resid. force peak / RMS (% F)",
                       "resid. moment peak / RMS (% h F)", "Hicks residuals met"]), ""]

    if has_rra:
        r = pd.read_csv(val / "rra_sensitivity_ngait.csv")
        f = r.drop_duplicates("trial")
        L += [f"## RRA sensitivity (gait, n = {f.trial.nunique()})", "",
              "Two RRA passes (torso COM, then total mass), OpenSim gait2354 reference settings; knee forces "
              "recomputed with RRA kinematics and compared with the baseline on the part of stance in which all "
              f"external loads are measured ({ms(f.overlap_frac * 100, 0)} % of stance). Mean ± SD over trials.", "",
              table([["residual force peak (% F)", ms(f.Fres_peak_before, 1), ms(f.Fres_peak_after, 1)],
                     ["residual force RMS (% F)", ms(f.Fres_rms_before, 1), ms(f.Fres_rms_after, 1)],
                     ["residual moment peak (% h F)", ms(f.Mres_peak_before, 1), ms(f.Mres_peak_after, 1)],
                     ["residual moment RMS (% h F)", ms(f.Mres_rms_before, 1), ms(f.Mres_rms_after, 1)]],
                    ["", "IK (baseline)", "RRA"]), "",
              f"RRA adjustments: total mass {ms(f.dm_kg, 2)} kg; torso COM {ms(f.torso_dx_mm, 1)} mm (x), "
              f"{ms(f.torso_dz_mm, 1)} mm (z); maximum change from IK: pelvis translation {ms(f.dpelvis_max_mm, 1)} mm, "
              f"non-foot joint angles {ms(f.dq_max_nonfoot_deg, 2)}°, foot joint angles {ms(f.dq_max_foot_deg, 2)}°, "
              f"implanted knee flexion {ms(f.dq_knee_implanted_deg, 2)}°.", ""]
        rows = []
        for q in Q:
            d = r[r.quantity == q]
            rows.append([q, ms(d.rmse_base_BW), ms(d.rmse_rra_BW), ms(d.r_base), ms(d.r_rra), ms(d.bias_base_BW),
                         ms(d.bias_rra_BW), ms(d.diff_rms_BW), ms(d.diff_max_BW), ms(d.diff_inert_max_BW)])
        L += [table(rows, ["quantity", "RMSE IK (BW)", "RMSE RRA (BW)", "r IK", "r RRA", "bias IK (BW)",
                           "bias RRA (BW)", "RRA − IK, RMS (BW)", "RRA − IK, max (BW)",
                           "inertial changes only, max (BW)"]), ""]
    rec_s = prov.load("scale", STATIC)
    L += ["## Files", "",
          "`validation/summary_*.csv|png`, `validation/<trial>_metrics.json|contact_force.csv|png`, "
          "`validation/checks.csv|json`, `validation/rra_sensitivity_ngait.csv|png`, "
          "`validation/<trial>_rra_sensitivity.json`; provenance in `provenance/`"
          + (f" (scaling run {rec_s.get('created_utc', '')})" if rec_s else "") + "."]
    (wd / "RESULTS.md").write_text("\n".join(L) + "\n")
    print(f"written {wd / 'RESULTS.md'}")


if __name__ == "__main__":
    main()
