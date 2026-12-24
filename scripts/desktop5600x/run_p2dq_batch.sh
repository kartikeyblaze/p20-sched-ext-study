#!/usr/bin/env bash
set -euo pipefail
sched=$1
/home/kartikey/Documents/p20/scripts_5600x/run_p2dq.sh "d5600x_${sched}_p2dq_warmup" >/dev/null
for rep in 1 2 3 4 5; do
  /home/kartikey/Documents/p20/scripts_5600x/run_p2dq.sh "d5600x_${sched}_p2dq_r${rep}"
done
