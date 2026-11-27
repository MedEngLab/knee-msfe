# Grand Challenge: sensitivity of predicted knee contact force to EMG-bounded static optimization at muscle strength x1.5, Level 1

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 1, personalized knee): `gc_jw_l1_emg_f15.toml` vs `gc_jw_l1_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.05 → 7.05 mm.
- **SC** (Level 1, personalized knee): `gc_sc_l1_emg_f15.toml` vs `gc_sc_l1_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 9.96 → 9.96 mm.
- **DM** (Level 1, personalized knee): `gc_dm_l1_emg_f15.toml` vs `gc_dm_l1_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.36 → 11.36 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.25 ± 0.06 | 0.79 | -0.15 ± 0.05 | -0.08 ± 0.09 | 0.00 ± 0.01 | 0.02 |
|  |  |  | medial | 0.16 ± 0.03 | 0.45 | -0.11 ± 0.03 | -0.11 ± 0.15 | -0.03 ± 0.04 | 0.09 |
|  |  |  | lateral | 0.14 ± 0.02 | 0.49 | -0.04 ± 0.03 | 0.05 ± 0.07 | 0.07 ± 0.16 | 0.29 |
| JW | chair rise | 1 | total_axial | 0.04 | 0.10 | -0.02 | -0.01 | 0.00 | 0.00 |
|  |  |  | medial | 0.02 | 0.07 | -0.02 | 0.00 | 0.00 | 0.00 |
|  |  |  | lateral | 0.02 | 0.04 | -0.01 | 0.00 | 0.00 | 0.00 |
| SC | gait | 5 | total_axial | 0.53 ± 0.03 | 1.46 | -0.34 ± 0.04 | -0.21 ± 0.13 | -0.93 ± 0.13 | 1.10 |
|  |  |  | medial | 0.45 ± 0.04 | 1.24 | -0.28 ± 0.04 | -0.14 ± 0.09 | -0.97 ± 0.12 | 1.13 |
|  |  |  | lateral | 0.19 ± 0.02 | 0.68 | -0.06 ± 0.02 | 0.00 ± 0.04 | 0.08 ± 0.06 | 0.18 |
| DM | gait | 8 | total_axial | 0.12 ± 0.03 | 0.44 | -0.07 ± 0.02 | -0.07 ± 0.07 | -0.04 ± 0.05 | 0.16 |
|  |  |  | medial | 0.18 ± 0.05 | 0.74 | -0.09 ± 0.03 | -0.03 ± 0.04 | -0.02 ± 0.03 | 0.09 |
|  |  |  | lateral | 0.13 ± 0.04 | 0.54 | 0.03 ± 0.03 | 0.02 ± 0.10 | 0.36 ± 0.18 | 0.52 |
| DM | chair rise | 1 | total_axial | 0.57 | 1.44 | -0.37 | -0.29 | -1.00 | 1.00 |
|  |  |  | medial | 0.17 | 0.41 | -0.12 | -0.20 | -0.25 | 0.25 |
|  |  |  | lateral | 0.40 | 1.03 | -0.26 | -0.10 | -0.73 | 0.73 |

