#!/usr/bin/env bash
# RAPL energy batch: one warm-up + REPS repeats.
# usage: REPS=10 run_energy_batch.sh <label-token>
set -euo pipefail
label=$1
reps=${REPS:-10}

/home/kartikey/Documents/p20/scripts_5600x/run_energy.sh "d5600x_${label}_energy_warmup" >/dev/null
for rep in $(seq 1 "$reps"); do
  /home/kartikey/Documents/p20/scripts_5600x/run_energy.sh "d5600x_${label}_energy_r${rep}"
done
python3 /home/kartikey/Documents/p20/scripts_5600x/parse_energy.py
