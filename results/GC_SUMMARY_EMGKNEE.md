# Grand Challenge: OpenSim knee contact force vs instrumented implants

Generated 2026-11-23 23:01 UTC by `scripts/13_gc_cross_subject.py` from the subjects' current result files; per-subject definitions and per-trial values in each `work/gc_<ID>/RESULTS.md`. Regenerate after any rerun; do not edit by hand.

Lerner et al. (2015) model, scaled; static optimization and joint reaction analysis. Forces in body weights (BW); bias = predicted − measured; peak 1 / peak 2 error = maximum predicted − maximum measured in the first / second half of implanted stance. Mean ± SD over trials.

## Subjects and data

- **JW** (right knee, 66.7 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); static optimization in Python (kneemsfe.msk.emg_so), activation bounded by normalized EMG: implant-blind rule (candidates knee, delta 0.1, 10 % of frames); selected: chairrise vaslat, vasmed; gait medgas, rf, semimem, tfl; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Fourth competition eKnee README (Zhao et al. 2007); validated for gait only. Trials: jw_ngait_og1, jw_ngait_og2, jw_ngait_og3, jw_ngait_og4, jw_ngait_og5, jw_ngait_og7, jw_chairrise1.
- **SC** (left knee, 78.4 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); static optimization in Python (kneemsfe.msk.emg_so), activation bounded by normalized EMG: implant-blind rule (candidates knee, delta 0.1, 10 % of frames); selected: gait bifem, latgas, medgas, rf, sartorius, semimem, tfl; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Third competition Gait Trials eTibia README; 6 Hz Woltring-filtered data; validated for gait only. Trials: SC_ngait_og5, SC_ngait_og6, SC_ngait_og7, SC_ngait_og8, SC_ngait_og9. Ground reaction force correction: lab force sign (x, y, z) = (+1, -1, +1) on all plates.
- **PS** (left knee, 82.7 kg from force plates, mean vertical GRF over complete gait steps (scripts/16_gc_body_mass.py), documented 75.0 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); static optimization in Python (kneemsfe.msk.emg_so), activation bounded by normalized EMG: implant-blind rule (candidates knee, delta 0.1, 10 % of frames); selected: chairrise bifem, vaslat, vasmed; gait medgas, rf, sartorius, tfl; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Fifth competition Overground Gait eTibia README; '_id' variant omits Fx for comparison with inverse-dynamics-based predictions. Trials: PS_ngait_og_ss1, PS_ngait_og_ss3, PS_ngait_og_ss7, PS_ngait_og_ss8, PS_ngait_og_ss9, PS_ngait_og_ss11, PS_chairrise1. Marker corrections: R.ToeMedial<->R.ToeLateral (swap corrected), 1 of 7 trials.
- **DM** (right knee, 70.0 kg; OpenSim 4.5-2024-08-12-828309606; knee generic (Level 0); static optimization in Python (kneemsfe.msk.emg_so), activation bounded by normalized EMG: implant-blind rule (candidates knee, delta 0.1, 10 % of frames); selected: chairrise bifem, semimem, vaslat, vasmed; gait bifem, medgas, sartorius, semimem, tfl; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Second competition eTibia README (Meyer et al. 2011, SBC2011-53938), mapped to Fx, Fz, Ty; UNVERIFIED for the sixth-competition data. Trials: DM_ngait_og1, DM_ngait_og2, DM_ngait_og3, DM_ngait_og4, DM_ngait_og5, DM_ngait_og6, DM_ngait_og7, DM_ngait_og9, DM_chairrise1. Marker corrections: R.Thigh.Lateral (config), 9 of 9 trials; Sternum<->Neck (swap corrected), 5 of 9 trials.

## Gait: agreement with the implant

| subject | trials | quantity | RMSE | bias | r | peak 1 error | peak 2 error |
|---|---|---|---|---|---|---|---|
| JW | 6 | total_axial | 0.50 ± 0.07 | 0.05 ± 0.14 | 0.77 ± 0.07 | -0.21 ± 0.26 | 0.78 ± 0.25 |
|  |  | medial | 0.43 ± 0.09 | 0.24 ± 0.07 | 0.86 ± 0.04 | 0.03 ± 0.10 | 1.01 ± 0.28 |
|  |  | lateral | 0.41 ± 0.09 | -0.19 ± 0.09 | 0.23 ± 0.30 | 0.18 ± 0.10 | 0.15 ± 0.30 |
| SC | 5 | total_axial | 0.44 ± 0.08 | -0.21 ± 0.05 | 0.71 ± 0.19 | -0.53 ± 0.13 | -0.33 ± 0.08 |
|  |  | medial | 0.35 ± 0.03 | -0.22 ± 0.05 | 0.86 ± 0.07 | -0.35 ± 0.10 | -0.52 ± 0.09 |
|  |  | lateral | 0.26 ± 0.05 | 0.01 ± 0.02 | 0.60 ± 0.19 | 0.11 ± 0.15 | 0.28 ± 0.11 |
| PS | 6 | total_axial | 0.29 ± 0.06 | -0.06 ± 0.08 | 0.81 ± 0.05 | 0.05 ± 0.27 | 0.03 ± 0.16 |
|  |  | medial | 0.40 ± 0.06 | 0.32 ± 0.07 | 0.89 ± 0.04 | 0.31 ± 0.24 | 0.49 ± 0.14 |
|  |  | lateral | 0.45 ± 0.04 | -0.38 ± 0.04 | 0.47 ± 0.08 | -0.19 ± 0.06 | -0.29 ± 0.10 |
| DM | 8 | total_axial | 0.53 ± 0.09 | 0.01 ± 0.17 | 0.65 ± 0.09 | -0.07 ± 0.51 | -0.09 ± 0.41 |
|  |  | medial | 0.70 ± 0.20 | 0.57 ± 0.23 | 0.77 ± 0.08 | 0.58 ± 0.19 | 0.99 ± 0.38 |
|  |  | lateral | 0.69 ± 0.17 | -0.56 ± 0.21 | -0.04 ± 0.27 | -0.32 ± 0.36 | -0.63 ± 0.19 |

## Chair rise: total axial force (seat-unloaded window)

| subject | trial | RMSE | bias | r | peak 1 error | peak 2 error |
|---|---|---|---|---|---|---|
| JW | jw_chairrise1 | 1.74 | 1.36 | 0.99 | 2.64 | 2.96 |
| SC | none analyzed | – | – | – | – | – |
| PS | PS_chairrise1 | 0.69 | 0.19 | 0.89 | 1.29 | 1.29 |
| DM | DM_chairrise1 | 0.87 | 0.59 | 0.92 | 1.02 | 1.14 |

## Gait: solution checks

Residuals where every foot on the ground is on a force plate; force as % of peak net external force F, moment as % of COM height × F; Hicks et al. (2015): ≤ 5 % and ≤ 1 % (peak and RMS). Reserves: trials with a reserve torque of the implanted leg ≥ 5 % of the net joint moment (peak or RMS), and the largest reserve peak (% of net moment peak). Saturated: activation ≥ 0.95 in any frame.

| subject | SO frames | optimizer warnings | unsolved frames | resid. force peak (%) | resid. force RMS (%) | resid. moment peak (%) | resid. moment RMS (%) | reserves ≥ 5 % (trials) | saturated muscles, implanted leg (any trial) |
|---|---|---|---|---|---|---|---|---|---|
| JW | 605 | 3 | 0 | 9.0 ± 3.8 | 3.8 ± 0.4 | 3.7 ± 0.3 | 1.8 ± 0.1 | 2 of 6; worst hip_rotation 13.1 | glut_med1_r, glut_min1_r, glut_min2_r, glut_min3_r, iliacus_r, psoas_r, sar_r |
| SC | 475 | 25 | 0 | 8.2 ± 1.0 | 4.4 ± 0.4 | 3.6 ± 0.3 | 1.8 ± 0.1 | 5 of 5; worst hip_flexion 17.6 | glut_med1_l, glut_min1_l, glut_min2_l, glut_min3_l, iliacus_l, pect_l, psoas_l, soleus_l |
| PS | 599 | 8 | 0 | 7.6 ± 0.9 | 3.6 ± 0.3 | 4.1 ± 0.3 | 2.0 ± 0.1 | 1 of 6; worst hip_rotation 16.8 | ext_dig_l, gem_l, glut_med1_l, glut_med2_l, glut_med3_l, glut_min1_l, glut_min2_l, glut_min3_l, iliacus_l, lat_gas_l, pect_l, per_long_l, per_tert_l, peri_l, psoas_l, soleus_l, tib_ant_l |
| DM | 856 | 0 | 0 | 8.1 ± 3.6 | 3.3 ± 0.5 | 3.6 ± 0.4 | 2.2 ± 0.1 | 0 of 8; worst subtalar_angle 0.3 | glut_med1_r |

