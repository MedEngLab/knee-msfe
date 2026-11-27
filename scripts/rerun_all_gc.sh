#!/usr/bin/env bash
# Full Grand Challenge rerun: every subject configuration, then every cross-subject report.
# Use after a change that makes the conversion stale for all subjects (e.g. 2026-11-17: [data] grf_sign for
# SC and the mediolateral GRF check in kneemsfe.gc; 2026-11-19: matched 6 Hz filtering). Stops at the first failure.
# Usage (from the knee-msfe folder, OpenSim environment active):
#   bash scripts/rerun_all_gc.sh            all phases
#   bash scripts/rerun_all_gc.sh reports    reports only (after the runs)
# Log: ../../work/_rerun_logs/rerun_<date-time>.log (one line per step; per-run logs in <work_dir>/run_logs/).
set -euo pipefail
W=../../work
mkdir -p "$W/_rerun_logs"
LOG="$W/_rerun_logs/rerun_$(date +%Y%m%d_%H%M%S).log"
say() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }
run() { say "START $*"; "$@" >> "$LOG" 2>&1 || { say "FAILED $*"; exit 1; }; say "OK    $*"; }
subj() { for c in "$@"; do run bash scripts/run_gc_subject.sh "config/$c.toml" ${RRA:-}; done; }
python -c "import opensim; print('OpenSim', opensim.GetVersionAndDate())" | tee -a "$LOG"

if [ "${1:-all}" != "reports" ]; then
  # reference runs (with the RRA sensitivity, as in GC_SUMMARY) and Level 1
  RRA=--rra subj gc_jw gc_sc gc_ps gc_dm
  subj gc_jw_l1 gc_sc_l1 gc_dm_l1
  # sensitivity variants: static fit, body mass, Python SO check
  subj gc_jw_cal gc_sc_cal gc_ps_cal gc_dm_cal gc_jw_l1_cal gc_sc_l1_cal gc_dm_l1_cal gc_ps_mass75 gc_jw_pyso
  subj gc_jw_grf15 gc_sc_grf15 gc_ps_grf15 gc_dm_grf15
  # EMG-bounded SO, generic strength
  subj gc_jw_emg gc_sc_emg gc_ps_emg gc_dm_emg gc_jw_l1_emg gc_sc_l1_emg gc_dm_l1_emg
  # muscle strength x1.5, standard and EMG-bounded
  subj gc_jw_f15 gc_sc_f15 gc_ps_f15 gc_dm_f15 gc_jw_emg_f15 gc_sc_emg_f15 gc_ps_emg_f15 gc_dm_emg_f15
  # implant-blind EMG-bound selection; needs the gc_<id>_f15 runs above (reference activations)
  subj gc_jw_emgknee_f15 gc_sc_emgknee_f15 gc_ps_emgknee_f15 gc_dm_emgknee_f15 gc_jw_emgrule_f15 gc_sc_emgrule_f15 gc_ps_emgrule_f15 gc_dm_emgrule_f15
  subj gc_jw_l1_f15 gc_sc_l1_f15 gc_dm_l1_f15 gc_jw_l1_emg_f15 gc_sc_l1_emg_f15 gc_dm_l1_emg_f15
  subj gc_jw_l1_emgknee_f15 gc_sc_l1_emgknee_f15 gc_dm_l1_emgknee_f15 gc_jw_emgknee gc_sc_emgknee gc_ps_emgknee gc_dm_emgknee
fi

A="gc_jw gc_sc gc_ps gc_dm"; L="gc_jw gc_sc gc_dm"
cfgs() { local sfx=$1; shift; for s in "$@"; do printf "config/%s%s.toml " "$s" "$sfx"; done; }
run python scripts/13_gc_cross_subject.py --configs $(cfgs "" $A) --out $W/GC_SUMMARY.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _l1 $L) --out $W/GC_SUMMARY_L1.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _emg $A) --out $W/GC_SUMMARY_EMG.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _l1_emg $L) --out $W/GC_SUMMARY_L1_EMG.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _f15 $A) --out $W/GC_SUMMARY_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _emg_f15 $A) --out $W/GC_SUMMARY_EMG_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _emgknee_f15 $A) --out $W/GC_SUMMARY_EMGKNEE_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _emgrule_f15 $A) --out $W/GC_SUMMARY_EMGRULE_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _l1_f15 $L) --out $W/GC_SUMMARY_L1_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _l1_emg_f15 $L) --out $W/GC_SUMMARY_L1_EMG_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _l1_emgknee_f15 $L) --out $W/GC_SUMMARY_L1_EMGKNEE_F15.md
run python scripts/13_gc_cross_subject.py --configs $(cfgs _emgknee $A) --out $W/GC_SUMMARY_EMGKNEE.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _cal $A) --out $W/GC_CALIBRATION_SENSITIVITY.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _l1_cal $L) --out $W/GC_CALIBRATION_SENSITIVITY_L1.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _grf15 $A) --title "ground reaction force filtering (15 Hz vs matched 6 Hz)" --out $W/GC_FILTER_SENSITIVITY.md
run python scripts/15_calibration_sensitivity.py --configs config/gc_ps_mass75.toml --title "body mass" --out $W/GC_MASS_SENSITIVITY.md
run python scripts/15_calibration_sensitivity.py --configs config/gc_jw_pyso.toml --title "static optimization in Python" --out $W/GC_PYSO_CHECK.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _emg $A) --title "EMG-bounded static optimization" --out $W/GC_EMG_SO_EFFECT.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _f15 $A) --title "maximum isometric force x1.5 (standard static optimization)" --out $W/GC_STRENGTH_F15.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _emg_f15 $A) --title "EMG-bounded static optimization at muscle strength x1.5" --out $W/GC_EMG_SO_EFFECT_F15.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _emgknee_f15 $A) --title "EMG-bounded static optimization, implant-blind selection (knee-crossing), strength x1.5" --out $W/GC_EMG_RULE_EFFECT_F15.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _l1_f15 $L) --title "maximum isometric force x1.5 (standard static optimization), Level 1" --out $W/GC_STRENGTH_L1_F15.md
run python scripts/15_calibration_sensitivity.py --configs $(cfgs _l1_emg_f15 $L) --title "EMG-bounded static optimization at muscle strength x1.5, Level 1" --out $W/GC_EMG_SO_EFFECT_L1_F15.md
run python scripts/16_gc_body_mass.py --configs $(cfgs "" $A)
run python scripts/17_gc_emg_compare.py --configs $(cfgs "" $A)
run python scripts/17_gc_emg_compare.py --pattern chairrise --configs config/gc_jw.toml config/gc_ps.toml config/gc_dm.toml
run python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs "" $A)
run python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _emg $A) --out $W/GC_DECOMPOSITION_EMG.md
run python scripts/19_gc_lever_arm.py --configs $(cfgs "" $A)
say "all done; log $LOG"
