#!/usr/bin/env bash
# P-core-pinned sweep for any scheduler label (foreground pinned to CPUs 0-7).
# usage: run_pinned_batch.sh <sched>   e.g. run_pinned_batch.sh eevdf
set -euo pipefail
sched=$1
~/p20/scripts/run_sweep_pinned.sh "laptop_${sched}_pinned_sweep_warmup" 12 0 >/dev/null
for rep in 1 2 3 4 5; do
  if [ $((rep % 2)) -eq 0 ]; then levels="24 12 6 0"; else levels="0 6 12 24"; fi
  for hogs in $levels; do
    ~/p20/scripts/run_sweep_pinned.sh "laptop_${sched}_pinned_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 ~/p20/scripts/parse_sweep.py
