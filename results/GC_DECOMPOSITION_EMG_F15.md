# Grand Challenge: muscle contributions to the predicted knee contact force

Generated 2026-12-06 17:30 UTC by `scripts/18_gc_knee_force_decomposition.py`. At the maximum predicted total force in the first (peak 1) and second (peak 2) half of the comparison interval; mean over trials. Contributions: axial component (tibial long axis) of each knee-crossing muscle's force on the distal segments, in BW; remainder = inter-segmental load (external loads, gravity, inertia) and constraint/reserve terms. Knee moment from inverse dynamics (positive = extension), per N body weight; vasti moment arm from the model at that pose. Forces in BW.

- **JW** (`gc_JW_emg_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.021 BW.
- **SC** (`gc_SC_emg_f15`): 5 trials; max |comparison-file peak - JRA compression| 0.006 BW.
- **PS** (`gc_PS_emg_f15`): 7 trials; max |comparison-file peak - JRA compression| 0.038 BW.
- **DM** (`gc_DM_emg_f15`): 9 trials; max |comparison-file peak - JRA compression| 0.010 BW.

| run | task | peak | predicted | measured | quadriceps | hamstrings | gastrocnemius | other | remainder | knee flexion (deg) | knee moment (N m/N) | vasti moment arm (mm) | vasti force | rectus femoris force | gastrocnemius force | soleus force |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gc_JW_emg_f15 | gait | peak1 | 2.00 | 2.13 | 0.92 | 0.21 | 0.06 | 0.03 | 0.77 | 16 | 0.039 | 50 | 0.87 | 0.09 | 0.06 | 0.09 |
| gc_JW_emg_f15 | gait | peak2 | 3.44 | 2.41 | 0.15 | 0.33 | 1.83 | 0.20 | 0.93 | 1 | -0.039 | 51 | 0.10 | 0.06 | 1.84 | 0.98 |
| gc_JW_emg_f15 | chair rise | peak1 | 4.62 | 2.06 | 4.30 | -0.13 | 0.06 | 0.00 | 0.39 | 104 | 0.102 | 25 | 4.17 | 0.21 | 0.06 | 0.07 |
| gc_JW_emg_f15 | chair rise | peak2 | 5.11 | 2.16 | 4.66 | -0.02 | 0.05 | 0.00 | 0.41 | 94 | 0.121 | 27 | 4.56 | 0.16 | 0.05 | 0.06 |
| gc_SC_emg_f15 | gait | peak1 | 1.82 | 2.23 | 0.55 | 0.27 | 0.05 | 0.02 | 0.93 | 9 | 0.018 | 51 | 0.55 | 0.03 | 0.05 | 0.08 |
| gc_SC_emg_f15 | gait | peak2 | 2.52 | 2.59 | 0.11 | 0.42 | 0.89 | 0.15 | 0.95 | 4 | -0.024 | 51 | 0.08 | 0.03 | 0.89 | 2.19 |
| gc_PS_emg_f15 | gait | peak1 | 2.19 | 2.13 | 0.98 | 0.28 | 0.06 | 0.03 | 0.86 | 20 | 0.036 | 49 | 0.95 | 0.04 | 0.06 | 0.12 |
| gc_PS_emg_f15 | gait | peak2 | 2.11 | 1.84 | 0.28 | 0.17 | 0.61 | 0.21 | 0.85 | 12 | -0.003 | 49 | 0.18 | 0.11 | 0.61 | 2.13 |
| gc_PS_emg_f15 | chair rise | peak1 | 4.89 | 2.62 | 4.34 | 0.01 | 0.05 | 0.00 | 0.52 | 91 | 0.085 | 27 | 4.37 | 0.02 | 0.05 | 0.51 |
| gc_PS_emg_f15 | chair rise | peak2 | 4.32 | 2.47 | 3.90 | -0.08 | 0.03 | 0.00 | 0.46 | 97 | 0.084 | 26 | 3.95 | 0.02 | 0.03 | 0.15 |
| gc_DM_emg_f15 | gait | peak1 | 2.53 | 2.45 | 1.09 | 0.41 | 0.07 | 0.02 | 0.93 | 27 | 0.031 | 46 | 1.08 | 0.03 | 0.07 | 0.50 |
| gc_DM_emg_f15 | gait | peak2 | 2.63 | 2.49 | 0.17 | 0.23 | 1.23 | 0.13 | 0.87 | 10 | -0.025 | 48 | 0.07 | 0.10 | 1.23 | 1.44 |
| gc_DM_emg_f15 | chair rise | peak1 | 4.45 | 2.62 | 3.98 | -0.06 | 0.05 | 0.00 | 0.47 | 96 | 0.079 | 26 | 4.03 | 0.02 | 0.05 | 0.69 |
| gc_DM_emg_f15 | chair rise | peak2 | 3.98 | 2.69 | 3.32 | 0.11 | 0.04 | 0.00 | 0.51 | 83 | 0.071 | 28 | 3.32 | 0.02 | 0.04 | 0.67 |

