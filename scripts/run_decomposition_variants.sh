#!/usr/bin/env bash
# Muscle contributions at the force peaks for the model variants of the short communication
# (2026-12-03, after the Journal of Biomechanics editorial decision): does equal agreement with the implant
# come with equal internal mechanics? Reads finished runs only; no simulation is repeated.
# Usage (from the knee-msfe folder, OpenSim environment active):  bash scripts/run_decomposition_variants.sh
set -euo pipefail
W=../../work
python -c "import opensim; print('OpenSim', opensim.GetVersionAndDate())"
cfgs() { local sfx=$1; shift; for s in "$@"; do printf "config/%s%s.toml " "$s" "$sfx"; done; }
A="gc_jw gc_sc gc_ps gc_dm"; L="gc_jw gc_sc gc_dm"
python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _f15 $A)            --out $W/GC_DECOMPOSITION_F15.md
python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _emgknee_f15 $A)    --out $W/GC_DECOMPOSITION_EMGKNEE_F15.md
python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _emg_f15 $A)        --out $W/GC_DECOMPOSITION_EMG_F15.md
python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _l1 $L)             --out $W/GC_DECOMPOSITION_L1.md
python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _l1_f15 $L)         --out $W/GC_DECOMPOSITION_L1_F15.md
python scripts/18_gc_knee_force_decomposition.py --configs $(cfgs _l1_emgknee_f15 $L) --out $W/GC_DECOMPOSITION_L1_EMGKNEE_F15.md
echo "done: $W/GC_DECOMPOSITION_{F15,EMGKNEE_F15,EMG_F15,L1,L1_F15,L1_EMGKNEE_F15}.md/.csv"
