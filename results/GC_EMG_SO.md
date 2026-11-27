# Grand Challenge: measured EMG vs static-optimization activation, gait

Generated 2026-11-23 23:02 UTC by `scripts/17_gc_emg_compare.py`. Implanted stance, 101 points; mean over trials. EMG: band-pass 20-450 Hz, rectified, low-pass 6 Hz, divided by the channel's largest envelope over all of the subject's trials (not a maximum voluntary contraction for every muscle). SO: activation of the matching model muscle (mean over heads). Early: first 40 % of the interval; late: last 40 %. No electromechanical delay applied.

## Normalization

- **JW**: 6 ngait trials; normalization maxima from semimem jw_wpgait_ln6, bifem jw_isometknee_flex1, vasmed jw_wpgait_ln8, vaslat jw_stepupf2, rf jw_wpgait_sn3, medgas jw_ngait_tm_ss1, latgas jw_mvccalf1, tfl jw_stairdownf1, tibant jw_mvctibant1, peronl jw_calfrise1, soleus jw_bouncy8, addmagnus jw_isometknee_flex1, gmax jw_ngait_tm_set1, gmed jw_wpgait_sn8, sartorius jw_stairdownf3.
- **SC**: 5 ngait trials; normalization maxima from semimem SC_mvccalf1, bifem SC_mvccalf2, vasmed SC_2legsquat1, vaslat SC_bouncy_og7, rf SC_loadlegext1, medgas SC_trunksway4, latgas SC_mvccalf2, tfl SC_trunksway4, tibant SC_1legstand1, peronl SC_mvccalf1, soleus SC_mtpgait5, addmagnus SC_unloadlegext1, gmax SC_wpgait_l11, gmed SC_trunksway4, sartorius SC_mvctibant1.
- **PS**: 6 ngait trials; normalization maxima from semimem PS_1legstand2, bifem PS_loadlegext1, vasmed PS_calfrise1, vaslat PS_2legsquat1, rf PS_ngait_og_ss3, medgas PS_calfrise1, latgas PS_ngait_og_ss7, tfl PS_unloadlegext1, tibant PS_2legsquat1, peronl PS_calfrise1, soleus PS_calfrise1, addmagnus PS_ngait_tmf_ss1HS, gmax PS_rightturn4, gmed PS_calfrise1, sartorius PS_ngait_og_ss9.
- **DM**: 8 ngait trials; normalization maxima from semimem DM_ngait_og6, bifem DM_calfrise1, vasmed DM_mtpgait3, vaslat DM_chairrise1, rf DM_chairrise1, medgas DM_calfrise1, latgas DM_calfrise1, tfl DM_ngait_transition1, tibant DM_1legstand1, peronl DM_1legstand2, soleus DM_ngait_transition1, addmagnus DM_ngait_transition1, gmax DM_bouncy4, gmed DM_2legsquat1, sartorius DM_ngait_transition1.

## Comparison

| subject | EMG channel | r (time course) | EMG, early stance | SO, early stance | EMG, late stance | SO, late stance |
|---|---|---|---|---|---|---|
| DM | semimem | 0.70 | 0.15 | 0.21 | 0.04 | 0.01 |
| DM | bifem | 0.46 | 0.21 | 0.20 | 0.02 | 0.01 |
| DM | vasmed | 0.22 | 0.23 | 0.07 | 0.21 | 0.01 |
| DM | vaslat | 0.61 | 0.40 | 0.10 | 0.03 | 0.01 |
| DM | rf | -0.57 | 0.20 | 0.01 | 0.09 | 0.07 |
| DM | medgas | 0.06 | 0.19 | 0.02 | 0.17 | 0.33 |
| DM | latgas | 0.57 | 0.09 | 0.01 | 0.21 | 0.15 |
| DM | tfl | -0.65 | 0.20 | 0.07 | 0.04 | 0.23 |
| DM | tibant | 0.28 | 0.24 | 0.09 | 0.13 | 0.02 |
| DM | peronl | -0.48 | 0.33 | 0.04 | 0.27 | 0.06 |
| DM | soleus | 0.21 | 0.28 | 0.08 | 0.28 | 0.29 |
| DM | addmagnus | 0.17 | 0.19 | 0.02 | 0.03 | 0.01 |
| DM | gmax | 0.72 | 0.46 | 0.24 | 0.12 | 0.03 |
| DM | gmed | 0.21 | 0.10 | 0.38 | 0.08 | 0.34 |
| DM | sartorius | -0.83 | 0.03 | 0.03 | 0.01 | 0.13 |
| JW | semimem | 0.48 | 0.05 | 0.14 | 0.06 | 0.01 |
| JW | bifem | 0.79 | 0.28 | 0.13 | 0.04 | 0.01 |
| JW | vasmed | -0.15 | 0.18 | 0.06 | 0.23 | 0.01 |
| JW | vaslat | 0.53 | 0.42 | 0.09 | 0.04 | 0.01 |
| JW | rf | -0.24 | 0.10 | 0.06 | 0.03 | 0.11 |
| JW | medgas | 0.74 | 0.10 | 0.02 | 0.39 | 0.47 |
| JW | latgas | 0.85 | 0.14 | 0.01 | 0.41 | 0.21 |
| JW | tfl | -0.27 | 0.32 | 0.10 | 0.31 | 0.40 |
| JW | tibant | 0.57 | 0.31 | 0.27 | 0.10 | 0.03 |
| JW | peronl | -0.20 | 0.33 | 0.14 | 0.36 | 0.09 |
| JW | soleus | 0.06 | 0.21 | 0.01 | 0.39 | 0.28 |
| JW | addmagnus | 0.24 | 0.11 | 0.02 | 0.11 | 0.01 |
| JW | gmax | 0.46 | 0.05 | 0.10 | 0.03 | 0.01 |
| JW | gmed | 0.48 | 0.06 | 0.28 | 0.08 | 0.35 |
| JW | sartorius | -0.12 | 0.23 | 0.03 | 0.21 | 0.19 |
| PS | semimem | 0.45 | 0.16 | 0.14 | 0.15 | 0.01 |
| PS | bifem | 0.87 | 0.21 | 0.13 | 0.04 | 0.01 |
| PS | vasmed | 0.64 | 0.33 | 0.07 | 0.06 | 0.01 |
| PS | vaslat | 0.67 | 0.52 | 0.10 | 0.14 | 0.01 |
| PS | rf | -0.71 | 0.44 | 0.07 | 0.05 | 0.31 |
| PS | medgas | 0.08 | 0.16 | 0.02 | 0.15 | 0.44 |
| PS | latgas | 0.64 | 0.14 | 0.02 | 0.27 | 0.20 |
| PS | tfl | -0.56 | 0.21 | 0.14 | 0.14 | 0.31 |
| PS | tibant | 0.61 | 0.33 | 0.16 | 0.14 | 0.01 |
| PS | peronl | -0.32 | 0.18 | 0.05 | 0.22 | 0.11 |
| PS | soleus | 0.15 | 0.17 | 0.05 | 0.26 | 0.42 |
| PS | addmagnus | -0.12 | 0.17 | 0.02 | 0.18 | 0.01 |
| PS | gmax | 0.70 | 0.42 | 0.18 | 0.15 | 0.03 |
| PS | gmed | 0.14 | 0.70 | 0.36 | 0.71 | 0.44 |
| PS | sartorius | -0.15 | 0.24 | 0.04 | 0.27 | 0.20 |
| SC | semimem | 0.82 | 0.14 | 0.19 | 0.06 | 0.01 |
| SC | bifem | 0.86 | 0.12 | 0.15 | 0.07 | 0.01 |
| SC | vasmed | -0.35 | 0.01 | 0.04 | 0.01 | 0.01 |
| SC | vaslat | 0.25 | 0.12 | 0.05 | 0.05 | 0.01 |
| SC | rf | -0.35 | 0.09 | 0.04 | 0.04 | 0.21 |
| SC | medgas | 0.29 | 0.06 | 0.02 | 0.08 | 0.48 |
| SC | latgas | 0.61 | 0.08 | 0.02 | 0.21 | 0.22 |
| SC | tfl | -0.64 | 0.33 | 0.13 | 0.18 | 0.29 |
| SC | tibant | 0.56 | 0.21 | 0.23 | 0.08 | 0.02 |
| SC | peronl | -0.30 | 0.35 | 0.10 | 0.28 | 0.04 |
| SC | soleus | -0.10 | 0.18 | 0.02 | 0.29 | 0.43 |
| SC | addmagnus | 0.00 | 0.18 | 0.03 | 0.07 | 0.01 |
| SC | gmax | -0.03 | 0.14 | 0.09 | 0.18 | 0.01 |
| SC | gmed | -0.05 | 0.14 | 0.27 | 0.13 | 0.32 |
| SC | sartorius | -0.49 | 0.12 | 0.02 | 0.05 | 0.17 |

Malformed rows skipped: DM_1legstand1_emg.csv (1).
