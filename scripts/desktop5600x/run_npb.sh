#!/usr/bin/env bash
set -euo pipefail
label=$1
ranks=$2
out=/home/kartikey/Documents/p20/results_5600x/${label}.txt
state=$(cat /sys/kernel/sched_ext/state)
ops=$(cat /sys/kernel/sched_ext/root/ops 2>/dev/null || echo none)
echo "# $(date -Is) kernel=$(uname -r) sched_ext=$state ops=$ops ranks=$ranks" > "$out"
mpiexec --use-hwthread-cpus -np "$ranks" "/home/kartikey/Documents/p20/Desktop project folder/tools/NPB3.3.1/NPB3.3-MPI/bin/bt.A.$ranks" >> "$out" 2>&1
grep -q "Verification" "$out" || { echo "ERROR: no NPB results in $out"; exit 1; }
if [[ "$label" != *warmup* ]]; then python3 /home/kartikey/Documents/p20/scripts_5600x/parse_npb.py "$label" "$ranks"; fi
