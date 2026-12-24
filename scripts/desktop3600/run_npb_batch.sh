#!/usr/bin/env bash
set -euo pipefail
sched=$1
tag=${2:-}
ranks=${3:-4}
prefix="desktop_${sched}${tag:+_$tag}"
~/p20/scripts/run_npb.sh "${prefix}_npb${ranks}_warmup" "$ranks" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_npb.sh "${prefix}_npb${ranks}_r${rep}" "$ranks"
done
