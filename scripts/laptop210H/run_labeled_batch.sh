#!/usr/bin/env bash
# Generic sweep batch with a custom label token after "laptop_".
# usage: run_labeled_batch.sh <label-token>   e.g. eevdfext, lavd_perf, lavd_nocomp
set -euo pipefail
label=$1
~/p20/scripts/run_sweep.sh "laptop_${label}_sweep_warmup" 12 0 >/dev/null
for rep in 1 2 3 4 5; do
  if [ $((rep % 2)) -eq 0 ]; then levels="24 12 6 0"; else levels="0 6 12 24"; fi
  for hogs in $levels; do
    ~/p20/scripts/run_sweep.sh "laptop_${label}_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 ~/p20/scripts/parse_sweep.py
