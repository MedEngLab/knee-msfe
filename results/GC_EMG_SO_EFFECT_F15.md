# Grand Challenge: sensitivity of predicted knee contact force to EMG-bounded static optimization at muscle strength x1.5

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_emg_f15.toml` vs `gc_jw_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.11 → 7.11 mm.
- **SC** (Level 0, generic knee): `gc_sc_emg_f15.toml` vs `gc_sc_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 10.05 → 10.05 mm.
- **PS** (Level 0, generic knee): `gc_ps_emg_f15.toml` vs `gc_ps_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 8.53 → 8.53 mm.
- **DM** (Level 0, generic knee): `gc_dm_emg_f15.toml` vs `gc_dm_f15.toml` (EMG-bounded static optimization (rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope) at maximum isometric force x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.34 → 11.34 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.28 ± 0.07 | 0.84 | -0.18 ± 0.06 | -0.09 ± 0.11 | -0.06 ± 0.05 | 0.12 |
|  |  |  | medial | 0.18 ± 0.04 | 0.49 | -0.13 ± 0.03 | -0.11 ± 0.16 | -0.09 ± 0.08 | 0.18 |
|  |  |  | lateral | 0.16 ± 0.02 | 0.52 | -0.05 ± 0.03 | 0.11 ± 0.11 | 0.05 ± 0.20 | 0.32 |
| JW | chair rise | 1 | total_axial | 0.03 | 0.11 | -0.02 | -0.01 | -0.01 | 0.01 |
|  |  |  | medial | 0.02 | 0.07 | -0.02 | 0.00 | -0.01 | 0.01 |
|  |  |  | lateral | 0.02 | 0.05 | -0.01 | 0.00 | 0.00 | 0.00 |
| SC | gait | 5 | total_axial | 0.52 ± 0.03 | 1.43 | -0.33 ± 0.04 | -0.18 ± 0.13 | -0.90 ± 0.12 | 1.04 |
|  |  |  | medial | 0.52 ± 0.04 | 1.41 | -0.32 ± 0.04 | -0.15 ± 0.10 | -1.09 ± 0.14 | 1.28 |
|  |  |  | lateral | 0.20 ± 0.03 | 0.60 | -0.01 ± 0.02 | 0.00 ± 0.05 | 0.24 ± 0.06 | 0.34 |
| PS | gait | 6 | total_axial | 0.77 ± 0.09 | 2.23 | -0.52 ± 0.07 | -0.29 ± 0.18 | -1.65 ± 0.33 | 2.21 |
|  |  |  | medial | 0.52 ± 0.09 | 1.65 | -0.35 ± 0.06 | -0.30 ± 0.21 | -1.16 ± 0.31 | 1.58 |
|  |  |  | lateral | 0.27 ± 0.04 | 0.81 | -0.17 ± 0.03 | 0.01 ± 0.01 | -0.20 ± 0.09 | 0.29 |
| PS | chair rise | 1 | total_axial | 0.16 | 0.54 | -0.08 | -0.16 | -0.30 | 0.30 |
|  |  |  | medial | 0.09 | 0.29 | -0.03 | -0.13 | -0.21 | 0.21 |
|  |  |  | lateral | 0.09 | 0.27 | -0.05 | -0.02 | -0.09 | 0.09 |
| DM | gait | 8 | total_axial | 0.15 ± 0.04 | 0.54 | -0.08 ± 0.03 | -0.08 ± 0.08 | -0.07 ± 0.09 | 0.25 |
|  |  |  | medial | 0.23 ± 0.06 | 0.92 | -0.12 ± 0.03 | -0.05 ± 0.05 | -0.05 ± 0.06 | 0.17 |
|  |  |  | lateral | 0.13 ± 0.04 | 0.57 | 0.04 ± 0.03 | 0.13 ± 0.14 | 0.37 ± 0.17 | 0.57 |
| DM | chair rise | 1 | total_axial | 0.65 | 1.46 | -0.43 | -0.64 | -1.43 | 1.43 |
|  |  |  | medial | 0.29 | 0.63 | -0.20 | -0.38 | -0.61 | 0.61 |
|  |  |  | lateral | 0.36 | 0.83 | -0.24 | -0.26 | -0.53 | 0.53 |

