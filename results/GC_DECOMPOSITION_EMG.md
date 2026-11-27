# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-11-23 23:03 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_emg`): 7 trials; max |comparison-file peak - JRA compression| 0.012 BW.
- **SC** (`gc_SC_emg`): 5 trials; max |comparison-file peak - JRA compression| 0.023 BW.
- **PS** (`gc_PS_emg`): 7 trials; max |comparison-file peak - JRA compression| 0.011 BW.
- **DM** (`gc_DM_emg`): 9 trials; max |comparison-file peak - JRA compression| 0.016 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_emg | gait | peak1 | 1.92 | 2.13 | 0.89 | 0.19 | 0.04 | 0.03 | 0.77 | 16 | 0.039 | 50 | 0.87 | 0.06 | 0.04 | 0.06 |
| gc_JW_emg | gait | peak2 | 3.31 | 2.41 | 0.10 | 0.36 | 1.70 | 0.22 | 0.93 | 2 | -0.039 | 51 | 0.07 | 0.04 | 1.71 | 1.15 |
| gc_JW_emg | chair rise | peak1 | 4.56 | 2.06 | 4.22 | -0.09 | 0.04 | 0.00 | 0.39 | 104 | 0.102 | 25 | 4.17 | 0.14 | 0.04 | 0.05 |
| gc_JW_emg | chair rise | peak2 | 5.05 | 2.16 | 4.62 | -0.02 | 0.03 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.57 | 0.10 | 0.03 | 0.04 |
| gc_SC_emg | gait | peak1 | 1.70 | 2.23 | 0.51 | 0.19 | 0.04 | 0.03 | 0.94 | 10 | 0.019 | 51 | 0.52 | 0.02 | 0.04 | 0.06 |
| gc_SC_emg | gait | peak2 | 2.45 | 2.59 | 0.10 | 0.63 | 0.44 | 0.31 | 0.99 | 6 | -0.019 | 51 | 0.06 | 0.04 | 0.44 | 3.09 |
| gc_PS_emg | gait | peak1 | 2.11 | 2.13 | 0.95 | 0.21 | 0.04 | 0.04 | 0.88 | 20 | 0.038 | 49 | 0.92 | 0.05 | 0.04 | 0.19 |
| gc_PS_emg | gait | peak2 | 2.00 | 1.84 | 0.24 | 0.17 | 0.51 | 0.22 | 0.87 | 12 | -0.003 | 49 | 0.19 | 0.05 | 0.51 | 2.55 |
| gc_PS_emg | chair rise | peak1 | 4.80 | 2.62 | 4.26 | -0.03 | 0.03 | 0.00 | 0.54 | 93 | 0.087 | 27 | 4.30 | 0.01 | 0.03 | 0.33 |
| gc_PS_emg | chair rise | peak2 | 4.73 | 2.47 | 4.27 | -0.09 | 0.02 | 0.07 | 0.46 | 97 | 0.084 | 26 | 4.34 | 0.02 | 0.02 | 0.16 |
| gc_DM_emg | gait | peak1 | 2.39 | 2.45 | 1.04 | 0.35 | 0.04 | 0.02 | 0.93 | 27 | 0.031 | 46 | 1.03 | 0.02 | 0.04 | 0.53 |
| gc_DM_emg | gait | peak2 | 2.45 | 2.49 | 0.13 | 0.27 | 1.06 | 0.13 | 0.87 | 10 | -0.024 | 49 | 0.05 | 0.08 | 1.06 | 1.58 |
| gc_DM_emg | chair rise | peak1 | 4.63 | 2.62 | 4.21 | -0.08 | 0.04 | 0.00 | 0.46 | 97 | 0.079 | 26 | 4.28 | 0.02 | 0.04 | 0.63 |
| gc_DM_emg | chair rise | peak2 | 4.23 | 2.69 | 3.59 | 0.11 | 0.03 | 0.00 | 0.50 | 84 | 0.071 | 28 | 3.61 | 0.02 | 0.03 | 0.58 |

