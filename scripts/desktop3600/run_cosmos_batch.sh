#!/usr/bin/env bash
set -euo pipefail
sched=$1
mode=$2
tag=${3:-}
prefix="desktop_${sched}${tag:+_$tag}"
~/p20/scripts/run_cosmos.sh "${prefix}_${mode}_warmup" "$mode" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_cosmos.sh "${prefix}_${mode}_r${rep}" "$mode"
done
