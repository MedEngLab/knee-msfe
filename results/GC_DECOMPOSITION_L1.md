# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-12-06 17:30 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_L1`): 7 trials; max |comparison-file peak - JRA compression| 0.041 BW.
- **SC** (`gc_SC_L1`): 5 trials; max |comparison-file peak - JRA compression| 0.031 BW.
- **DM** (`gc_DM_L1`): 9 trials; max |comparison-file peak - JRA compression| 0.006 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_L1 | gait | peak1 | 2.05 | 2.13 | 0.86 | 0.25 | 0.15 | 0.04 | 0.74 | 15 | 0.032 | 50 | 0.83 | 0.07 | 0.15 | 0.06 |
| gc_JW_L1 | gait | peak2 | 3.50 | 2.41 | 0.22 | 0.42 | 1.68 | 0.27 | 0.91 | 3 | -0.034 | 50 | 0.07 | 0.16 | 1.69 | 1.25 |
| gc_JW_L1 | chair rise | peak1 | 4.57 | 2.06 | 4.26 | -0.12 | 0.04 | 0.00 | 0.39 | 103 | 0.102 | 25 | 4.17 | 0.17 | 0.04 | 0.05 |
| gc_JW_L1 | chair rise | peak2 | 5.04 | 2.16 | 4.61 | -0.02 | 0.03 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.46 | 0.20 | 0.03 | 0.04 |
| gc_SC_L1 | gait | peak1 | 1.97 | 2.23 | 0.31 | 0.18 | 0.56 | 0.09 | 0.82 | 7 | -0.001 | 51 | 0.16 | 0.17 | 0.56 | 0.31 |
| gc_SC_L1 | gait | peak2 | 3.82 | 2.59 | 0.71 | 0.48 | 1.47 | 0.18 | 0.97 | 9 | -0.008 | 51 | 0.07 | 0.67 | 1.48 | 2.13 |
| gc_DM_L1 | gait | peak1 | 2.52 | 2.45 | 1.09 | 0.44 | 0.05 | 0.02 | 0.92 | 27 | 0.029 | 45 | 1.08 | 0.02 | 0.05 | 0.46 |
| gc_DM_L1 | gait | peak2 | 2.44 | 2.49 | 0.11 | 0.20 | 1.13 | 0.13 | 0.87 | 11 | -0.025 | 48 | 0.06 | 0.05 | 1.14 | 1.67 |
| gc_DM_L1 | chair rise | peak1 | 5.24 | 2.62 | 4.81 | -0.13 | 0.04 | 0.05 | 0.47 | 95 | 0.078 | 26 | 4.86 | 0.02 | 0.04 | 0.68 |
| gc_DM_L1 | chair rise | peak2 | 6.25 | 2.69 | 5.42 | 0.25 | 0.03 | 0.11 | 0.45 | 87 | 0.064 | 28 | 5.44 | 0.02 | 0.03 | 0.32 |

