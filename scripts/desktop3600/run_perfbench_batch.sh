#!/usr/bin/env bash
set -euo pipefail
sched=$1
tag=${2:-}
hogs=${3:-0}
prefix="desktop_${sched}${tag:+_$tag}"
suffix="_perf${hogs:+h$hogs}"
~/p20/scripts/run_perfbench.sh "${prefix}${suffix}_warmup" "$hogs" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_perfbench.sh "${prefix}${suffix}_r${rep}" "$hogs"
done
