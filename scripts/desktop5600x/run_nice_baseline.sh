#!/usr/bin/env bash
# Administrator-style EEVDF baselines: lower the priority of the 12 hogs with
# nice -n 19 or SCHED_IDLE while the foreground schbench stays at SCHED_OTHER.
# usage: run_nice_baseline.sh <label-token> <nice19|schedidle> <hogs> <reps>
set -euo pipefail
token=$1
mode=$2
hogs=${3:-12}
reps=${4:-10}
dir=/home/kartikey/Documents/p20/scripts_5600x
res=/home/kartikey/Documents/p20/results_5600x

"$dir/run_nice_one.sh" "d5600x_${token}_sweep_warmup" "$mode" "$hogs" 0 >/dev/null
for rep in $(seq 1 "$reps"); do
  "$dir/run_nice_one.sh" "d5600x_${token}_sweep_h${hogs}_r${rep}" "$mode" "$hogs" "$rep"
done
python3 "$dir/parse_sweep.py"
