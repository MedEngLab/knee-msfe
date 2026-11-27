# Grand Challenge: sensitivity of predicted knee contact force to static optimization in Python

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_pyso.toml` vs `gc_jw.toml` (static optimization in Python (kneemsfe.msk.emg_so), no EMG bounds). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.11 → 7.11 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.01 ± 0.00 | 0.03 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.01 |
|  |  |  | medial | 0.00 ± 0.00 | 0.03 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 |
|  |  |  | lateral | 0.00 ± 0.00 | 0.03 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.01 |
| JW | chair rise | 1 | total_axial | 0.02 | 0.08 | -0.01 | 0.00 | 0.00 | 0.00 |
|  |  |  | medial | 0.01 | 0.06 | -0.01 | 0.01 | 0.00 | 0.00 |
|  |  |  | lateral | 0.01 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |

