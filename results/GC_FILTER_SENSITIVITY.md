# Grand Challenge: sensitivity of predicted knee contact force to ground reaction force filtering (15 Hz vs matched 6 Hz)

Generated 2026-11-23 23:02 UTC by `scripts/15_calibration_sensitivity.py` from the current result files of the reference and variant runs. Regenerate after any rerun; do not edit by hand.

Variant: the change stated per subject below; everything else identical, including the experimental data, trials and analysis windows. Δ = variant − reference. Predicted-force difference on the 101-point comparison interval (implanted stance for gait, seat-unloaded window for chair rise), in body weights (BW): RMS over the interval (mean ± SD over trials) and the maximum over all trials. Metric changes: mean ± SD over trials of the per-trial change; peak 1 / peak 2 = first / second half of the interval.

## Runs

- **JW** (Level 0, generic knee): `gc_jw_grf15.toml` vs `gc_jw.toml` (ground reaction forces low-pass 15 Hz (coordinates 6 Hz)). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 7.11 → 7.11 mm.
- **SC** (Level 0, generic knee): `gc_sc_grf15.toml` vs `gc_sc.toml` (ground reaction forces low-pass 15 Hz (coordinates 6 Hz)). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 10.05 → 10.05 mm.
- **PS** (Level 0, generic knee): `gc_ps_grf15.toml` vs `gc_ps.toml` (ground reaction forces low-pass 15 Hz (coordinates 6 Hz)). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 8.53 → 8.53 mm.
- **DM** (Level 0, generic knee): `gc_dm_grf15.toml` vs `gc_dm.toml` (ground reaction forces low-pass 15 Hz (coordinates 6 Hz)). Static pose change (deg), largest: hip_flexion_r +0.0, hip_adduction_r +0.0, hip_rotation_r +0.0, knee_angle_r +0.0. Gait marker error 11.34 → 11.34 mm.

## Change in predicted contact force and agreement metrics

| subject | task | trials | quantity | Δ predicted, RMS | Δ predicted, max | Δ bias | Δ peak 1 error | Δ peak 2 error | largest abs. Δ peak 2 error |
|---|---|---|---|---|---|---|---|---|---|
| JW | gait | 6 | total_axial | 0.19 ± 0.03 | 0.90 | 0.03 ± 0.01 | 0.08 ± 0.02 | 0.12 ± 0.20 | 0.37 |
|  |  |  | medial | 0.09 ± 0.02 | 0.46 | 0.02 ± 0.01 | 0.04 ± 0.02 | 0.03 ± 0.05 | 0.07 |
|  |  |  | lateral | 0.13 ± 0.02 | 0.53 | 0.01 ± 0.01 | 0.30 ± 0.14 | 0.20 ± 0.11 | 0.32 |
| JW | chair rise | 1 | total_axial | 0.02 | 0.06 | 0.00 | 0.00 | 0.01 | 0.01 |
|  |  |  | medial | 0.01 | 0.03 | 0.00 | -0.01 | 0.00 | 0.00 |
|  |  |  | lateral | 0.01 | 0.04 | 0.00 | 0.01 | 0.01 | 0.01 |
| SC | gait | 5 | total_axial | 0.18 ± 0.02 | 0.74 | 0.03 ± 0.01 | 0.02 ± 0.04 | 0.44 ± 0.13 | 0.66 |
|  |  |  | medial | 0.12 ± 0.02 | 0.37 | 0.01 ± 0.00 | 0.00 ± 0.03 | 0.16 ± 0.09 | 0.24 |
|  |  |  | lateral | 0.11 ± 0.01 | 0.43 | 0.01 ± 0.00 | 0.14 ± 0.07 | 0.28 ± 0.06 | 0.34 |
| PS | gait | 6 | total_axial | 0.18 ± 0.02 | 0.66 | 0.02 ± 0.01 | -0.02 ± 0.01 | 0.01 ± 0.05 | 0.09 |
|  |  |  | medial | 0.13 ± 0.04 | 0.46 | 0.02 ± 0.01 | 0.04 ± 0.13 | 0.02 ± 0.10 | 0.21 |
|  |  |  | lateral | 0.14 ± 0.01 | 0.55 | 0.00 ± 0.01 | 0.26 ± 0.10 | 0.09 ± 0.05 | 0.17 |
| PS | chair rise | 1 | total_axial | 0.03 | 0.08 | 0.00 | 0.01 | -0.07 | 0.07 |
|  |  |  | medial | 0.02 | 0.04 | 0.00 | 0.02 | -0.01 | 0.01 |
|  |  |  | lateral | 0.02 | 0.05 | 0.00 | 0.01 | -0.04 | 0.04 |
| DM | gait | 8 | total_axial | 0.13 ± 0.01 | 0.62 | -0.01 ± 0.01 | 0.14 ± 0.08 | 0.03 ± 0.05 | 0.12 |
|  |  |  | medial | 0.09 ± 0.01 | 0.42 | 0.00 ± 0.01 | 0.04 ± 0.02 | 0.01 ± 0.05 | 0.10 |
|  |  |  | lateral | 0.09 ± 0.02 | 0.38 | -0.01 ± 0.01 | 0.10 ± 0.07 | 0.03 ± 0.03 | 0.09 |
| DM | chair rise | 1 | total_axial | 0.03 | 0.08 | 0.00 | 0.02 | 0.04 | 0.04 |
|  |  |  | medial | 0.01 | 0.04 | 0.00 | 0.00 | 0.03 | 0.03 |
|  |  |  | lateral | 0.02 | 0.05 | 0.00 | 0.02 | 0.01 | 0.01 |

Comparison interval differs between the runs (the variant changes event detection, e.g. seat contact, which uses body mass), so the 101-point differences of these trials are not like-for-like: JW jw_ngait_og1: 1.66-2.38 s vs 1.68-2.38 s; JW jw_ngait_og2: 4.98-5.70 s vs 5.00-5.70 s; JW jw_ngait_og3: 2.05-2.79 s vs 2.06-2.79 s; JW jw_ngait_og4: 5.30-6.05 s vs 5.32-6.05 s; JW jw_ngait_og5: 2.18-2.92 s vs 2.20-2.91 s; JW jw_ngait_og7: 2.17-2.92 s vs 2.19-2.92 s; SC SC_ngait_og9: 2.72-3.40 s vs 2.74-3.41 s; PS PS_ngait_og_ss1: 5.13-5.86 s vs 5.14-5.85 s; PS PS_ngait_og_ss3: 4.26-4.99 s vs 4.27-4.97 s; PS PS_ngait_og_ss7: 5.04-5.79 s vs 5.05-5.79 s; PS PS_ngait_og_ss8: 3.13-3.86 s vs 3.14-3.85 s; PS PS_ngait_og_ss9: 4.19-4.91 s vs 4.20-4.91 s; PS PS_ngait_og_ss11: 6.10-6.83 s vs 6.11-6.82 s; DM DM_ngait_og2: 3.32-4.14 s vs 3.33-4.16 s; DM DM_ngait_og4: 3.07-3.85 s vs 3.08-3.85 s; DM DM_ngait_og6: 2.97-3.75 s vs 2.98-3.75 s; DM DM_ngait_og9: 3.20-4.01 s vs 3.21-4.02 s.
