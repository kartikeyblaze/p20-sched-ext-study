#!/usr/bin/env bash
set -euo pipefail
sched=$1
tag=${2:-}
hogs=${3:-0}
prefix="d5600x_${sched}${tag:+_$tag}"
suffix="_perf${hogs:+h$hogs}"
/home/kartikey/Documents/p20/scripts_5600x/run_perfbench.sh "${prefix}${suffix}_warmup" "$hogs" >/dev/null
for rep in 1 2 3 4 5; do
  /home/kartikey/Documents/p20/scripts_5600x/run_perfbench.sh "${prefix}${suffix}_r${rep}" "$hogs"
done
