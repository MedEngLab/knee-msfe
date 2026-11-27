# Grand Challenge: sensitivity of predicted knee contact force to maximum isometric force x1.5 (standard static optimization), Level 1

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 1, personalized knee): `gc_jw_l1_f15.toml` vs `gc_jw_l1.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.05 → 7.05 mm.
- **SC** (Level 1, personalized knee): `gc_sc_l1_f15.toml` vs `gc_sc_l1.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 9.96 → 9.96 mm.
- **DM** (Level 1, personalized knee): `gc_dm_l1_f15.toml` vs `gc_dm_l1.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.36 → 11.36 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.14 ± 0.11 | 1.53 | 0.02 ± 0.04 | 0.04 ± 0.05 | -0.10 ± 0.13 | 0.28 |
|  |  |  | medial | 0.06 ± 0.04 | 0.55 | 0.01 ± 0.02 | 0.02 ± 0.02 | 0.02 ± 0.06 | 0.10 |
|  |  |  | lateral | 0.09 ± 0.07 | 0.98 | 0.01 ± 0.02 | 0.03 ± 0.00 | -0.27 ± 0.30 | 0.82 |
| JW | chair rise | 1 | total_axial | 0.06 | 0.11 | 0.06 | 0.04 | 0.04 | 0.04 |
|  |  |  | medial | 0.03 | 0.06 | 0.03 | 0.02 | 0.02 | 0.02 |
|  |  |  | lateral | 0.03 | 0.05 | 0.03 | 0.02 | 0.02 | 0.02 |
| SC | gait | 5 | total_axial | 0.13 ± 0.04 | 0.88 | 0.02 ± 0.03 | 0.06 ± 0.00 | -0.38 ± 0.21 | 0.70 |
|  |  |  | medial | 0.06 ± 0.02 | 0.40 | 0.01 ± 0.01 | 0.03 ± 0.00 | -0.04 ± 0.08 | 0.18 |
|  |  |  | lateral | 0.07 ± 0.02 | 0.47 | 0.01 ± 0.02 | 0.05 ± 0.02 | -0.31 ± 0.11 | 0.47 |
| DM | gait | 8 | total_axial | 0.08 ± 0.01 | 0.14 | 0.07 ± 0.01 | 0.06 ± 0.00 | 0.08 ± 0.02 | 0.12 |
|  |  |  | medial | 0.03 ± 0.00 | 0.06 | 0.03 ± 0.00 | 0.02 ± 0.01 | 0.04 ± 0.01 | 0.05 |
|  |  |  | lateral | 0.05 ± 0.00 | 0.11 | 0.05 ± 0.00 | 0.04 ± 0.00 | 0.05 ± 0.01 | 0.07 |
| DM | chair rise | 1 | total_axial | 0.23 | 0.97 | -0.06 | -0.43 | -0.82 | 0.82 |
|  |  |  | medial | 0.11 | 0.49 | -0.03 | -0.22 | -0.46 | 0.46 |
|  |  |  | lateral | 0.12 | 0.49 | -0.03 | -0.21 | -0.35 | 0.35 |

