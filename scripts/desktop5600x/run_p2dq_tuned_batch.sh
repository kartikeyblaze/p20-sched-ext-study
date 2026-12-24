#!/usr/bin/env bash
set -euo pipefail
/home/kartikey/Documents/p20/scripts_5600x/run_p2dq.sh "d5600x_p2dq_tuned_warmup" >/dev/null
for rep in 1 2 3 4 5; do
  /home/kartikey/Documents/p20/scripts_5600x/run_p2dq.sh "d5600x_p2dq_tuned_r${rep}"
done
