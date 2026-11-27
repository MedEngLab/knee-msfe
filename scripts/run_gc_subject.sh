#!/usr/bin/env bash
# Full Grand Challenge chain for one subject, with provenance; stops at the first failure.
# Usage (from the knee-msfe folder, OpenSim environment active):
#   bash scripts/run_gc_subject.sh config/gc_jw.toml [--rra]
# Logs: <work_dir>/run_logs/. --rra adds the RRA sensitivity (10, 11) for the gait trials.
set -euo pipefail
CFG=${1:?config file}
RRA=${2:-}
WD=$(python -c "import sys; sys.path.insert(0, 'scripts'); import _common; print(_common.work_dir(_common.load_config('$CFG')))")
L="$WD/run_logs"
mkdir -p "$L"
step() { echo "[$(date +%H:%M:%S)] $*"; "$@" > "$L/$(echo "$*" | tr ' /' '__' | cut -c1-120).log" 2>&1 || { echo "FAILED: $* (log in $L)"; exit 1; }; }

# Without --rra, RRA results of an earlier run would be reported by 12/13 but are stale after this
# rerun: move them to <work_dir>/_superseded/rra_<date-time>/ (nothing is deleted).
if [ "$RRA" != "--rra" ] && compgen -G "$WD/validation/*rra_sensitivity*" > /dev/null; then
  SUP="$WD/_superseded/rra_$(date +%Y%m%d_%H%M%S)"
  mkdir -p "$SUP/validation" "$SUP/opensim"
  mv "$WD"/validation/*rra_sensitivity* "$SUP/validation/"
  compgen -G "$WD/opensim/rra_*" > /dev/null && mv "$WD"/opensim/rra_* "$SUP/opensim/"
  echo "earlier RRA results moved to $SUP (run without --rra)"
fi
step python scripts/01_gc_to_opensim.py --config "$CFG"
# trials come from the config only; files of trials no longer listed there (e.g. from an earlier
# conversion) are ignored
TRIALS=$(python -c "import sys; sys.path.insert(0, 'scripts'); import _common; print(' '.join(_common.load_config('$CFG')['data']['trials']))")
first=1
for t in $TRIALS; do
  if [ $first = 1 ]; then step python scripts/02_run_opensim.py --config "$CFG" --trial "$t"; first=0
  else step python scripts/02_run_opensim.py --config "$CFG" --trial "$t" --steps ik,id,so,jra; fi
  step python scripts/04_gc_compare_contact_force.py --config "$CFG" --trial "$t"
done
for p in ngait chairrise; do
  echo "$TRIALS" | tr ' ' '\n' | grep -qi "$p" && step python scripts/07_gc_validation_summary.py --config "$CFG" --pattern "$p"
done
step python scripts/08_gc_solution_checks.py --config "$CFG"
if [ "$RRA" = "--rra" ]; then
  for t in $(echo "$TRIALS" | tr ' ' '\n' | grep -i ngait); do step python scripts/10_rra_sensitivity.py --config "$CFG" --trial "$t"; done
  step python scripts/11_rra_summary.py --config "$CFG"
fi
python scripts/09_provenance_status.py --config "$CFG"
step python scripts/12_results_note.py --config "$CFG"
echo "done; logs in $L"
