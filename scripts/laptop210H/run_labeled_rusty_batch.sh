#!/usr/bin/env bash
# Labelled rusty batch: run_labeled_rusty_batch.sh <label-token>
set -euo pipefail
label=$1
~/p20/scripts/run_rusty.sh "laptop_${label}_rusty_warmup" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_rusty.sh "laptop_${label}_rusty_r${rep}"
done
