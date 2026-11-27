# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-11-23 23:03 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW`): 7 trials; max |comparison-file peak - JRA compression| 0.038 BW.
- **SC** (`gc_SC`): 5 trials; max |comparison-file peak - JRA compression| 0.038 BW.
- **PS** (`gc_PS`): 7 trials; max |comparison-file peak - JRA compression| 0.024 BW.
- **DM** (`gc_DM`): 9 trials; max |comparison-file peak - JRA compression| 0.007 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW | gait | peak1 | 2.04 | 2.13 | 0.86 | 0.26 | 0.15 | 0.04 | 0.74 | 15 | 0.032 | 50 | 0.82 | 0.07 | 0.15 | 0.06 |
| gc_JW | gait | peak2 | 3.51 | 2.41 | 0.22 | 0.40 | 1.76 | 0.23 | 0.91 | 2 | -0.035 | 51 | 0.07 | 0.17 | 1.76 | 1.05 |
| gc_JW | chair rise | peak1 | 4.58 | 2.06 | 4.27 | -0.12 | 0.04 | 0.00 | 0.39 | 103 | 0.102 | 25 | 4.18 | 0.18 | 0.04 | 0.05 |
| gc_JW | chair rise | peak2 | 5.07 | 2.16 | 4.64 | -0.02 | 0.03 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.48 | 0.21 | 0.03 | 0.04 |
| gc_SC | gait | peak1 | 1.95 | 2.23 | 0.36 | 0.22 | 0.45 | 0.07 | 0.84 | 7 | 0.002 | 51 | 0.26 | 0.11 | 0.45 | 0.26 |
| gc_SC | gait | peak2 | 3.81 | 2.59 | 0.70 | 0.48 | 1.48 | 0.18 | 0.97 | 9 | -0.008 | 51 | 0.07 | 0.66 | 1.48 | 2.12 |
| gc_PS | gait | peak1 | 2.42 | 2.13 | 0.67 | 0.16 | 0.66 | 0.14 | 0.79 | 13 | 0.016 | 49 | 0.28 | 0.40 | 0.66 | 0.24 |
| gc_PS | gait | peak2 | 3.69 | 1.84 | 0.80 | 0.27 | 1.57 | 0.18 | 0.88 | 13 | -0.000 | 49 | 0.06 | 0.76 | 1.58 | 1.60 |
| gc_PS | chair rise | peak1 | 4.88 | 2.62 | 4.37 | -0.06 | 0.03 | 0.00 | 0.54 | 93 | 0.087 | 27 | 4.42 | 0.01 | 0.03 | 0.33 |
| gc_PS | chair rise | peak2 | 4.63 | 2.47 | 4.30 | -0.16 | 0.02 | 0.00 | 0.46 | 97 | 0.084 | 26 | 4.37 | 0.01 | 0.02 | 0.16 |
| gc_DM | gait | peak1 | 2.54 | 2.45 | 1.10 | 0.45 | 0.05 | 0.02 | 0.92 | 26 | 0.030 | 46 | 1.10 | 0.02 | 0.05 | 0.45 |
| gc_DM | gait | peak2 | 2.62 | 2.49 | 0.15 | 0.22 | 1.25 | 0.13 | 0.87 | 10 | -0.026 | 48 | 0.06 | 0.10 | 1.26 | 1.57 |
| gc_DM | chair rise | peak1 | 5.02 | 2.62 | 4.65 | -0.14 | 0.04 | 0.00 | 0.47 | 96 | 0.079 | 26 | 4.72 | 0.02 | 0.04 | 0.70 |
| gc_DM | chair rise | peak2 | 5.57 | 2.69 | 4.90 | 0.19 | 0.03 | 0.00 | 0.45 | 88 | 0.065 | 27 | 4.94 | 0.02 | 0.03 | 0.34 |

