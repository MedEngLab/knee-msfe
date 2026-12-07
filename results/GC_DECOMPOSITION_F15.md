# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-12-06 17:29 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.011 BW.
- **SC** (`gc_SC_f15`): 5 trials; max |comparison-file peak - JRA compression| 0.017 BW.
- **PS** (`gc_PS_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.020 BW.
- **DM** (`gc_DM_f15`): 9 trials; max |comparison-file peak - JRA compression| 0.007 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_f15 | gait | peak1 | 2.09 | 2.13 | 0.88 | 0.27 | 0.16 | 0.04 | 0.74 | 15 | 0.033 | 50 | 0.84 | 0.08 | 0.16 | 0.09 |
| gc_JW_f15 | gait | peak2 | 3.50 | 2.41 | 0.17 | 0.32 | 1.90 | 0.19 | 0.92 | 1 | -0.039 | 51 | 0.09 | 0.09 | 1.90 | 0.80 |
| gc_JW_f15 | chair rise | peak1 | 4.63 | 2.06 | 4.30 | -0.13 | 0.06 | 0.00 | 0.39 | 103 | 0.102 | 25 | 4.20 | 0.19 | 0.06 | 0.07 |
| gc_JW_f15 | chair rise | peak2 | 5.11 | 2.16 | 4.67 | -0.02 | 0.05 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.50 | 0.22 | 0.05 | 0.06 |
| gc_SC_f15 | gait | peak1 | 2.01 | 2.23 | 0.38 | 0.24 | 0.47 | 0.08 | 0.84 | 7 | 0.002 | 51 | 0.28 | 0.11 | 0.47 | 0.26 |
| gc_SC_f15 | gait | peak2 | 3.41 | 2.59 | 0.38 | 0.28 | 1.62 | 0.15 | 0.98 | 5 | -0.022 | 51 | 0.09 | 0.31 | 1.63 | 1.65 |
| gc_PS_f15 | gait | peak1 | 2.48 | 2.13 | 0.69 | 0.18 | 0.68 | 0.15 | 0.79 | 13 | 0.016 | 49 | 0.30 | 0.41 | 0.68 | 0.22 |
| gc_PS_f15 | gait | peak2 | 3.76 | 1.84 | 0.83 | 0.28 | 1.59 | 0.18 | 0.88 | 13 | 0.000 | 49 | 0.09 | 0.76 | 1.60 | 1.55 |
| gc_PS_f15 | chair rise | peak1 | 5.05 | 2.62 | 4.53 | -0.07 | 0.05 | 0.00 | 0.54 | 93 | 0.087 | 27 | 4.58 | 0.02 | 0.05 | 0.32 |
| gc_PS_f15 | chair rise | peak2 | 4.62 | 2.47 | 4.28 | -0.16 | 0.03 | 0.00 | 0.46 | 97 | 0.084 | 26 | 4.34 | 0.02 | 0.03 | 0.15 |
| gc_DM_f15 | gait | peak1 | 2.60 | 2.45 | 1.12 | 0.46 | 0.07 | 0.02 | 0.92 | 26 | 0.030 | 46 | 1.11 | 0.03 | 0.07 | 0.43 |
| gc_DM_f15 | gait | peak2 | 2.70 | 2.49 | 0.18 | 0.24 | 1.28 | 0.14 | 0.87 | 10 | -0.026 | 48 | 0.08 | 0.10 | 1.28 | 1.55 |
| gc_DM_f15 | chair rise | peak1 | 5.09 | 2.62 | 4.73 | -0.16 | 0.05 | 0.00 | 0.47 | 96 | 0.079 | 26 | 4.79 | 0.02 | 0.05 | 0.69 |
| gc_DM_f15 | chair rise | peak2 | 5.41 | 2.69 | 4.62 | 0.25 | 0.04 | 0.00 | 0.49 | 85 | 0.070 | 28 | 4.65 | 0.02 | 0.04 | 0.53 |

