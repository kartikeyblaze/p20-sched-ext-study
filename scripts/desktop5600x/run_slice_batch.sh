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
  /home/kartikey/Documents/p20/scripts_5600x/run_slice.sh "d5600x_${label}_sweep_warmup" "$slice_us" 12 0 >/dev/null
fi
for rep in $(seq "$start" "$reps"); do
  for hogs in "${levels[@]}"; do
    /home/kartikey/Documents/p20/scripts_5600x/run_slice.sh "d5600x_${label}_sweep_h${hogs}_r${rep}" "$slice_us" "$hogs" "$rep"
  done
done
python3 /home/kartikey/Documents/p20/scripts_5600x/parse_sweep.py
