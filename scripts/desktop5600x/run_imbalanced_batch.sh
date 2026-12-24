#!/usr/bin/env bash
# Imbalanced rusty batch: one warm-up + REPS repeats.
# usage: REPS=10 run_imbalanced_batch.sh <label-token>
set -euo pipefail
label=$1
reps=${REPS:-10}
start=${START_REP:-1}

if [ "$start" -eq 1 ]; then
  /home/kartikey/Documents/p20/scripts_5600x/run_imbalanced_rusty.sh "d5600x_${label}_imbal_warmup" >/dev/null
fi
for rep in $(seq "$start" "$reps"); do
  /home/kartikey/Documents/p20/scripts_5600x/run_imbalanced_rusty.sh "d5600x_${label}_imbal_r${rep}"
done
python3 /home/kartikey/Documents/p20/scripts_5600x/parse_imbalanced_rusty.py
