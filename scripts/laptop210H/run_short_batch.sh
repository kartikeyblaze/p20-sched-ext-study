#!/usr/bin/env bash
# Short labelled sweep: run_short_batch.sh <label-token> <hogs> [hogs...]
# usage: run_short_batch.sh bpfland_nosmt 6 12
set -euo pipefail
label=$1
shift
levels=("$@")
~/p20/scripts/run_sweep.sh "laptop_${label}_sweep_warmup" 12 0 >/dev/null
for rep in 1 2 3 4 5; do
  for hogs in "${levels[@]}"; do
    ~/p20/scripts/run_sweep.sh "laptop_${label}_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 ~/p20/scripts/parse_sweep.py
