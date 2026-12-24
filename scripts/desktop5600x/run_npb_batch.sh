#!/usr/bin/env bash
set -euo pipefail
sched=$1
tag=${2:-}
ranks=${3:-4}
prefix="d5600x_${sched}${tag:+_$tag}"
/home/kartikey/Documents/p20/scripts_5600x/run_npb.sh "${prefix}_npb${ranks}_warmup" "$ranks" >/dev/null
for rep in 1 2 3 4 5; do
  /home/kartikey/Documents/p20/scripts_5600x/run_npb.sh "${prefix}_npb${ranks}_r${rep}" "$ranks"
done
