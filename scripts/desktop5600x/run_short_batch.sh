#!/usr/bin/env bash
# Short labelled sweep: run_short_batch.sh <label-token> <hogs> [hogs...]
# usage: run_short_batch.sh bpfland_nosmt 6 12
set -euo pipefail
label=$1
shift
levels=("$@")
/home/kartikey/Documents/p20/scripts_5600x/run_sweep.sh "d5600x_${label}_sweep_warmup" 12 0 >/dev/null
for rep in 1 2 3 4 5; do
  for hogs in "${levels[@]}"; do
    /home/kartikey/Documents/p20/scripts_5600x/run_sweep.sh "d5600x_${label}_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 /home/kartikey/Documents/p20/scripts_5600x/parse_sweep.py
