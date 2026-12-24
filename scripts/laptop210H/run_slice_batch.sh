#!/usr/bin/env bash
# Short-slice EEVDF sweep with one discarded warm-up and REPS repeats.
# usage: REPS=10 run_slice_batch.sh <label-token> <slice_us> <hogs> [hogs...]
set -euo pipefail
label=$1
slice_us=$2
shift 2
levels=("$@")
reps=${REPS:-10}
start=${START_REP:-1}

if [ "$start" -eq 1 ]; then
  ~/p20/scripts/run_slice.sh "laptop_${label}_sweep_warmup" "$slice_us" 12 0 >/dev/null
fi
for rep in $(seq "$start" "$reps"); do
  for hogs in "${levels[@]}"; do
    ~/p20/scripts/run_slice.sh "laptop_${label}_sweep_h${hogs}_r${rep}" "$slice_us" "$hogs" "$rep"
  done
done
python3 ~/p20/scripts/parse_sweep.py
