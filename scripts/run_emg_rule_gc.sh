#!/usr/bin/env bash
# Implant-blind EMG-bound selection runs only (2026-11-20), then every cross-subject report.
# Needs current reference runs gc_<id>, gc_<id>_f15 and gc_<id>_l1_f15 (their SO activations feed the rule).
# Usage (from the knee-msfe folder, OpenSim environment active): bash scripts/run_emg_rule_gc.sh
# Log: ../../work/_rerun_logs/emgrule_<date-time>.log
set -uo pipefail
W=../../work
mkdir -p "$W/_rerun_logs"
LOG="$W/_rerun_logs/emgrule_$(date +%Y%m%d_%H%M%S).log"
say() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }
run() { say "START $*"; "$@" >> "$LOG" 2>&1 || { say "FAILED $*"; exit 1; }; say "OK    $*"; }
python -c "import opensim; print('OpenSim', opensim.GetVersionAndDate())" | tee -a "$LOG"
for c in gc_jw_emgknee_f15 gc_sc_emgknee_f15 gc_ps_emgknee_f15 gc_dm_emgknee_f15 \
         gc_jw_l1_emgknee_f15 gc_sc_l1_emgknee_f15 gc_dm_l1_emgknee_f15 \
         gc_jw_emgknee gc_sc_emgknee gc_ps_emgknee gc_dm_emgknee \
         gc_jw_emgrule_f15 gc_sc_emgrule_f15 gc_ps_emgrule_f15 gc_dm_emgrule_f15; do
  run bash scripts/run_gc_subject.sh "config/$c.toml"
done
run bash scripts/rerun_all_gc.sh reports
say "done; log $LOG"
