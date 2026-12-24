#!/usr/bin/env bash
set -euo pipefail
sched=$1
mode=$2
/home/kartikey/Documents/p20/scripts_5600x/run_cosmos.sh "d5600x_${sched}_${mode}_warmup" "$mode" >/dev/null
for rep in 1 2 3 4 5; do
  /home/kartikey/Documents/p20/scripts_5600x/run_cosmos.sh "d5600x_${sched}_${mode}_r${rep}" "$mode"
done
