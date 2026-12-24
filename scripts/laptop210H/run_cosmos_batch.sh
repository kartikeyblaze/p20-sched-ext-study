#!/usr/bin/env bash
set -euo pipefail
sched=$1
mode=$2
~/p20/scripts/run_cosmos.sh "laptop_${sched}_${mode}_warmup" "$mode" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_cosmos.sh "laptop_${sched}_${mode}_r${rep}" "$mode"
done
