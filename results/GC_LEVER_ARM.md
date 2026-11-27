# Grand Challenge: knee-extensor lever arm, model vs measured

Generated 2026-11-23 23:03 UTC by `scripts/19_gc_lever_arm.py`. Effective lever arm = extension moment / axial contact force carried by the extensors. Model: vasti moment arm / axial factor (patellar-tendon direction vs tibial axis), scaled model, hip flexion 80 deg. Measured (dynamometer): extension torque / implant axial force during extension efforts (lower bound if hamstrings co-contract). Acceptance rules: sync_r 0.8, coupling_r 0.5, max_offset_frac 0.3, effort_frac 0.5.

## Model curve

| subject | 20 deg | 40 deg | 60 deg | 90 deg | 110 deg |
|---|---|---|---|---|---|
| JW | 51.8 mm | 43.1 mm | 35.4 mm | 27.8 mm | 23.9 mm |
| SC | 52.2 mm | 43.7 mm | 36.1 mm | 28.4 mm | 24.4 mm |
| PS | 49.6 mm | 41.9 mm | 34.9 mm | 27.7 mm | 23.8 mm |
| DM | 49.0 mm | 41.4 mm | 34.5 mm | 27.4 mm | 23.6 mm |

## Dynamometer trials

| subject | trial | lag (s) | sync r | max ext. torque (N m) | rest offset (N) | coupling r | accepted | reasons |
|---|---|---|---|---|---|---|---|---|
| JW | JW_isokin60 | 3.50 | 0.97 | 37 | nan | 0.22 | False | force-torque coupling r 0.22 < 0.5; rest offset not measurable (no rest period): implant baseline unverified |
| JW | JW_isokin90 | -2.93 | 0.93 | 32 | nan | 0.35 | False | force-torque coupling r 0.35 < 0.5; rest offset not measurable (no rest period): implant baseline unverified |
| JW | JW_isomet90 | -0.01 | 0.96 | 96 | 105 | 0.53 | True |  |
| SC | SC_isokin60 | 0.01 | 0.99 | 54 | 305 | 0.68 | True |  |
| SC | SC_isokin90 | 0.00 | 0.98 | 41 | 275 | 0.34 | False | force-torque coupling r 0.34 < 0.5; rest offset 275 N > 30% of effort force |
| SC | SC_isomet90_4 | -0.07 | 0.98 | 157 | 104 | 0.85 | True |  |
| DM | DM_isokin60 | -0.02 | 0.95 | 27 | nan | 0.74 | False | rest offset not measurable (no rest period): implant baseline unverified |
| DM | DM_isokin90 | -5.00 | 0.99 | 15 | nan | 0.00 | False | force-torque coupling r 0.00 < 0.5; rest offset not measurable (no rest period): implant baseline unverified |
| DM | DM_isomet90 | 0.08 | 0.96 | 72 | 403 | -0.15 | False | force-torque coupling r -0.15 < 0.5; rest offset 403 N > 30% of effort force |
| DM | DM_isomet90_2 | -0.56 | 0.97 | 87 | 560 | -0.29 | False | force-torque coupling r -0.29 < 0.5; rest offset 560 N > 30% of effort force |

## Dynamometer trials: lever arm by knee angle (extension efforts)

| subject | trial | accepted | knee (deg) | samples | torque (N m) | axial force (N) | implied (mm) | implied, offset-corrected (mm) | model (mm) |
|---|---|---|---|---|---|---|---|---|---|
| JW | JW_isokin60 | False | 47 | 42 | 22 | 1071 | 20 | 20 | 41 |
| JW | JW_isokin60 | False | 55 | 60 | 30 | 996 | 28 | 28 | 38 |
| JW | JW_isokin60 | False | 65 | 60 | 35 | 943 | 37 | 37 | 33 |
| JW | JW_isokin60 | False | 75 | 61 | 35 | 964 | 36 | 36 | 31 |
| JW | JW_isokin60 | False | 85 | 60 | 33 | 986 | 34 | 34 | 29 |
| JW | JW_isokin60 | False | 95 | 61 | 25 | 983 | 25 | 25 | 27 |
| JW | JW_isokin90 | False | 57 | 21 | 21 | 843 | 26 | 26 | 37 |
| JW | JW_isokin90 | False | 65 | 41 | 24 | 811 | 35 | 35 | 33 |
| JW | JW_isokin90 | False | 75 | 39 | 27 | 813 | 35 | 35 | 31 |
| JW | JW_isokin90 | False | 85 | 42 | 28 | 873 | 33 | 33 | 29 |
| JW | JW_isokin90 | False | 95 | 38 | 24 | 935 | 27 | 27 | 27 |
| JW | JW_isomet90 | True | 89 | 431 | 72 | 1193 | 63 | 68 | 28 |
| SC | SC_isokin60 | True | 18 | 24 | 33 | 1187 | 26 | 35 | 53 |
| SC | SC_isokin60 | True | 25 | 61 | 35 | 969 | 34 | 50 | 50 |
| SC | SC_isokin60 | True | 35 | 60 | 39 | 898 | 43 | 65 | 45 |
| SC | SC_isokin60 | True | 45 | 59 | 47 | 1045 | 44 | 64 | 42 |
| SC | SC_isokin60 | True | 55 | 61 | 52 | 1186 | 42 | 57 | 38 |
| SC | SC_isokin60 | True | 64 | 49 | 47 | 1064 | 45 | 62 | 34 |
| SC | SC_isokin60 | True | 75 | 41 | 40 | 1053 | 38 | 53 | 32 |
| SC | SC_isokin90 | False | 15 | 50 | 30 | 1141 | 26 | 34 | 54 |
| SC | SC_isokin90 | False | 35 | 27 | 31 | 1077 | 28 | 37 | 46 |
| SC | SC_isokin90 | False | 46 | 37 | 28 | 823 | 42 | 64 | 42 |
| SC | SC_isokin90 | False | 55 | 41 | 30 | 655 | 48 | 88 | 38 |
| SC | SC_isokin90 | False | 65 | 41 | 29 | 720 | 44 | 71 | 34 |
| SC | SC_isokin90 | False | 75 | 29 | 29 | 657 | 44 | 78 | 32 |
| SC | SC_isomet90_4 | True | 90 | 457 | 137 | 2894 | 48 | 50 | 28 |
| SC | SC_isomet90_4 | True | 90 | 84 | 138 | 2940 | 48 | 50 | 28 |
| DM | DM_isokin60 | False | 46 | 44 | 21 | 1309 | 17 | 17 | 40 |
| DM | DM_isokin60 | False | 55 | 81 | 25 | 1212 | 21 | 21 | 36 |
| DM | DM_isokin60 | False | 65 | 80 | 22 | 1308 | 17 | 17 | 33 |
| DM | DM_isokin60 | False | 75 | 96 | 22 | 1207 | 18 | 18 | 30 |
| DM | DM_isokin60 | False | 85 | 95 | 20 | 1170 | 16 | 16 | 28 |
| DM | DM_isomet90 | False | 89 | 229 | 59 | 426 | 139 | 483 | 28 |
| DM | DM_isomet90_2 | False | 89 | 319 | 69 | 380 | 173 | 419 | 28 |

## Chair rise: consistency of the measured peaks (lever arm limit 50 mm)

| subject | trial | peak | knee (deg) | ID moment (N m/N) | measured (BW) | remainder (BW) | implied lever arm (mm) | model (mm) | lowest consistent contact (BW) |
|---|---|---|---|---|---|---|---|---|---|
| JW | jw_chairrise1 | peak1 | 103 | 0.102 | 2.06 | 0.39 | 61 | 25 | 2.43 |
| JW | jw_chairrise1 | peak2 | 94 | 0.121 | 2.16 | 0.41 | 69 | 27 | 2.83 |
| PS | PS_chairrise1 | peak1 | 93 | 0.087 | 2.62 | 0.54 | 42 | 27 | 2.28 |
| PS | PS_chairrise1 | peak2 | 97 | 0.084 | 2.47 | 0.46 | 42 | 26 | 2.15 |
| DM | DM_chairrise1 | peak1 | 96 | 0.079 | 2.62 | 0.47 | 37 | 26 | 2.05 |
| DM | DM_chairrise1 | peak2 | 88 | 0.065 | 2.69 | 0.45 | 29 | 28 | 1.76 |
