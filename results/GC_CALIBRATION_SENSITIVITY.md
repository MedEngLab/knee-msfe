# Grand Challenge: sensitivity of predicted knee contact force to the static fit

Generated 2026-11-23 23:01 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_cal.toml` vs `gc_jw.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_l +3.4, ankle_angle_l -1.4, hip_flexion_l +1.1, ankle_angle_r -1.1. Gait marker error 7.11 → 7.14 mm.
- **SC** (Level 0, generic knee): `gc_sc_cal.toml` vs `gc_sc.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_r +4.9, hip_rotation_l +1.8, hip_flexion_l +1.3, hip_flexion_r +1.1. Gait marker error 10.05 → 9.98 mm.
- **PS** (Level 0, generic knee): `gc_ps_cal.toml` vs `gc_ps.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_l +6.5, hip_rotation_r -1.8, ankle_angle_l -1.7, hip_adduction_l +1.6. Gait marker error 8.53 → 8.46 mm.
- **DM** (Level 0, generic knee): `gc_dm_cal.toml` vs `gc_dm.toml` (heel and toe marker weights 1 instead of 10 in the static fit). Static pose change (deg), largest: hip_rotation_r +10.6, hip_rotation_l +5.6, ankle_angle_r +2.2, hip_flexion_r +2.0. Gait marker error 11.34 → 10.88 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.06 ± 0.01 | 0.21 | -0.04 ± 0.01 | -0.03 ± 0.05 | -0.06 ± 0.03 | 0.13 |
|  |  |  | medial | 0.10 ± 0.01 | 0.20 | -0.09 ± 0.01 | -0.12 ± 0.04 | -0.09 ± 0.03 | 0.12 |
|  |  |  | lateral | 0.05 ± 0.01 | 0.13 | 0.04 ± 0.01 | 0.06 ± 0.01 | -0.02 ± 0.04 | 0.08 |
| JW | chair rise | 1 | total_axial | 0.02 | 0.06 | -0.01 | 0.03 | -0.02 | 0.02 |
|  |  |  | medial | 0.05 | 0.08 | -0.04 | -0.02 | -0.02 | 0.02 |
|  |  |  | lateral | 0.03 | 0.06 | 0.03 | 0.03 | 0.01 | 0.01 |
| SC | gait | 5 | total_axial | 0.12 ± 0.01 | 0.37 | -0.07 ± 0.01 | -0.01 ± 0.08 | -0.32 ± 0.03 | 0.35 |
|  |  |  | medial | 0.12 ± 0.00 | 0.29 | -0.09 ± 0.00 | -0.08 ± 0.05 | -0.22 ± 0.05 | 0.27 |
|  |  |  | lateral | 0.04 ± 0.00 | 0.09 | 0.02 ± 0.00 | 0.03 ± 0.03 | -0.08 ± 0.00 | 0.08 |
| PS | gait | 6 | total_axial | 0.28 ± 0.02 | 0.63 | -0.20 ± 0.01 | -0.19 ± 0.15 | -0.52 ± 0.06 | 0.60 |
|  |  |  | medial | 0.28 ± 0.02 | 0.62 | -0.23 ± 0.02 | -0.29 ± 0.15 | -0.51 ± 0.05 | 0.61 |
|  |  |  | lateral | 0.06 ± 0.01 | 0.16 | 0.04 ± 0.02 | 0.11 ± 0.04 | 0.02 ± 0.01 | 0.04 |
| PS | chair rise | 1 | total_axial | 0.08 | 0.45 | 0.00 | 0.19 | 0.03 | 0.03 |
|  |  |  | medial | 0.11 | 0.21 | -0.09 | 0.04 | -0.04 | 0.04 |
|  |  |  | lateral | 0.09 | 0.24 | 0.09 | 0.15 | 0.07 | 0.07 |
| DM | gait | 8 | total_axial | 0.20 ± 0.03 | 0.59 | -0.06 ± 0.04 | 0.18 ± 0.01 | -0.19 ± 0.13 | 0.39 |
|  |  |  | medial | 0.28 ± 0.04 | 0.67 | -0.24 ± 0.03 | -0.08 ± 0.05 | -0.44 ± 0.09 | 0.52 |
|  |  |  | lateral | 0.21 ± 0.03 | 0.37 | 0.18 ± 0.03 | 0.15 ± 0.05 | 0.21 ± 0.07 | 0.28 |
| DM | chair rise | 1 | total_axial | 0.07 | 0.20 | 0.02 | 0.01 | 0.04 | 0.04 |
|  |  |  | medial | 0.10 | 0.17 | -0.09 | -0.09 | -0.06 | 0.06 |
|  |  |  | lateral | 0.11 | 0.16 | 0.11 | 0.10 | 0.10 | 0.10 |

