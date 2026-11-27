# Grand Challenge: sensitivity of predicted knee contact force to body mass

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **PS** (Level 0, generic knee): `gc_ps_mass75.toml` vs `gc_ps.toml` (documented body mass 75 kg instead of 82.7 kg from the force plates). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 8.53 → 8.53 mm. Body mass 82.7 kg (reference) vs 75.0 kg (variant): predicted-force differences are divided by the reference body weight; agreement metrics use each run's own.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| PS | gait | 6 | total_axial | 0.02 ± 0.00 | 0.05 | 0.05 ± 0.01 | 0.03 ± 0.03 | 0.19 ± 0.02 | 0.23 |
|  |  |  | medial | 0.01 ± 0.00 | 0.04 | 0.07 ± 0.01 | 0.07 ± 0.03 | 0.18 ± 0.03 | 0.23 |
|  |  |  | lateral | 0.01 ± 0.00 | 0.04 | -0.02 ± 0.00 | -0.01 ± 0.01 | -0.01 ± 0.01 | 0.02 |
| PS | chair rise | 1 | total_axial | 0.59 | 2.79 | 0.18 | 0.28 | 0.34 | 0.34 |
|  |  |  | medial | 0.28 | 1.21 | 0.06 | 0.10 | 0.11 | 0.11 |
|  |  |  | lateral | 0.32 | 1.58 | 0.13 | 0.19 | 0.21 | 0.21 |

Comparison interval differs between the runs (the variant changes event detection, e.g. seat contact, which uses body mass), so the 101-point differences of these trials are not like-for-like: PS PS_chairrise1: 2.47-5.13 s vs 2.45-5.31 s.
