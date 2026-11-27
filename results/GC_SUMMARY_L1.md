# Grand Challenge: OpenSim knee contact force vs instrumented implants

Generated 2026-11-23 23:01 UTC by `scripts/13_gc_cross_subject.py` from the subjects' current result files; per-subject definitions and per-trial values in each `work/gc_<ID>/RESULTS.md`. Regenerate after any rerun; do not edit by hand.

Lerner et al. (2015) model, scaled; static optimization and joint reaction analysis. Forces in body weights (BW); bias = predicted − measured; peak 1 / peak 2 error = maximum predicted − maximum measured in the first / second half of implanted stance. Mean ± SD over trials.

## Subjects and data

- **JW** (right knee, 66.7 kg; OpenSim 4.5-2024-08-12-828309606; knee personalized (Level 1): -3.36/+0.00 deg femoral/tibial varus(+), contact 22.4/21.3 mm medial/lateral, source: GC fourth competition 'JW Right Leg Model.osim' (CT and implant CAD), scripts/14_gc_knee_geometry.py; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Fourth competition eKnee README (Zhao et al. 2007); validated for gait only. Trials: jw_ngait_og1, jw_ngait_og2, jw_ngait_og3, jw_ngait_og4, jw_ngait_og5, jw_ngait_og7, jw_chairrise1.
- **SC** (left knee, 78.4 kg; OpenSim 4.5-2024-08-12-828309606; knee personalized (Level 1): +2.04/-1.09 deg femoral/tibial varus(+), contact 27.8/25.0 mm medial/lateral, source: GC third competition 'SC Left Leg Model.osim' (CT and implant CAD), scripts/14_gc_knee_geometry.py; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Third competition Gait Trials eTibia README; 6 Hz Woltring-filtered data; validated for gait only. Trials: SC_ngait_og5, SC_ngait_og6, SC_ngait_og7, SC_ngait_og8, SC_ngait_og9. Ground reaction force correction: lab force sign (x, y, z) = (+1, -1, +1) on all plates.
- **DM** (right knee, 70.0 kg; OpenSim 4.5-2024-08-12-828309606; knee personalized (Level 1): -3.00/-3.00 deg femoral/tibial varus(+), contact 23.0/17.0 mm medial/lateral, source: Lerner et al. (2015) J Biomech 48(4):644-650, fully informed model of DM; low-pass 6 Hz ground reaction forces, 6 Hz coordinates). Measured loads: Second competition eTibia README (Meyer et al. 2011, SBC2011-53938), mapped to Fx, Fz, Ty; UNVERIFIED for the sixth-competition data. Trials: DM_ngait_og1, DM_ngait_og2, DM_ngait_og3, DM_ngait_og4, DM_ngait_og5, DM_ngait_og6, DM_ngait_og7, DM_ngait_og9, DM_chairrise1. Marker corrections: R.Thigh.Lateral (config), 9 of 9 trials; Sternum<->Neck (swap corrected), 5 of 9 trials.

## Gait: agreement with the implant

| subject | trials | quantity | RMSE | bias | r | peak 1 error | peak 2 error |
|---|---|---|---|---|---|---|---|
| JW | 6 | total_axial | 0.61 ± 0.13 | 0.31 ± 0.13 | 0.77 ± 0.07 | -0.08 ± 0.19 | 1.09 ± 0.32 |
|  |  | medial | 0.41 ± 0.10 | 0.23 ± 0.08 | 0.83 ± 0.06 | -0.05 ± 0.16 | 0.85 ± 0.22 |
|  |  | lateral | 0.34 ± 0.06 | 0.08 ± 0.08 | 0.52 ± 0.17 | 0.24 ± 0.17 | 0.61 ± 0.28 |
| SC | 5 | total_axial | 0.60 ± 0.12 | 0.27 ± 0.07 | 0.78 ± 0.10 | -0.26 ± 0.21 | 1.23 ± 0.25 |
|  |  | medial | 0.39 ± 0.10 | 0.06 ± 0.07 | 0.82 ± 0.09 | -0.33 ± 0.20 | 0.58 ± 0.22 |
|  |  | lateral | 0.30 ± 0.05 | 0.21 ± 0.03 | 0.70 ± 0.17 | 0.11 ± 0.12 | 0.67 ± 0.09 |
| DM | 8 | total_axial | 0.52 ± 0.10 | 0.08 ± 0.16 | 0.68 ± 0.10 | 0.07 ± 0.54 | -0.05 ± 0.37 |
|  |  | medial | 0.40 ± 0.11 | 0.21 ± 0.23 | 0.77 ± 0.11 | -0.02 ± 0.18 | 0.34 ± 0.32 |
|  |  | lateral | 0.42 ± 0.09 | -0.13 ± 0.22 | 0.18 ± 0.22 | 0.05 ± 0.50 | -0.46 ± 0.15 |

## Chair rise: total axial force (seat-unloaded window)

| subject | trial | RMSE | bias | r | peak 1 error | peak 2 error |
|---|---|---|---|---|---|---|
| JW | jw_chairrise1 | 1.69 | 1.34 | 0.99 | 2.51 | 2.88 |
| SC | none analyzed | – | – | – | – | – |
| DM | DM_chairrise1 | 1.83 | 1.29 | 0.89 | 2.62 | 3.56 |

## Gait: solution checks

Residuals where every foot on the ground is on a force plate; force as % of peak net external force F, moment as % of COM height × F; Hicks et al. (2015): ≤ 5 % and ≤ 1 % (peak and RMS). Reserves: trials with a reserve torque of the implanted leg ≥ 5 % of the net joint moment (peak or RMS), and the largest reserve peak (% of net moment peak). Saturated: activation ≥ 0.95 in any frame.

| subject | SO frames | optimizer warnings | unsolved frames | resid. force peak (%) | resid. force RMS (%) | resid. moment peak (%) | resid. moment RMS (%) | reserves ≥ 5 % (trials) | saturated muscles, implanted leg (any trial) |
|---|---|---|---|---|---|---|---|---|---|
| JW | 610 | 0 | 0 | 8.9 ± 3.8 | 3.8 ± 0.4 | 3.7 ± 0.3 | 1.8 ± 0.1 | 0 of 6; worst hip_rotation 0.6 | bifemsh_r, glut_med1_r, glut_min1_r, iliacus_r, med_gas_r, psoas_r, tfl_r |
| SC | 480 | 0 | 0 | 8.2 ± 1.0 | 4.4 ± 0.4 | 3.6 ± 0.3 | 1.7 ± 0.1 | 0 of 5; worst hip_rotation 1.4 | glut_med1_l, iliacus_l, med_gas_l, psoas_l |
| DM | 863 | 0 | 0 | 8.2 ± 3.5 | 3.3 ± 0.5 | 3.6 ± 0.4 | 2.2 ± 0.1 | 0 of 8; worst subtalar_angle 0.3 | glut_med1_r |

