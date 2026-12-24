#!/usr/bin/env bash
# Imbalanced rusty batch: one warm-up + REPS repeats.
# usage: REPS=10 run_imbalanced_batch.sh <label-token>
set -euo pipefail
label=$1
reps=${REPS:-10}
start=${START_REP:-1}

if [ "$start" -eq 1 ]; then
  ~/p20/scripts/run_imbalanced_rusty.sh "laptop_${label}_imbal_warmup" >/dev/null
fi
for rep in $(seq "$start" "$reps"); do
  ~/p20/scripts/run_imbalanced_rusty.sh "laptop_${label}_imbal_r${rep}"
done
python3 ~/p20/scripts/parse_imbalanced_rusty.py
