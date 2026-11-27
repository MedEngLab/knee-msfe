# Grand Challenge: sensitivity of predicted knee contact force to EMG-bounded static optimization, implant-blind selection (knee-crossing), strength x1.5

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_emgknee_f15.toml` vs `gc_jw_f15.toml` (EMG-bounded static optimization, implant-blind selection among knee-crossing muscles (rule), maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.11 → 7.11 mm.
- **SC** (Level 0, generic knee): `gc_sc_emgknee_f15.toml` vs `gc_sc_f15.toml` (EMG-bounded static optimization, implant-blind selection among knee-crossing muscles (rule), maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 10.05 → 10.05 mm.
- **PS** (Level 0, generic knee): `gc_ps_emgknee_f15.toml` vs `gc_ps_f15.toml` (EMG-bounded static optimization, implant-blind selection among knee-crossing muscles (rule), maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 8.53 → 8.53 mm.
- **DM** (Level 0, generic knee): `gc_dm_emgknee_f15.toml` vs `gc_dm_f15.toml` (EMG-bounded static optimization, implant-blind selection among knee-crossing muscles (rule), maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.34 → 11.34 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.08 ± 0.03 | 0.44 | -0.04 ± 0.01 | -0.04 ± 0.03 | 0.00 ± 0.01 | 0.01 |
|  |  |  | medial | 0.11 ± 0.03 | 0.49 | -0.06 ± 0.02 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 |
|  |  |  | lateral | 0.08 ± 0.03 | 0.34 | 0.03 ± 0.01 | 0.12 ± 0.12 | 0.11 ± 0.16 | 0.32 |
| JW | chair rise | 1 | total_axial | 0.04 | 0.13 | 0.00 | 0.12 | 0.03 | 0.03 |
|  |  |  | medial | 0.17 | 0.30 | -0.13 | -0.25 | -0.28 | 0.28 |
|  |  |  | lateral | 0.19 | 0.38 | 0.13 | 0.31 | 0.33 | 0.33 |
| SC | gait | 5 | total_axial | 0.56 ± 0.03 | 1.56 | -0.34 ± 0.04 | -0.10 ± 0.15 | -0.97 ± 0.11 | 1.12 |
|  |  |  | medial | 0.53 ± 0.04 | 1.45 | -0.32 ± 0.05 | -0.11 ± 0.13 | -1.10 ± 0.12 | 1.28 |
|  |  |  | lateral | 0.19 ± 0.03 | 0.66 | -0.02 ± 0.02 | 0.00 ± 0.00 | 0.17 ± 0.07 | 0.28 |
| PS | gait | 6 | total_axial | 0.82 ± 0.09 | 2.33 | -0.55 ± 0.07 | -0.25 ± 0.17 | -1.74 ± 0.33 | 2.31 |
|  |  |  | medial | 0.50 ± 0.08 | 1.60 | -0.33 ± 0.05 | -0.29 ± 0.20 | -1.12 ± 0.30 | 1.53 |
|  |  |  | lateral | 0.33 ± 0.04 | 0.95 | -0.22 ± 0.03 | 0.00 ± 0.00 | -0.22 ± 0.06 | 0.29 |
| PS | chair rise | 1 | total_axial | 0.18 | 0.61 | -0.09 | -0.21 | -0.43 | 0.43 |
|  |  |  | medial | 0.05 | 0.17 | -0.02 | -0.09 | -0.15 | 0.15 |
|  |  |  | lateral | 0.14 | 0.47 | -0.07 | -0.12 | -0.29 | 0.29 |
| DM | gait | 8 | total_axial | 0.15 ± 0.03 | 0.53 | -0.08 ± 0.02 | -0.06 ± 0.06 | -0.10 ± 0.09 | 0.24 |
|  |  |  | medial | 0.23 ± 0.06 | 0.98 | -0.12 ± 0.03 | -0.05 ± 0.05 | 0.01 ± 0.07 | 0.11 |
|  |  |  | lateral | 0.13 ± 0.04 | 0.57 | 0.04 ± 0.02 | 0.23 ± 0.13 | 0.31 ± 0.16 | 0.51 |
| DM | chair rise | 1 | total_axial | 0.70 | 1.55 | -0.48 | -0.73 | -1.50 | 1.50 |
|  |  |  | medial | 0.38 | 0.74 | -0.28 | -0.62 | -0.70 | 0.70 |
|  |  |  | lateral | 0.33 | 0.84 | -0.20 | -0.09 | -0.64 | 0.64 |

