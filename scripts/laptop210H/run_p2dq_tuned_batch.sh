#!/usr/bin/env bash
set -euo pipefail
~/p20/scripts/run_p2dq.sh "laptop_p2dq_tuned_warmup" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_p2dq.sh "laptop_p2dq_tuned_r${rep}"
done
