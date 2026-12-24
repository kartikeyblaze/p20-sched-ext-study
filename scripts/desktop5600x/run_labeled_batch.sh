#!/usr/bin/env bash
# Generic sweep batch with a custom label token after "d5600x_".
# usage: run_labeled_batch.sh <label-token>   e.g. eevdfext, lavd_perf, lavd_nocomp
set -euo pipefail
label=$1
/home/kartikey/Documents/p20/scripts_5600x/run_sweep.sh "d5600x_${label}_sweep_warmup" 12 0 >/dev/null
for rep in 1 2 3 4 5; do
  if [ $((rep % 2)) -eq 0 ]; then levels="24 12 6 0"; else levels="0 6 12 24"; fi
  for hogs in $levels; do
    /home/kartikey/Documents/p20/scripts_5600x/run_sweep.sh "d5600x_${label}_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 /home/kartikey/Documents/p20/scripts_5600x/parse_sweep.py
