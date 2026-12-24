#!/usr/bin/env bash
set -euo pipefail
sched=$1
tag=${2:-}
prefix="desktop_${sched}${tag:+_$tag}"
levels="0 6 12 24"
if [ $((RANDOM % 2)) -eq 1 ]; then levels="24 12 6 0"; fi
~/p20/scripts/run_sweep.sh "${prefix}_sweep_warmup" 12 0 >/dev/null
for rep in 1 2 3 4 5; do
  if [ $((rep % 2)) -eq 0 ]; then levels="24 12 6 0"; else levels="0 6 12 24"; fi
  for hogs in $levels; do
    ~/p20/scripts/run_sweep.sh "${prefix}_sweep_h${hogs}_r${rep}" "$hogs" "$rep"
  done
done
python3 ~/p20/scripts/parse_sweep.py
