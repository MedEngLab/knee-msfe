# Grand Challenge: sensitivity of predicted knee contact force to maximum isometric force x1.5 (standard static optimization)

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_f15.toml` vs `gc_jw.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.11 → 7.11 mm.
- **SC** (Level 0, generic knee): `gc_sc_f15.toml` vs `gc_sc.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 10.05 → 10.05 mm.
- **PS** (Level 0, generic knee): `gc_ps_f15.toml` vs `gc_ps.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 8.53 → 8.53 mm.
- **DM** (Level 0, generic knee): `gc_dm_f15.toml` vs `gc_dm.toml` (maximum isometric force of every muscle x1.5). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.34 → 11.34 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.12 ± 0.10 | 1.35 | 0.03 ± 0.03 | 0.04 ± 0.05 | -0.01 ± 0.09 | 0.16 |
|  |  |  | medial | 0.05 ± 0.04 | 0.52 | 0.01 ± 0.01 | 0.01 ± 0.02 | 0.04 ± 0.04 | 0.08 |
|  |  |  | lateral | 0.07 ± 0.06 | 0.82 | 0.02 ± 0.02 | 0.04 ± 0.02 | -0.20 ± 0.29 | 0.76 |
| JW | chair rise | 1 | total_axial | 0.06 | 0.10 | 0.05 | 0.04 | 0.04 | 0.04 |
|  |  |  | medial | 0.03 | 0.06 | 0.03 | 0.02 | 0.02 | 0.02 |
|  |  |  | lateral | 0.03 | 0.05 | 0.03 | 0.02 | 0.02 | 0.02 |
| SC | gait | 5 | total_axial | 0.13 ± 0.04 | 0.89 | 0.02 ± 0.03 | 0.06 ± 0.00 | -0.40 ± 0.22 | 0.72 |
|  |  |  | medial | 0.07 ± 0.02 | 0.45 | 0.01 ± 0.02 | 0.03 ± 0.00 | -0.04 ± 0.09 | 0.18 |
|  |  |  | lateral | 0.06 ± 0.02 | 0.44 | 0.01 ± 0.01 | 0.06 ± 0.02 | -0.28 ± 0.10 | 0.44 |
| PS | gait | 6 | total_axial | 0.07 ± 0.00 | 0.12 | 0.06 ± 0.00 | 0.07 ± 0.01 | 0.07 ± 0.01 | 0.08 |
|  |  |  | medial | 0.03 ± 0.00 | 0.06 | 0.03 ± 0.00 | 0.04 ± 0.01 | 0.04 ± 0.01 | 0.04 |
|  |  |  | lateral | 0.03 ± 0.00 | 0.08 | 0.03 ± 0.00 | 0.02 ± 0.00 | 0.03 ± 0.00 | 0.03 |
| PS | chair rise | 1 | total_axial | 0.06 | 0.25 | 0.03 | 0.17 | -0.01 | 0.01 |
|  |  |  | medial | 0.04 | 0.25 | 0.01 | 0.00 | 0.01 | 0.01 |
|  |  |  | lateral | 0.04 | 0.21 | 0.02 | 0.17 | -0.02 | 0.02 |
| DM | gait | 8 | total_axial | 0.08 ± 0.01 | 0.14 | 0.07 ± 0.01 | 0.06 ± 0.00 | 0.08 ± 0.02 | 0.12 |
|  |  |  | medial | 0.04 ± 0.00 | 0.07 | 0.03 ± 0.00 | 0.03 ± 0.01 | 0.04 ± 0.01 | 0.07 |
|  |  |  | lateral | 0.04 ± 0.00 | 0.09 | 0.04 ± 0.00 | 0.08 ± 0.02 | 0.04 ± 0.01 | 0.06 |
| DM | chair rise | 1 | total_axial | 0.06 | 0.20 | 0.03 | 0.08 | -0.16 | 0.16 |
|  |  |  | medial | 0.03 | 0.10 | 0.01 | -0.01 | -0.07 | 0.07 |
|  |  |  | lateral | 0.04 | 0.10 | 0.02 | 0.08 | -0.09 | 0.09 |

