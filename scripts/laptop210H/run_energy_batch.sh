#!/usr/bin/env bash
# RAPL energy batch: one warm-up + REPS repeats.
# usage: REPS=10 run_energy_batch.sh <label-token>
set -euo pipefail
label=$1
reps=${REPS:-10}

~/p20/scripts/run_energy.sh "laptop_${label}_energy_warmup" >/dev/null
for rep in $(seq 1 "$reps"); do
  ~/p20/scripts/run_energy.sh "laptop_${label}_energy_r${rep}"
done
python3 ~/p20/scripts/parse_energy.py
