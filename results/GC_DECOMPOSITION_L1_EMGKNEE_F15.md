# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-12-06 17:31 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_L1_emgknee_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.009 BW.
- **SC** (`gc_SC_L1_emgknee_f15`): 5 trials; max |comparison-file peak - JRA compression| 0.008 BW.
- **DM** (`gc_DM_L1_emgknee_f15`): 9 trials; max |comparison-file peak - JRA compression| 0.035 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_L1_emgknee_f15 | gait | peak1 | 2.04 | 2.13 | 0.86 | 0.20 | 0.16 | 0.05 | 0.78 | 15 | 0.034 | 50 | 0.76 | 0.14 | 0.16 | 0.09 |
| gc_JW_L1_emgknee_f15 | gait | peak2 | 3.41 | 2.41 | 0.15 | 0.31 | 1.84 | 0.19 | 0.92 | 1 | -0.039 | 50 | 0.10 | 0.06 | 1.84 | 0.90 |
| gc_JW_L1_emgknee_f15 | chair rise | peak1 | 4.69 | 2.06 | 4.39 | -0.15 | 0.06 | 0.00 | 0.39 | 104 | 0.101 | 25 | 4.06 | 0.44 | 0.06 | 0.07 |
| gc_JW_L1_emgknee_f15 | chair rise | peak2 | 5.10 | 2.16 | 4.65 | -0.02 | 0.05 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.42 | 0.29 | 0.05 | 0.06 |
| gc_SC_L1_emgknee_f15 | gait | peak1 | 1.90 | 2.23 | 0.57 | 0.36 | 0.05 | 0.02 | 0.91 | 9 | 0.016 | 51 | 0.56 | 0.03 | 0.05 | 0.08 |
| gc_SC_L1_emgknee_f15 | gait | peak2 | 2.42 | 2.59 | 0.11 | 0.39 | 0.89 | 0.09 | 0.94 | 4 | -0.024 | 51 | 0.08 | 0.03 | 0.89 | 2.13 |
| gc_DM_L1_emgknee_f15 | gait | peak1 | 2.53 | 2.45 | 1.09 | 0.42 | 0.07 | 0.03 | 0.93 | 27 | 0.030 | 45 | 1.07 | 0.03 | 0.07 | 0.47 |
| gc_DM_L1_emgknee_f15 | gait | peak2 | 2.42 | 2.49 | 0.15 | 0.21 | 1.14 | 0.05 | 0.87 | 11 | -0.025 | 48 | 0.08 | 0.08 | 1.15 | 1.53 |
| gc_DM_L1_emgknee_f15 | chair rise | peak1 | 4.41 | 2.62 | 3.90 | -0.05 | 0.05 | 0.03 | 0.47 | 95 | 0.078 | 26 | 3.94 | 0.02 | 0.06 | 0.67 |
| gc_DM_L1_emgknee_f15 | chair rise | peak2 | 4.42 | 2.69 | 3.84 | 0.09 | 0.04 | 0.04 | 0.45 | 88 | 0.065 | 28 | 3.85 | 0.03 | 0.04 | 0.29 |

