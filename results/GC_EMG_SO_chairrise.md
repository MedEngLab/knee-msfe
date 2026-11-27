# Grand Challenge: measured EMG vs static-optimization activation, chair rise

Generated 2026-11-23 23:02 UTC by `scripts/17_gc_emg_compare.py`. Seat-unloaded window (rise, standing, sit-down), 101 points; mean over trials. EMG: band-pass 20-450 Hz, rectified, low-pass 6 Hz, divided by the channel's largest envelope over all of the subject's trials (not a maximum voluntary contraction for every muscle). SO: activation of the matching model muscle (mean over heads). Early: first 40 % of the interval; late: last 40 %. No electromechanical delay applied.

## Normalization

- **JW**: 1 chairrise trials; normalization maxima from semimem jw_wpgait_ln6, bifem jw_isometknee_flex1, vasmed jw_wpgait_ln8, vaslat jw_stepupf2, rf jw_wpgait_sn3, medgas jw_ngait_tm_ss1, latgas jw_mvccalf1, tfl jw_stairdownf1, tibant jw_mvctibant1, peronl jw_calfrise1, soleus jw_bouncy8, addmagnus jw_isometknee_flex1, gmax jw_ngait_tm_set1, gmed jw_wpgait_sn8, sartorius jw_stairdownf3.
- **PS**: 1 chairrise trials; normalization maxima from semimem PS_1legstand2, bifem PS_loadlegext1, vasmed PS_calfrise1, vaslat PS_2legsquat1, rf PS_ngait_og_ss3, medgas PS_calfrise1, latgas PS_ngait_og_ss7, tfl PS_unloadlegext1, tibant PS_2legsquat1, peronl PS_calfrise1, soleus PS_calfrise1, addmagnus PS_ngait_tmf_ss1HS, gmax PS_rightturn4, gmed PS_calfrise1, sartorius PS_ngait_og_ss9.
- **DM**: 1 chairrise trials; normalization maxima from semimem DM_ngait_og6, bifem DM_calfrise1, vasmed DM_mtpgait3, vaslat DM_chairrise1, rf DM_chairrise1, medgas DM_calfrise1, latgas DM_calfrise1, tfl DM_ngait_transition1, tibant DM_1legstand1, peronl DM_1legstand2, soleus DM_ngait_transition1, addmagnus DM_ngait_transition1, gmax DM_bouncy4, gmed DM_2legsquat1, sartorius DM_ngait_transition1.

## Comparison

| subject | EMG channel | r (time course) | EMG, early (rise) | SO, early (rise) | EMG, late (sit-down) | SO, late (sit-down) |
|---|---|---|---|---|---|---|
| DM | semimem | -0.20 | 0.10 | 0.16 | 0.06 | 0.31 |
| DM | bifem | 0.14 | 0.21 | 0.46 | 0.10 | 0.57 |
| DM | vasmed | 0.55 | 0.09 | 0.46 | 0.08 | 0.41 |
| DM | vaslat | 0.20 | 0.76 | 0.59 | 0.34 | 0.56 |
| DM | rf | -0.62 | 0.34 | 0.01 | 0.37 | 0.01 |
| DM | medgas | -0.02 | 0.05 | 0.01 | 0.03 | 0.01 |
| DM | latgas | 0.35 | 0.03 | 0.01 | 0.02 | 0.01 |
| DM | tfl | -0.24 | 0.17 | 0.01 | 0.06 | 0.01 |
| DM | tibant | -0.26 | 0.24 | 0.07 | 0.43 | 0.05 |
| DM | peronl | 0.48 | 0.08 | 0.01 | 0.14 | 0.01 |
| DM | soleus | 0.35 | 0.17 | 0.13 | 0.04 | 0.12 |
| DM | addmagnus | 0.43 | 0.05 | 0.13 | 0.03 | 0.07 |
| DM | gmax | -0.10 | 0.32 | 0.31 | 0.12 | 0.38 |
| DM | gmed | 0.14 | 0.07 | 0.07 | 0.07 | 0.08 |
| DM | sartorius | -0.39 | 0.03 | 0.01 | 0.02 | 0.01 |
| JW | semimem | 0.72 | 0.04 | 0.01 | 0.03 | 0.01 |
| JW | bifem | 0.56 | 0.19 | 0.11 | 0.16 | 0.06 |
| JW | vasmed | 0.38 | 0.04 | 0.31 | 0.04 | 0.40 |
| JW | vaslat | 0.61 | 0.47 | 0.41 | 0.43 | 0.53 |
| JW | rf | 0.44 | 0.07 | 0.07 | 0.07 | 0.10 |
| JW | medgas | 0.35 | 0.05 | 0.03 | 0.06 | 0.01 |
| JW | latgas | 0.67 | 0.10 | 0.02 | 0.05 | 0.01 |
| JW | tfl | 0.27 | 0.06 | 0.01 | 0.08 | 0.01 |
| JW | tibant | 0.60 | 0.17 | 0.02 | 0.44 | 0.13 |
| JW | peronl | 0.32 | 0.13 | 0.01 | 0.14 | 0.03 |
| JW | soleus | 0.70 | 0.21 | 0.14 | 0.09 | 0.04 |
| JW | addmagnus | -0.27 | 0.04 | 0.06 | 0.04 | 0.06 |
| JW | gmax | 0.81 | 0.07 | 0.13 | 0.05 | 0.12 |
| JW | gmed | -0.60 | 0.10 | 0.04 | 0.10 | 0.05 |
| JW | sartorius | 0.21 | 0.11 | 0.01 | 0.11 | 0.01 |
| PS | semimem | 0.04 | 0.27 | 0.12 | 0.13 | 0.08 |
| PS | bifem | 0.22 | 0.17 | 0.44 | 0.11 | 0.30 |
| PS | vasmed | 0.27 | 0.47 | 0.35 | 0.25 | 0.28 |
| PS | vaslat | -0.02 | 0.57 | 0.42 | 0.30 | 0.39 |
| PS | rf | 0.20 | 0.06 | 0.01 | 0.07 | 0.02 |
| PS | medgas | -0.17 | 0.07 | 0.02 | 0.05 | 0.01 |
| PS | latgas | 0.08 | 0.13 | 0.02 | 0.07 | 0.01 |
| PS | tfl | 0.54 | 0.12 | 0.01 | 0.09 | 0.01 |
| PS | tibant | 0.33 | 0.43 | 0.06 | 0.61 | 0.06 |
| PS | peronl | -0.19 | 0.18 | 0.01 | 0.11 | 0.01 |
| PS | soleus | 0.57 | 0.18 | 0.15 | 0.06 | 0.08 |
| PS | addmagnus | 0.38 | 0.05 | 0.23 | 0.05 | 0.14 |
| PS | gmax | -0.30 | 0.32 | 0.17 | 0.09 | 0.15 |
| PS | gmed | 0.45 | 0.60 | 0.02 | 0.54 | 0.02 |
| PS | sartorius | -0.09 | 0.22 | 0.04 | 0.12 | 0.02 |

Malformed rows skipped: DM_1legstand1_emg.csv (1).
