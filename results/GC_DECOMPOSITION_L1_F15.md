# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-12-06 17:31 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_L1_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.007 BW.
- **SC** (`gc_SC_L1_f15`): 5 trials; max |comparison-file peak - JRA compression| 0.016 BW.
- **DM** (`gc_DM_L1_f15`): 9 trials; max |comparison-file peak - JRA compression| 0.006 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_L1_f15 | gait | peak1 | 2.09 | 2.13 | 0.88 | 0.27 | 0.16 | 0.04 | 0.74 | 15 | 0.032 | 50 | 0.84 | 0.08 | 0.16 | 0.09 |
| gc_JW_L1_f15 | gait | peak2 | 3.40 | 2.41 | 0.15 | 0.31 | 1.83 | 0.19 | 0.92 | 1 | -0.039 | 50 | 0.09 | 0.06 | 1.84 | 0.90 |
| gc_JW_L1_f15 | chair rise | peak1 | 4.61 | 2.06 | 4.29 | -0.13 | 0.06 | 0.00 | 0.39 | 103 | 0.102 | 25 | 4.19 | 0.19 | 0.06 | 0.07 |
| gc_JW_L1_f15 | chair rise | peak2 | 5.09 | 2.16 | 4.64 | -0.02 | 0.05 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.49 | 0.21 | 0.05 | 0.06 |
| gc_SC_L1_f15 | gait | peak1 | 2.03 | 2.23 | 0.33 | 0.19 | 0.58 | 0.10 | 0.82 | 7 | -0.001 | 51 | 0.18 | 0.17 | 0.58 | 0.30 |
| gc_SC_L1_f15 | gait | peak2 | 3.44 | 2.59 | 0.39 | 0.28 | 1.64 | 0.15 | 0.97 | 5 | -0.022 | 51 | 0.08 | 0.32 | 1.65 | 1.59 |
| gc_DM_L1_f15 | gait | peak1 | 2.59 | 2.45 | 1.12 | 0.45 | 0.07 | 0.02 | 0.92 | 27 | 0.029 | 45 | 1.10 | 0.03 | 0.07 | 0.44 |
| gc_DM_L1_f15 | gait | peak2 | 2.52 | 2.49 | 0.13 | 0.22 | 1.16 | 0.13 | 0.87 | 11 | -0.025 | 48 | 0.08 | 0.05 | 1.17 | 1.63 |
| gc_DM_L1_f15 | chair rise | peak1 | 4.81 | 2.62 | 4.44 | -0.16 | 0.05 | 0.01 | 0.47 | 95 | 0.078 | 26 | 4.47 | 0.02 | 0.06 | 0.67 |
| gc_DM_L1_f15 | chair rise | peak2 | 5.43 | 2.69 | 4.60 | 0.29 | 0.04 | 0.00 | 0.50 | 84 | 0.070 | 28 | 4.61 | 0.02 | 0.04 | 0.55 |

