#!/usr/bin/env bash
set -euo pipefail
sched=$1
~/p20/scripts/run_rusty.sh "laptop_${sched}_rusty_warmup" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_rusty.sh "laptop_${sched}_rusty_r${rep}"
done
