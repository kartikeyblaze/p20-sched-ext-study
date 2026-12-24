#!/usr/bin/env bash
set -euo pipefail
sched=$1
tag=${2:-}
prefix="desktop_${sched}${tag:+_$tag}"
if [ "$tag" = long ]; then export DUR=60; fi
~/p20/scripts/run_rusty.sh "${prefix}_rusty_warmup" >/dev/null
for rep in 1 2 3 4 5; do
  ~/p20/scripts/run_rusty.sh "${prefix}_rusty_r${rep}"
done
