#!/usr/bin/env bash
# glmark2 jellyfish baseline/scheduler batch: one discarded warm-up + REPS repeats.
# usage: REPS=5 run_glmark_batch.sh <label-token>
set -euo pipefail
label=$1
reps=${REPS:-5}
dir=/home/kartikey/Documents/p20/scripts_5600x
"$dir/run_glmark5600x.sh" "d5600x_${label}_glmark_warmup" >/dev/null
for rep in $(seq 1 "$reps"); do
  "$dir/run_glmark5600x.sh" "d5600x_${label}_glmark_r${rep}"
done
