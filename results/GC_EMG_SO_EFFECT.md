# Grand Challenge: sensitivity of predicted knee contact force to EMG-bounded static optimization

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_emg.toml` vs `gc_jw.toml` (EMG-bounded static optimization: rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.11 → 7.11 mm.
- **SC** (Level 0, generic knee): `gc_sc_emg.toml` vs `gc_sc.toml` (EMG-bounded static optimization: rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 10.05 → 10.05 mm.
- **PS** (Level 0, generic knee): `gc_ps_emg.toml` vs `gc_ps.toml` (EMG-bounded static optimization: rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 8.53 → 8.53 mm.
- **DM** (Level 0, generic knee): `gc_dm_emg.toml` vs `gc_dm.toml` (EMG-bounded static optimization: rectus femoris, gastrocnemii and hamstrings activation <= normalized EMG envelope). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.34 → 11.34 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.37 ± 0.09 | 1.72 | -0.24 ± 0.07 | -0.12 ± 0.17 | -0.21 ± 0.10 | 0.35 |
|  |  |  | medial | 0.25 ± 0.06 | 1.02 | -0.19 ± 0.04 | -0.15 ± 0.20 | -0.15 ± 0.11 | 0.26 |
|  |  |  | lateral | 0.19 ± 0.05 | 0.95 | -0.06 ± 0.04 | 0.06 ± 0.06 | 0.04 ± 0.28 | 0.52 |
| JW | chair rise | 1 | total_axial | 0.03 | 0.10 | -0.02 | -0.02 | -0.02 | 0.02 |
|  |  |  | medial | 0.02 | 0.07 | -0.02 | -0.03 | -0.01 | 0.01 |
|  |  |  | lateral | 0.02 | 0.04 | -0.01 | 0.00 | 0.00 | 0.00 |
| SC | gait | 5 | total_axial | 0.59 ± 0.02 | 2.02 | -0.39 ± 0.02 | -0.24 ± 0.12 | -1.36 ± 0.19 | 1.57 |
|  |  |  | medial | 0.59 ± 0.04 | 1.49 | -0.38 ± 0.04 | -0.17 ± 0.12 | -1.31 ± 0.15 | 1.47 |
|  |  |  | lateral | 0.25 ± 0.03 | 0.83 | -0.01 ± 0.03 | 0.01 ± 0.08 | 0.03 ± 0.09 | 0.16 |
| PS | gait | 6 | total_axial | 0.80 ± 0.07 | 2.18 | -0.55 ± 0.05 | -0.31 ± 0.20 | -1.69 ± 0.26 | 2.16 |
|  |  |  | medial | 0.55 ± 0.09 | 1.79 | -0.38 ± 0.07 | -0.35 ± 0.26 | -1.24 ± 0.33 | 1.78 |
|  |  |  | lateral | 0.27 ± 0.03 | 0.78 | -0.17 ± 0.02 | -0.04 ± 0.06 | -0.22 ± 0.10 | 0.32 |
| PS | chair rise | 1 | total_axial | 0.16 | 0.56 | -0.07 | -0.08 | 0.10 | 0.10 |
|  |  |  | medial | 0.10 | 0.44 | -0.02 | -0.10 | 0.02 | 0.02 |
|  |  |  | lateral | 0.09 | 0.27 | -0.05 | 0.02 | 0.08 | 0.08 |
| DM | gait | 8 | total_axial | 0.21 ± 0.05 | 0.57 | -0.13 ± 0.04 | -0.15 ± 0.14 | -0.17 ± 0.17 | 0.53 |
|  |  |  | medial | 0.27 ± 0.06 | 1.02 | -0.16 ± 0.03 | -0.09 ± 0.06 | -0.15 ± 0.12 | 0.35 |
|  |  |  | lateral | 0.16 ± 0.04 | 0.62 | 0.03 ± 0.04 | 0.13 ± 0.17 | 0.39 ± 0.17 | 0.61 |
| DM | chair rise | 1 | total_axial | 0.65 | 1.63 | -0.46 | -0.38 | -1.33 | 1.33 |
|  |  |  | medial | 0.28 | 0.73 | -0.21 | -0.31 | -0.54 | 0.54 |
|  |  |  | lateral | 0.37 | 0.90 | -0.25 | -0.06 | -0.51 | 0.51 |

