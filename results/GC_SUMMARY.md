# Grand Challenge: OpenSim knee contact force vs instrumented implants

Generated 2026-11-23 23:01 UTC by `scripts/13_gc_cross_subject.py` from the subjects' current result files; per-subject definitions and per-trial values in each `work/gc_<ID>/RESULTS.md`. Regenerate after any rerun; do not edit by hand.

Lerner et al. (2015) model, scaled; static optimization and joint reaction analysis. Forces in body weights (BW); bias = predicted − measured; peak 1 / peak 2 error = maximum predicted − maximum measured in the first / second half of implanted stance. Mean ± SD over trials.

## Subjects and data

- **JW** (right knee, 66.7 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Fourth competition eKnee README (Zhao et al. 2007); validated for gait only. Trials: jw_ngait_og1, jw_ngait_og2, jw_ngait_og3, jw_ngait_og4, jw_ngait_og5, jw_ngait_og7, jw_chairrise1.
- **SC** (left knee, 78.4 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Third competition Gait Trials eTibia README; 6 Hz Woltring-filtered data; validated for gait only. Trials: SC_ngait_og5, SC_ngait_og6, SC_ngait_og7, SC_ngait_og8, SC_ngait_og9. Ground reaction force correction: lab force sign (x, y, z) = (+1, -1, +1) on all plates.
- **PS** (left knee, 82.7 kg from force plates, mean vertical GRF over complete gait steps (scripts/16_gc_body_mass.py), documented 75.0 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Fifth competition Overground Gait eTibia README; '_id' variant omits Fx for comparison with inverse-dynamics-based predictions. Trials: PS_ngait_og_ss1, PS_ngait_og_ss3, PS_ngait_og_ss7, PS_ngait_og_ss8, PS_ngait_og_ss9, PS_ngait_og_ss11, PS_chairrise1. Marker corrections: R.ToeMedial<->R.ToeLateral (swap corrected), 1 of 7 trials.
- **DM** (right knee, 70.0 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Second competition eTibia README (Meyer et al. 2011, SBC2011-53938), mapped to Fx, Fz, Ty; UNVERIFIED for the sixth-competition data. Trials: DM_ngait_og1, DM_ngait_og2, DM_ngait_og3, DM_ngait_og4, DM_ngait_og5, DM_ngait_og6, DM_ngait_og7, DM_ngait_og9, DM_chairrise1. Marker corrections: R.Thigh.Lateral (config), 9 of 9 trials; Sternum<->Neck (swap corrected), 5 of 9 trials.

## Gait: agreement with the implant

| subject | trials | quantity | RMSE | bias | r | peak 1 error | peak 2 error |
|---|---|---|---|---|---|---|---|
| JW | 6 | total_axial | 0.62 ± 0.12 | 0.33 ± 0.13 | 0.77 ± 0.07 | -0.08 ± 0.19 | 1.10 ± 0.27 |
|  |  | medial | 0.57 ± 0.10 | 0.42 ± 0.08 | 0.84 ± 0.05 | 0.18 ± 0.15 | 1.17 ± 0.20 |
|  |  | lateral | 0.34 ± 0.06 | -0.09 ± 0.08 | 0.42 ± 0.20 | 0.08 ± 0.17 | 0.34 ± 0.26 |
| SC | 5 | total_axial | 0.59 ± 0.12 | 0.26 ± 0.07 | 0.78 ± 0.10 | -0.28 ± 0.21 | 1.22 ± 0.26 |
|  |  | medial | 0.48 ± 0.12 | 0.19 ± 0.08 | 0.82 ± 0.09 | -0.17 ± 0.22 | 0.85 ± 0.24 |
|  |  | lateral | 0.20 ± 0.04 | 0.07 ± 0.04 | 0.72 ± 0.15 | 0.09 ± 0.12 | 0.40 ± 0.11 |
| PS | 6 | total_axial | 0.84 ± 0.08 | 0.53 ± 0.08 | 0.63 ± 0.08 | 0.28 ± 0.25 | 1.85 ± 0.25 |
|  |  | medial | 0.88 ± 0.07 | 0.68 ± 0.08 | 0.77 ± 0.05 | 0.63 ± 0.26 | 1.73 ± 0.33 |
|  |  | lateral | 0.27 ± 0.02 | -0.15 ± 0.03 | 0.35 ± 0.21 | -0.19 ± 0.06 | -0.05 ± 0.12 |
| DM | 8 | total_axial | 0.54 ± 0.09 | 0.14 ± 0.18 | 0.68 ± 0.11 | 0.09 ± 0.53 | 0.13 ± 0.41 |
|  |  | medial | 0.83 ± 0.23 | 0.74 ± 0.24 | 0.79 ± 0.09 | 0.67 ± 0.18 | 1.13 ± 0.38 |
|  |  | lateral | 0.71 ± 0.17 | -0.60 ± 0.22 | -0.20 ± 0.35 | -0.46 ± 0.40 | -1.00 ± 0.21 |

## Chair rise: total axial force (seat-unloaded window)

| subject | trial | RMSE | bias | r | peak 1 error | peak 2 error |
|---|---|---|---|---|---|---|
| JW | jw_chairrise1 | 1.70 | 1.35 | 0.99 | 2.53 | 2.90 |
| SC | none analyzed | – | – | – | – | – |
| PS | PS_chairrise1 | 1.00 | 0.39 | 0.91 | 2.26 | 2.17 |
| DM | DM_chairrise1 | 1.75 | 1.26 | 0.90 | 2.40 | 2.88 |

## Gait: solution checks

Residuals where every foot on the ground is on a force plate; force as % of peak net external force F, moment as % of COM height × F; Hicks et al. (2015): ≤ 5 % and ≤ 1 % (peak and RMS). Reserves: trials with a reserve torque of the implanted leg ≥ 5 % of the net joint moment (peak or RMS), and the largest reserve peak (% of net moment peak). Saturated: activation ≥ 0.95 in any frame.

| subject | SO frames | optimizer warnings | unsolved frames | resid. force peak (%) | resid. force RMS (%) | resid. moment peak (%) | resid. moment RMS (%) | reserves ≥ 5 % (trials) | saturated muscles, implanted leg (any trial) |
|---|---|---|---|---|---|---|---|---|---|
| JW | 610 | 0 | 0 | 9.0 ± 3.8 | 3.8 ± 0.4 | 3.7 ± 0.3 | 1.8 ± 0.1 | 0 of 6; worst hip_flexion 0.3 | bifemsh_r, glut_med1_r, iliacus_r, med_gas_r, psoas_r, tfl_r |
| SC | 480 | 0 | 0 | 8.2 ± 1.0 | 4.4 ± 0.4 | 3.6 ± 0.3 | 1.8 ± 0.1 | 0 of 5; worst hip_rotation 1.7 | glut_med1_l, iliacus_l, med_gas_l, psoas_l |
| PS | 604 | 0 | 0 | 7.6 ± 0.9 | 3.6 ± 0.3 | 4.1 ± 0.3 | 2.0 ± 0.1 | 0 of 6; worst subtalar_angle 0.8 | ext_dig_l, glut_med1_l, glut_med2_l, per_tert_l, soleus_l, tib_ant_l |
| DM | 863 | 0 | 0 | 8.1 ± 3.6 | 3.3 ± 0.5 | 3.6 ± 0.4 | 2.2 ± 0.1 | 0 of 8; worst hip_rotation 0.2 | glut_med1_r |

## Gait: sensitivity to residual reduction (RRA)

Comparison restricted to the part of implanted stance with all external loads measured.

| subject | quantity | RMSE, IK | RMSE, RRA | RRA − IK, RMS | RRA − IK, max | stance covered (%) | RRA mass change (kg) | pelvis shift (mm) |
|---|---|---|---|---|---|---|---|---|
| JW | total_axial | 0.69 ± 0.18 | 0.77 ± 0.25 | 0.24 ± 0.12 | 0.79 ± 0.37 | 62 ± 2 | -0.56 ± 0.36 | 42 ± 3 |
|  | medial | 0.71 ± 0.13 | 0.56 ± 0.13 | 0.19 ± 0.03 | 0.47 ± 0.10 |  |  |  |
|  | lateral | 0.35 ± 0.08 | 0.47 ± 0.13 | 0.22 ± 0.07 | 0.66 ± 0.26 |  |  |  |
| SC | total_axial | 0.70 ± 0.16 | 0.84 ± 0.14 | 0.19 ± 0.02 | 0.57 ± 0.04 | 61 ± 1 | 0.93 ± 0.05 | 36 ± 2 |
|  | medial | 0.58 ± 0.16 | 0.69 ± 0.16 | 0.16 ± 0.01 | 0.41 ± 0.01 |  |  |  |
|  | lateral | 0.19 ± 0.04 | 0.23 ± 0.04 | 0.05 ± 0.01 | 0.16 ± 0.04 |  |  |  |
| PS | total_axial | 0.84 ± 0.08 | 1.12 ± 0.10 | 0.34 ± 0.04 | 0.86 ± 0.27 | 100 ± 0 | 0.22 ± 0.11 | 31 ± 3 |
|  | medial | 0.88 ± 0.07 | 1.22 ± 0.10 | 0.38 ± 0.04 | 0.71 ± 0.16 |  |  |  |
|  | lateral | 0.27 ± 0.02 | 0.37 ± 0.04 | 0.14 ± 0.03 | 0.32 ± 0.07 |  |  |  |
| DM | total_axial | 0.55 ± 0.15 | 0.52 ± 0.14 | 0.14 ± 0.07 | 0.30 ± 0.12 | 67 ± 14 | 0.36 ± 0.37 | 43 ± 8 |
|  | medial | 0.90 ± 0.31 | 0.77 ± 0.21 | 0.29 ± 0.14 | 0.55 ± 0.24 |  |  |  |
|  | lateral | 0.78 ± 0.23 | 0.72 ± 0.19 | 0.21 ± 0.09 | 0.36 ± 0.11 |  |  |  |

