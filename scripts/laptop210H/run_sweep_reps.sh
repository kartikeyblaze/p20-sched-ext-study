#!/usr/bin/env bash
# Sweep with one discarded warm-up and REPS repeats.
# usage: REPS=10 run_sweep_reps.sh <label-token> <hogs> [hogs...]
set -euo pipefail
label=$1
shift
levels=("$@")
reps=${REPS:-10}

~/p20/scripts/run_sweep.sh "laptop_${label}_sweep_warmup" 12 0 >/dev/null
for rep in $(seq 1 "$reps"); do
  for hogs in "${levels[@]}"; do
    ~/p20/scripts/run_sweep.sh "laptop_${label}_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 ~/p20/scripts/parse_sweep.py
