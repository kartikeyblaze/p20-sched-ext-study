#!/usr/bin/env bash
set -euo pipefail
label=$1
ranks=$2
out=~/p20/results/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops ranks=$ranks" > "$out"
mpiexec --use-hwthread-cpus -np "$ranks" ~/p20/tools/NPB3.3.1/NPB3.3-MPI/bin/bt.A."$ranks" >> "$out" 2>&1
grep -q "Verification" "$out" || { echo "ERROR: no NPB results in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then python3 ~/p20/scripts/parse_npb.py "$label" "$ranks"; fi
