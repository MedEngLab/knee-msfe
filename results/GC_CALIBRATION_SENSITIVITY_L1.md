# Grand Challenge: sensitivity of predicted knee contact force to the static fit

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 1, personalized knee): `gc_jw_l1_cal.toml` vs `gc_jw_l1.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_l +3.5, ankle_angle_l -1.3, hip_flexion_l +1.2, hip_flexion_r +1.1. Gait marker error 7.05 → 7.06 mm.
- **SC** (Level 1, personalized knee): `gc_sc_l1_cal.toml` vs `gc_sc_l1.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_r +5.0, hip_rotation_l +1.9, hip_flexion_l +1.4, hip_flexion_r +1.1. Gait marker error 9.96 → 9.89 mm.
- **DM** (Level 1, personalized knee): `gc_dm_l1_cal.toml` vs `gc_dm_l1.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_r +8.4, hip_rotation_l +6.1, ankle_angle_r +1.2, hip_flexion_l +1.1. Gait marker error 11.36 → 10.91 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.09 ± 0.02 | 0.32 | -0.05 ± 0.02 | -0.03 ± 0.07 | -0.13 ± 0.06 | 0.22 |
|  |  |  | medial | 0.09 ± 0.02 | 0.21 | -0.07 ± 0.01 | -0.10 ± 0.05 | -0.10 ± 0.04 | 0.16 |
|  |  |  | lateral | 0.04 ± 0.01 | 0.17 | 0.02 ± 0.01 | 0.04 ± 0.00 | -0.07 ± 0.07 | 0.17 |
| JW | chair rise | 1 | total_axial | 0.02 | 0.05 | -0.01 | 0.02 | -0.01 | 0.01 |
|  |  |  | medial | 0.04 | 0.07 | -0.03 | -0.02 | -0.02 | 0.02 |
|  |  |  | lateral | 0.02 | 0.06 | 0.02 | 0.03 | 0.01 | 0.01 |
| SC | gait | 5 | total_axial | 0.13 ± 0.01 | 0.39 | -0.08 ± 0.01 | -0.03 ± 0.08 | -0.35 ± 0.02 | 0.37 |
|  |  |  | medial | 0.11 ± 0.00 | 0.29 | -0.09 ± 0.00 | -0.08 ± 0.05 | -0.21 ± 0.05 | 0.26 |
|  |  |  | lateral | 0.04 ± 0.00 | 0.12 | 0.01 ± 0.00 | 0.04 ± 0.03 | -0.11 ± 0.01 | 0.12 |
| DM | gait | 8 | total_axial | 0.14 ± 0.02 | 0.44 | -0.02 ± 0.03 | 0.15 ± 0.02 | -0.04 ± 0.12 | 0.26 |
|  |  |  | medial | 0.18 ± 0.03 | 0.43 | -0.15 ± 0.02 | -0.06 ± 0.06 | -0.24 ± 0.06 | 0.32 |
|  |  |  | lateral | 0.15 ± 0.02 | 0.27 | 0.13 ± 0.02 | 0.19 ± 0.02 | 0.20 ± 0.07 | 0.25 |
| DM | chair rise | 1 | total_axial | 0.09 | 0.41 | 0.03 | 0.01 | 0.33 | 0.33 |
|  |  |  | medial | 0.06 | 0.15 | -0.05 | -0.02 | 0.06 | 0.06 |
|  |  |  | lateral | 0.09 | 0.28 | 0.08 | 0.03 | 0.27 | 0.27 |

