# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-12-06 17:30 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_emgknee_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.011 BW.
- **SC** (`gc_SC_emgknee_f15`): 5 trials; max |comparison-file peak - JRA compression| 0.008 BW.
- **PS** (`gc_PS_emgknee_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.004 BW.
- **DM** (`gc_DM_emgknee_f15`): 9 trials; max |comparison-file peak - JRA compression| 0.012 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_emgknee_f15 | gait | peak1 | 2.04 | 2.13 | 0.85 | 0.20 | 0.16 | 0.05 | 0.78 | 15 | 0.034 | 50 | 0.75 | 0.14 | 0.16 | 0.09 |
| gc_JW_emgknee_f15 | gait | peak2 | 3.50 | 2.41 | 0.18 | 0.32 | 1.90 | 0.19 | 0.92 | 1 | -0.039 | 51 | 0.09 | 0.09 | 1.91 | 0.77 |
| gc_JW_emgknee_f15 | chair rise | peak1 | 4.75 | 2.06 | 4.45 | -0.15 | 0.06 | 0.00 | 0.39 | 104 | 0.102 | 25 | 4.07 | 0.48 | 0.06 | 0.07 |
| gc_JW_emgknee_f15 | chair rise | peak2 | 5.14 | 2.16 | 4.69 | -0.02 | 0.05 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.44 | 0.31 | 0.05 | 0.06 |
| gc_SC_emgknee_f15 | gait | peak1 | 1.90 | 2.23 | 0.57 | 0.36 | 0.05 | 0.02 | 0.91 | 9 | 0.016 | 51 | 0.56 | 0.03 | 0.05 | 0.08 |
| gc_SC_emgknee_f15 | gait | peak2 | 2.44 | 2.59 | 0.11 | 0.40 | 0.90 | 0.09 | 0.94 | 4 | -0.024 | 51 | 0.08 | 0.03 | 0.90 | 2.12 |
| gc_PS_emgknee_f15 | gait | peak1 | 2.23 | 2.13 | 0.98 | 0.34 | 0.05 | 0.02 | 0.84 | 20 | 0.033 | 49 | 0.97 | 0.03 | 0.05 | 0.10 |
| gc_PS_emgknee_f15 | gait | peak2 | 2.02 | 1.84 | 0.29 | 0.16 | 0.60 | 0.12 | 0.85 | 12 | -0.003 | 49 | 0.19 | 0.11 | 0.60 | 2.14 |
| gc_PS_emgknee_f15 | chair rise | peak1 | 4.84 | 2.62 | 4.27 | -0.02 | 0.05 | 0.00 | 0.54 | 93 | 0.087 | 27 | 4.31 | 0.02 | 0.05 | 0.32 |
| gc_PS_emgknee_f15 | chair rise | peak2 | 4.19 | 2.47 | 3.75 | -0.06 | 0.03 | 0.00 | 0.46 | 97 | 0.084 | 26 | 3.80 | 0.02 | 0.03 | 0.15 |
| gc_DM_emgknee_f15 | gait | peak1 | 2.54 | 2.45 | 1.10 | 0.42 | 0.07 | 0.02 | 0.93 | 27 | 0.030 | 46 | 1.08 | 0.03 | 0.07 | 0.47 |
| gc_DM_emgknee_f15 | gait | peak2 | 2.60 | 2.49 | 0.20 | 0.24 | 1.25 | 0.05 | 0.87 | 10 | -0.025 | 48 | 0.08 | 0.13 | 1.25 | 1.42 |
| gc_DM_emgknee_f15 | chair rise | peak1 | 4.36 | 2.62 | 3.90 | -0.07 | 0.05 | 0.00 | 0.46 | 97 | 0.079 | 26 | 3.96 | 0.02 | 0.05 | 0.61 |
| gc_DM_emgknee_f15 | chair rise | peak2 | 3.91 | 2.69 | 3.25 | 0.11 | 0.04 | 0.00 | 0.51 | 82 | 0.070 | 29 | 3.25 | 0.02 | 0.04 | 0.71 |

